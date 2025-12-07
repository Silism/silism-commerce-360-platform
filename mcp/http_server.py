from fastapi import FastAPI, HTTPException, Response, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import uvicorn
import logging
import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import duckdb
import pandas as pd
import numpy as np
import time
import threading
from contextlib import contextmanager
import asyncio

# Import AI service
from ai_service import AIService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("silism-http-server")

# Configuration
DB_PATH = os.getenv("DUCKDB_PATH", "/app/data/warehouse.duckdb")
MAX_QUERY_ROWS = int(os.getenv("MAX_QUERY_ROWS", "1000"))

app = FastAPI(
    title="Silism Commerce Analytics API",
    description="HTTP API for e-commerce data analysis with AI capabilities",
    version="2.0.0"
)

# Custom timeout middleware for long-running AI operations
class TimeoutMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle request timeouts with intelligent timeout values
    based on the endpoint being accessed.
    """
    
    async def dispatch(self, request: Request, call_next):
        # Determine timeout based on endpoint
        path = request.url.path
        
        if path.startswith("/ai/"):
            # AI endpoints need extended timeout for:
            # - Model loading (60-180s first time)
            # - Inference (30-120s)
            # - Query execution + analysis (10-30s)
            timeout = 360  # 6 minutes total for AI operations
        elif path == "/query":
            timeout = 120  # 2 minutes for complex queries
        else:
            timeout = 60  # 1 minute for standard endpoints
        
        try:
            # Run the request with timeout
            return await asyncio.wait_for(
                call_next(request),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            logger.error(f"⏱️ Request timeout after {timeout}s for {path}")
            
            # Provide helpful error message based on endpoint
            if path.startswith("/ai/"):
                error_detail = {
                    "error": "AI request timeout",
                    "timeout_seconds": timeout,
                    "endpoint": path,
                    "troubleshooting": [
                        "Ollama may be loading the model for the first time (can take 2-3 minutes)",
                        "Check if Ollama is running: docker logs ollama",
                        "Verify Ollama is responding: docker exec ollama ollama list",
                        "Consider using a smaller/faster model if timeouts persist"
                    ]
                }
            else:
                error_detail = {
                    "error": "Request timeout",
                    "timeout_seconds": timeout,
                    "endpoint": path
                }
            
            return JSONResponse(
                status_code=504,
                content=error_detail
            )
        except Exception as e:
            logger.error(f"❌ Middleware error for {path}: {e}", exc_info=True)
            return JSONResponse(
                status_code=500,
                content={"error": f"Internal server error: {str(e)}"}
            )

# Add timeout middleware first (executes last in chain)
app.add_middleware(TimeoutMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DatabaseManager:
    """Thread-safe database connection manager with proper DuckDB concurrent access"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.RLock()
        self._ensure_database()
    
    def _ensure_database(self):
        """Ensure database exists and is accessible"""
        with self._lock:
            try:
                os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
                
                if os.path.exists(self.db_path):
                    try:
                        with self._get_connection(read_only=True) as conn:
                            conn.execute("SELECT 1").fetchone()
                        logger.info(f"✅ Existing database verified: {self.db_path}")
                        return
                    except Exception as e:
                        logger.warning(f"⚠️ Database accessibility issue: {e}")
                        time.sleep(2)
                        try:
                            with self._get_connection(read_only=True) as conn:
                                conn.execute("SELECT 1").fetchone()
                            logger.info(f"✅ Database recovered after retry: {self.db_path}")
                            return
                        except Exception as e2:
                            logger.error(f"❌ Database still inaccessible: {e2}")
                            backup_path = f"{self.db_path}.backup.{int(time.time())}"
                            try:
                                os.rename(self.db_path, backup_path)
                                logger.info(f"📦 Database backed up to: {backup_path}")
                            except:
                                os.remove(self.db_path)
                                logger.warning(f"🗑️ Removed inaccessible database")
                
                logger.info(f"📊 Creating new database at {self.db_path}")
                with self._get_connection(read_only=False) as conn:
                    conn.execute("CREATE SCHEMA IF NOT EXISTS main")
                logger.info(f"✅ Database created successfully: {self.db_path}")
                
            except Exception as e:
                logger.error(f"❌ Database initialization failed: {e}")
                raise
    
    @contextmanager
    def _get_connection(self, read_only: bool = True, max_retries: int = 3):
        """Get a DuckDB connection with proper configuration and retry logic"""
        conn = None
        last_error = None
        
        for retry_count in range(max_retries):
            try:
                conn = duckdb.connect(self.db_path, read_only=read_only)
                
                if not read_only:
                    conn.execute("PRAGMA threads=1")
                    conn.execute("PRAGMA memory_limit='512MB'")
                
                conn.execute("SELECT 1 as test").fetchone()
                break
                
            except Exception as e:
                last_error = e
                
                if conn:
                    try:
                        conn.close()
                    except:
                        pass
                    conn = None
                
                if retry_count < max_retries - 1:
                    wait_time = 0.5 * (2 ** retry_count)
                    logger.warning(f"Connection failed, retrying in {wait_time}s (attempt {retry_count + 1}/{max_retries}): {e}")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Failed to connect after {max_retries} retries: {e}")
                    raise
        
        if conn is None:
            raise Exception(f"Failed to establish connection: {last_error}")
        
        try:
            yield conn
        finally:
            if conn:
                try:
                    conn.close()
                except Exception as e:
                    logger.warning(f"Error closing connection: {e}")
    
    def execute_query(self, query: str, limit: Optional[int] = None) -> Dict[str, Any]:
        """Execute SQL query and return structured results with proper connection management"""
        try:
            query_upper = query.upper().strip()
            if limit and "LIMIT" not in query_upper:
                if query_upper.startswith("SELECT") or query_upper.startswith("WITH"):
                    query = f"{query.rstrip(';')} LIMIT {limit}"
            
            logger.info(f"Executing query: {query[:500]}...")
            
            start_time = datetime.now()
            
            with self._get_connection(read_only=True) as conn:
                result = conn.execute(query).fetchall()
                columns = [desc[0] for desc in conn.description] if conn.description else []
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            rows = []
            for row in result:
                row_dict = {}
                for i, value in enumerate(row):
                    if columns and i < len(columns):
                        if hasattr(value, 'item'):
                            row_dict[columns[i]] = value.item()
                        elif isinstance(value, (np.integer, np.floating)):
                            row_dict[columns[i]] = value.item()
                        elif pd.isna(value):
                            row_dict[columns[i]] = None
                        elif isinstance(value, (datetime, pd.Timestamp)):
                            row_dict[columns[i]] = str(value)
                        else:
                            row_dict[columns[i]] = value
                rows.append(row_dict)
            
            return {
                "columns": columns,
                "rows": rows,
                "row_count": len(rows),
                "execution_time_ms": round(execution_time, 2),
                "query": query
            }
            
        except Exception as e:
            logger.error(f"Query execution failed for query: {query[:200]}... Error: {e}")
            raise Exception(f"Query execution failed: {str(e)}")
    
    def list_tables(self) -> List[str]:
        """List all available tables"""
        try:
            tables_query = """
            SELECT 
                table_schema || '.' || table_name as full_name
            FROM 
                information_schema.tables
            WHERE 
                table_type = 'BASE TABLE'
                AND table_schema NOT IN ('information_schema', 'pg_catalog', 'system', 'temp', '')
                AND table_name NOT LIKE '%_dlt_loads%'
                AND table_name NOT LIKE '%_dlt_pipeline_state%'
                AND table_name NOT LIKE '%_dlt_version%'
            ORDER BY 
                table_schema, 
                table_name
            """
            
            result = self.execute_query(tables_query)
            return [row["full_name"] for row in result["rows"]]
        except Exception as e:
            logger.warning(f"Failed to list tables (database might be empty): {e}")
            return []

# Initialize database manager
db_manager = DatabaseManager(DB_PATH)

# Initialize AI service
ai_service = AIService()

# Metrics tracking
request_count = 0
query_count = 0
error_count = 0
last_query_time = 0

@app.get("/")
async def root():
    """Health check endpoint"""
    global request_count
    request_count += 1
    return {
        "service": "Silism Commerce Analytics API",
        "status": "healthy",
        "version": "2.0.0",
        "database": DB_PATH,
        "ai_enabled": ai_service.is_available(),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    global request_count, query_count, error_count, last_query_time
    
    try:
        tables = db_manager.list_tables()
        db_connected = 1
        table_count = len(tables)
    except:
        db_connected = 0
        table_count = 0
    
    ai_available = 1 if ai_service.is_available() else 0
    
    metrics_text = f"""# HELP mcp_requests_total Total number of HTTP requests
# TYPE mcp_requests_total counter
mcp_requests_total {request_count}

# HELP mcp_queries_total Total number of database queries
# TYPE mcp_queries_total counter
mcp_queries_total {query_count}

# HELP mcp_errors_total Total number of errors
# TYPE mcp_errors_total counter
mcp_errors_total {error_count}

# HELP mcp_database_connected Database connection status
# TYPE mcp_database_connected gauge
mcp_database_connected {db_connected}

# HELP mcp_ai_available AI service availability
# TYPE mcp_ai_available gauge
mcp_ai_available {ai_available}

# HELP mcp_tables_count Number of database tables
# TYPE mcp_tables_count gauge
mcp_tables_count {table_count}

# HELP mcp_last_query_duration_seconds Duration of last query
# TYPE mcp_last_query_duration_seconds gauge
mcp_last_query_duration_seconds {last_query_time}

# HELP mcp_uptime_seconds Service uptime
# TYPE mcp_uptime_seconds counter
mcp_uptime_seconds {time.time()}
"""
    
    return Response(content=metrics_text, media_type="text/plain")

@app.get("/health")
async def health_check():
    """Detailed health check"""
    try:
        tables = db_manager.list_tables()
        
        return {
            "status": "healthy",
            "database_connected": True,
            "ai_available": ai_service.is_available(),
            "tables_available": len(tables),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database_connected": False,
            "ai_available": ai_service.is_available(),
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@app.get("/tables")
async def list_tables():
    """List all available database tables"""
    try:
        tables = db_manager.list_tables()
        return {
            "tables": tables,
            "count": len(tables),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query")
async def execute_query(request: Dict[str, Any]):
    """Execute SQL query"""
    global query_count, error_count, last_query_time
    
    try:
        query = request.get("query", "").strip()
        limit = request.get("limit", 100)
        
        if not query:
            error_count += 1
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # Security validation
        dangerous_keywords = ["DROP", "DELETE", "TRUNCATE", "INSERT", "UPDATE", "ALTER", "CREATE"]
        query_upper = query.upper()
        
        for keyword in dangerous_keywords:
            if keyword in query_upper:
                error_count += 1
                raise HTTPException(
                    status_code=400, 
                    detail=f"Query contains dangerous operation: {keyword}"
                )
        
        start_time = time.time()
        result = db_manager.execute_query(query, limit)
        last_query_time = time.time() - start_time
        query_count += 1
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        error_count += 1
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/analytics/summary")
async def get_executive_summary():
    """Get executive dashboard summary"""
    try:
        try:
            metrics_query = """
            SELECT 
                COUNT(DISTINCT customer_fk) as total_customers,
                SUM(total_orders) as total_orders,
                ROUND(SUM(total_revenue), 2) as total_revenue,
                ROUND(AVG(avg_order_value), 2) as avg_order_value,
                MAX(order_year || '-' || LPAD(order_month::TEXT, 2, '0')) as latest_period
            FROM main.fct_monthly_revenue
            """
            
            metrics = db_manager.execute_query(metrics_query)
            
            return {
                "key_metrics": metrics["rows"][0] if metrics["rows"] else {},
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                "key_metrics": {
                    "total_customers": 0,
                    "total_orders": 0,
                    "total_revenue": 0,
                    "avg_order_value": 0,
                    "latest_period": None
                },
                "status": "no_data",
                "message": "Database is empty or being initialized",
                "timestamp": datetime.now().isoformat()
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ai/status")
async def ai_status():
    """Check AI service availability"""
    return {
        "ai_available": ai_service.is_available(),
        "ollama_url": ai_service.ollama_url,
        "model": ai_service.model,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/ai/generate-sql")
async def generate_sql(request: Dict[str, Any]):
    """
    Generate SQL query from natural language question using AI
    
    Request body:
    {
        "question": "What are the top 10 customers by revenue?",
        "include_schema": true  // Optional: include schema context
    }
    """
    global error_count
    
    try:
        question = request.get("question", "").strip()
        include_schema = request.get("include_schema", True)
        
        if not question:
            error_count += 1
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        # Check if AI is available
        if not ai_service.is_available():
            error_count += 1
            raise HTTPException(
                status_code=503, 
                detail="AI service (Ollama) is not available. Please ensure Ollama is running."
            )
        
        # Get schema context if requested
        schema_context = ""
        if include_schema:
            try:
                tables = db_manager.list_tables()
                schema_info = []
                
                # Get schema for main tables only (limit to avoid token overflow)
                main_tables = [t for t in tables if 'main.' in t][:10]
                
                for table in main_tables:
                    try:
                        # Get table schema
                        schema_query = f"""
                        SELECT 
                            column_name,
                            data_type
                        FROM information_schema.columns 
                        WHERE table_name = '{table.split('.')[-1]}'
                        ORDER BY ordinal_position
                        LIMIT 20
                        """
                        schema_result = db_manager.execute_query(schema_query)
                        
                        if schema_result["rows"]:
                            columns = [f"{row['column_name']} ({row['data_type']})" 
                                     for row in schema_result["rows"]]
                            schema_info.append(f"{table}: {', '.join(columns)}")
                    except:
                        continue
                
                schema_context = "\n".join(schema_info)
                
            except Exception as e:
                logger.warning(f"Failed to get schema context: {e}")
                schema_context = "Schema information unavailable"
        
        # Generate SQL using AI
        logger.info(f"Generating SQL for question: {question}")
        sql = ai_service.generate_sql(question, schema_context)
        
        if not sql:
            error_count += 1
            raise HTTPException(
                status_code=500, 
                detail="Failed to generate SQL query. Please try rephrasing your question."
            )
        
        return {
            "question": question,
            "generated_sql": sql,
            "schema_used": bool(schema_context),
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_count += 1
        logger.error(f"SQL generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ai/analyze-data")
async def analyze_data(request: Dict[str, Any]):
    """
    Analyze data and generate business insights using AI
    
    Request body:
    {
        "question": "What insights can you provide about customer behavior?",
        "data": {...}  // Optional: provide data to analyze
    }
    """
    global error_count
    
    try:
        question = request.get("question", "").strip()
        data = request.get("data", None)
        
        if not question:
            error_count += 1
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        # Check if AI is available
        if not ai_service.is_available():
            error_count += 1
            raise HTTPException(
                status_code=503, 
                detail="AI service (Ollama) is not available. Please ensure Ollama is running."
            )
        
        # Convert data to string format for AI analysis
        data_str = ""
        if data:
            if isinstance(data, dict):
                data_str = json.dumps(data, indent=2)
            else:
                data_str = str(data)
        
        # Generate business analysis using AI
        logger.info(f"Generating business analysis for: {question}")
        analysis = ai_service.analyze_business_data(data_str, question)
        
        if not analysis:
            error_count += 1
            raise HTTPException(
                status_code=500, 
                detail="Failed to generate analysis. Please try again."
            )
        
        return {
            "question": question,
            "analysis": analysis,
            "data_analyzed": bool(data),
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        error_count += 1
        logger.error(f"Data analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ai/ask")
async def ask_ai(request: Dict[str, Any]):
    """
    Complete AI-powered question answering:
    1. Generate SQL from question using Ollama
    2. Execute the query against DuckDB
    3. Analyze results with AI
    4. Return comprehensive insights
    
    Request body:
    {
        "question": "Who are my top customers and what patterns do you see?",
        "execute_query": true,  // Optional: auto-execute generated SQL
        "analyze_results": true  // Optional: analyze query results with AI
    }
    
    Response:
    {
        "question": "original question",
        "generated_sql": "SELECT ...",
        "query_executed": true,
        "query_result": {...},
        "ai_analysis": "business insights...",
        "timestamp": "ISO timestamp"
    }
    """
    global query_count, error_count
    
    try:
        question = request.get("question", "").strip()
        execute_query_flag = request.get("execute_query", True)
        analyze_results_flag = request.get("analyze_results", True)
        
        if not question:
            error_count += 1
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        # Check if AI is available
        if not ai_service.is_available():
            error_count += 1
            raise HTTPException(
                status_code=503, 
                detail="AI service (Ollama) is not available. Please ensure Ollama is running and the model is loaded."
            )
        
        logger.info(f"📝 Processing AI question: {question}")
        
        response = {
            "question": question,
            "timestamp": datetime.now().isoformat(),
            "success": True
        }
        
        # Step 1: Get schema context for better SQL generation
        schema_context = ""
        try:
            logger.info("📊 Fetching database schema...")
            tables = db_manager.list_tables()
            main_tables = [t for t in tables if 'main.' in t][:10]
            
            schema_info = []
            for table in main_tables:
                try:
                    schema_query = f"""
                    SELECT column_name, data_type
                    FROM information_schema.columns 
                    WHERE table_name = '{table.split('.')[-1]}'
                    ORDER BY ordinal_position
                    LIMIT 20
                    """
                    schema_result = db_manager.execute_query(schema_query)
                    if schema_result["rows"]:
                        columns = [f"{row['column_name']} ({row['data_type']})" 
                                 for row in schema_result["rows"]]
                        schema_info.append(f"{table}: {', '.join(columns)}")
                except Exception as e:
                    logger.warning(f"Failed to get schema for {table}: {e}")
                    continue
            
            schema_context = "\n".join(schema_info)
            logger.info(f"✅ Retrieved schema for {len(schema_info)} tables")
        except Exception as e:
            logger.warning(f"⚠️ Failed to get schema context: {e}")
            schema_context = "Schema information unavailable"
        
        # Step 2: Generate SQL using AI
        logger.info("🤖 Generating SQL query with AI...")
        sql = ai_service.generate_sql(question, schema_context)
        
        if not sql:
            error_count += 1
            logger.error("❌ Failed to generate SQL query")
            raise HTTPException(
                status_code=500, 
                detail="Failed to generate SQL query. The AI service may be overloaded or the question may be too complex."
            )
        
        logger.info(f"✅ Generated SQL: {sql[:100]}...")
        response["generated_sql"] = sql
        response["sql_generated"] = True
        
        # Step 3: Execute query if requested
        if execute_query_flag:
            try:
                logger.info("🔍 Validating and executing SQL query...")
                
                # Security validation
                dangerous_keywords = ["DROP", "DELETE", "TRUNCATE", "INSERT", "UPDATE", "ALTER", "CREATE"]
                sql_upper = sql.upper()
                
                for keyword in dangerous_keywords:
                    if keyword in sql_upper:
                        error_count += 1
                        logger.error(f"❌ Dangerous SQL operation detected: {keyword}")
                        raise HTTPException(
                            status_code=400, 
                            detail=f"Generated SQL contains dangerous operation: {keyword}. Query blocked for safety."
                        )
                
                # Execute query with timeout protection
                query_result = db_manager.execute_query(sql, limit=100)
                query_count += 1
                
                logger.info(f"✅ Query executed successfully: {query_result['row_count']} rows returned in {query_result['execution_time_ms']}ms")
                
                response["query_result"] = query_result
                response["query_executed"] = True
                response["execution_time_ms"] = query_result.get("execution_time_ms", 0)
                
                # Step 4: Analyze results with AI if requested
                if analyze_results_flag and query_result["rows"]:
                    logger.info("🧠 Generating AI analysis of results...")
                    
                    # Prepare data summary for AI analysis
                    result_summary = {
                        "row_count": query_result["row_count"],
                        "columns": query_result["columns"],
                        "sample_rows": query_result["rows"][:10]  # First 10 rows only
                    }
                    
                    # Add basic statistics for numeric columns
                    if query_result["rows"]:
                        first_row = query_result["rows"][0]
                        numeric_stats = {}
                        for col in query_result["columns"]:
                            values = [row.get(col) for row in query_result["rows"] if row.get(col) is not None]
                            if values and all(isinstance(v, (int, float)) for v in values):
                                numeric_stats[col] = {
                                    "min": min(values),
                                    "max": max(values),
                                    "avg": sum(values) / len(values)
                                }
                        
                        if numeric_stats:
                            result_summary["numeric_statistics"] = numeric_stats
                    
                    data_str = json.dumps(result_summary, indent=2, default=str)
                    
                    # Get AI analysis
                    analysis = ai_service.analyze_business_data(data_str, question)
                    
                    if analysis:
                        logger.info("✅ AI analysis generated successfully")
                        response["ai_analysis"] = analysis
                        response["analysis_generated"] = True
                    else:
                        logger.warning("⚠️ AI analysis generation failed")
                        response["analysis_generated"] = False
                        response["analysis_error"] = "AI analysis could not be generated. The data may be too complex or the AI service may be overloaded."
                elif analyze_results_flag and not query_result["rows"]:
                    logger.info("ℹ️ No rows to analyze")
                    response["analysis_generated"] = False
                    response["analysis_error"] = "No data returned by the query to analyze"
                
            except HTTPException:
                raise
            except Exception as e:
                error_count += 1
                logger.error(f"❌ Query execution failed: {e}", exc_info=True)
                response["query_executed"] = False
                response["query_error"] = str(e)
                response["success"] = False
        else:
            logger.info("⏭️ Query execution skipped (execute_query=False)")
            response["query_executed"] = False
        
        logger.info(f"✅ AI question answering completed successfully")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        error_count += 1
        logger.error(f"❌ AI question answering failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

if __name__ == "__main__":
    logger.info("🚀 Starting Silism Commerce HTTP API Server with AI")
    logger.info(f"📊 Database: {DB_PATH}")
    logger.info(f"🔧 Max query rows: {MAX_QUERY_ROWS}")
    logger.info(f"🤖 AI Service: {'✅ Available' if ai_service.is_available() else '❌ Not Available'}")
    
    # Configure uvicorn with extended timeouts for AI operations
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=5000,
        log_level="info",
        timeout_keep_alive=300,  # 5 minutes keep-alive for long AI operations
        timeout_graceful_shutdown=30,  # 30 seconds for graceful shutdown
        limit_concurrency=100,  # Limit concurrent connections
        limit_max_requests=None,  # No limit on max requests
    )
    
    server = uvicorn.Server(config)
    
    logger.info("⚙️ Server configuration:")
    logger.info(f"   - Keep-alive timeout: 300s (for AI operations)")
    logger.info(f"   - Graceful shutdown: 30s")
    logger.info(f"   - Max concurrent connections: 100")
    logger.info("🌐 Server listening on http://0.0.0.0:5000")
    
    server.run()
