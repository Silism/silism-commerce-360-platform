#!/usr/bin/env python3
"""
Silism Commerce 360 - True MCP Server Implementation
==================================================

This is a proper Model Context Protocol (MCP) server that provides:
- Tools for data analysis and querying
- Resources for accessing business data
- Prompts for AI-powered insights

The server follows MCP specification and communicates via JSON-RPC.
"""

import asyncio
import json
import logging
import os
import sys
from typing import Any, Dict, List, Optional, Sequence
from datetime import datetime, timedelta
import duckdb
import pandas as pd
import numpy as np

# MCP SDK imports
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import (
    Resource, 
    Tool, 
    TextContent, 
    ImageContent, 
    EmbeddedResource,
    LoggingLevel,
    CallToolRequest,
    ListResourcesRequest,
    ListToolsRequest,
    ReadResourceRequest,
    GetPromptRequest,
    ListPromptsRequest,
    Prompt,
    PromptArgument,
    PromptMessage,
    Role
)
from mcp.server.stdio import stdio_server

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("silism-mcp-server")

# Configuration
DB_PATH = os.getenv("DUCKDB_PATH", "/data/warehouse.duckdb")
MAX_QUERY_ROWS = int(os.getenv("MAX_QUERY_ROWS", "1000"))

class DatabaseManager:
    """Thread-safe database connection manager"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._ensure_database()
    
    def _ensure_database(self):
        """Ensure database exists and is accessible"""
        try:
            conn = duckdb.connect(self.db_path)
            # Configure DuckDB for optimal performance
            conn.execute("PRAGMA threads=4")
            conn.execute("PRAGMA memory_limit='2GB'")
            conn.close()
            logger.info(f"✅ Database initialized: {self.db_path}")
        except Exception as e:
            logger.error(f"❌ Database initialization failed: {e}")
            raise
    
    def execute_query(self, query: str, limit: Optional[int] = None) -> Dict[str, Any]:
        """Execute SQL query and return structured results"""
        try:
            conn = duckdb.connect(self.db_path)
            
            # Apply limit if specified and not already in query
            if limit and "LIMIT" not in query.upper():
                query = f"{query.rstrip(';')} LIMIT {limit}"
            
            # Execute query
            start_time = datetime.now()
            result = conn.execute(query).fetchall()
            columns = [desc[0] for desc in conn.description] if conn.description else []
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            conn.close()
            
            # Convert to JSON-serializable format
            rows = []
            for row in result:
                row_dict = {}
                for i, value in enumerate(row):
                    if columns and i < len(columns):
                        # Handle numpy types and other non-serializable types
                        if hasattr(value, 'item'):
                            row_dict[columns[i]] = value.item()
                        elif isinstance(value, (np.integer, np.floating)):
                            row_dict[columns[i]] = value.item()
                        elif pd.isna(value):
                            row_dict[columns[i]] = None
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
            logger.error(f"Query execution failed: {e}")
            raise Exception(f"Query execution failed: {str(e)}")
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get table schema information"""
        try:
            schema_query = f"""
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default
            FROM information_schema.columns 
            WHERE table_name = '{table_name.split('.')[-1]}'
            ORDER BY ordinal_position
            """
            
            return self.execute_query(schema_query)
        except Exception as e:
            logger.error(f"Schema query failed for {table_name}: {e}")
            raise
    
    def list_tables(self) -> List[str]:
        """List all available tables"""
        try:
            tables_query = """
            SELECT table_schema || '.' || table_name as full_name
            FROM information_schema.tables 
            WHERE table_type = 'BASE TABLE'
              AND table_schema NOT IN ('information_schema', 'pg_catalog')
            ORDER BY table_schema, table_name
            """
            
            result = self.execute_query(tables_query)
            return [row["full_name"] for row in result["rows"]]
        except Exception as e:
            logger.error(f"Failed to list tables: {e}")
            return []

class BusinessAnalytics:
    """Business analytics and insights generator"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def get_executive_summary(self) -> Dict[str, Any]:
        """Generate executive summary with key metrics"""
        try:
            # Key business metrics
            metrics_query = """
            SELECT 
                COUNT(DISTINCT customer_fk) as total_customers,
                SUM(total_orders) as total_orders,
                ROUND(SUM(total_revenue), 2) as total_revenue,
                ROUND(AVG(avg_order_value), 2) as avg_order_value,
                MAX(order_year || '-' || LPAD(order_month::TEXT, 2, '0')) as latest_period
            FROM main.fct_monthly_revenue
            """
            
            # Revenue trend (last 12 months)
            trend_query = """
            SELECT 
                order_year || '-' || LPAD(order_month::TEXT, 2, '0') as period,
                ROUND(SUM(total_revenue), 2) as revenue,
                COUNT(DISTINCT customer_fk) as customers,
                SUM(total_orders) as orders
            FROM main.fct_monthly_revenue
            GROUP BY order_year, order_month
            ORDER BY order_year DESC, order_month DESC
            LIMIT 12
            """
            
            metrics = self.db.execute_query(metrics_query)
            trends = self.db.execute_query(trend_query)
            
            return {
                "key_metrics": metrics["rows"][0] if metrics["rows"] else {},
                "revenue_trends": trends["rows"],
                "generated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Executive summary generation failed: {e}")
            raise
    
    def analyze_customer_segments(self) -> Dict[str, Any]:
        """Analyze customer segmentation"""
        try:
            segments_query = """
            SELECT 
                customer_segment,
                COUNT(*) as customer_count,
                ROUND(AVG(lifetime_revenue), 2) as avg_lifetime_value,
                ROUND(AVG(estimated_clv), 2) as avg_predicted_clv,
                ROUND(AVG(days_since_last_order), 0) as avg_days_since_last_order
            FROM main.dim_customers
            GROUP BY customer_segment
            ORDER BY customer_count DESC
            """
            
            result = self.db.execute_query(segments_query)
            
            return {
                "segments": result["rows"],
                "total_segments": len(result["rows"]),
                "analysis_date": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Customer segmentation analysis failed: {e}")
            raise
    
    def analyze_product_performance(self) -> Dict[str, Any]:
        """Analyze product performance metrics"""
        try:
            products_query = """
            SELECT 
                product_name,
                category,
                performance_tier,
                ROUND(total_revenue, 2) as revenue,
                ROUND(revenue_last_30d, 2) as revenue_last_30d,
                total_orders,
                total_units_sold,
                days_since_last_sale
            FROM main.fct_product_performance
            ORDER BY total_revenue DESC
            LIMIT 50
            """
            
            # Category summary
            category_query = """
            SELECT 
                category,
                COUNT(*) as product_count,
                ROUND(SUM(total_revenue), 2) as total_revenue,
                ROUND(AVG(total_revenue), 2) as avg_revenue_per_product
            FROM main.fct_product_performance
            GROUP BY category
            ORDER BY total_revenue DESC
            """
            
            products = self.db.execute_query(products_query)
            categories = self.db.execute_query(category_query)
            
            return {
                "top_products": products["rows"],
                "category_performance": categories["rows"],
                "analysis_date": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Product performance analysis failed: {e}")
            raise
    
    def generate_business_insights(self, focus_area: str = "general") -> Dict[str, Any]:
        """Generate business insights based on focus area"""
        insights = []
        
        try:
            if focus_area in ["general", "revenue"]:
                # Revenue insights
                revenue_insights = self._analyze_revenue_patterns()
                insights.extend(revenue_insights)
            
            if focus_area in ["general", "customers"]:
                # Customer insights
                customer_insights = self._analyze_customer_patterns()
                insights.extend(customer_insights)
            
            if focus_area in ["general", "products"]:
                # Product insights
                product_insights = self._analyze_product_patterns()
                insights.extend(product_insights)
            
            return {
                "insights": insights,
                "focus_area": focus_area,
                "generated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Business insights generation failed: {e}")
            raise
    
    def _analyze_revenue_patterns(self) -> List[Dict[str, Any]]:
        """Analyze revenue patterns and trends"""
        insights = []
        
        try:
            # Monthly growth analysis
            growth_query = """
            WITH monthly_revenue AS (
                SELECT 
                    order_year,
                    order_month,
                    SUM(total_revenue) as revenue
                FROM main.fct_monthly_revenue
                GROUP BY order_year, order_month
                ORDER BY order_year, order_month
            ),
            growth_calc AS (
                SELECT 
                    *,
                    LAG(revenue) OVER (ORDER BY order_year, order_month) as prev_revenue,
                    (revenue - LAG(revenue) OVER (ORDER BY order_year, order_month)) / 
                    LAG(revenue) OVER (ORDER BY order_year, order_month) * 100 as growth_rate
                FROM monthly_revenue
            )
            SELECT 
                order_year || '-' || LPAD(order_month::TEXT, 2, '0') as period,
                revenue,
                ROUND(growth_rate, 2) as growth_rate
            FROM growth_calc
            WHERE growth_rate IS NOT NULL
            ORDER BY order_year DESC, order_month DESC
            LIMIT 6
            """
            
            growth_data = self.db.execute_query(growth_query)
            
            if growth_data["rows"]:
                latest_growth = growth_data["rows"][0]["growth_rate"]
                avg_growth = sum(row["growth_rate"] for row in growth_data["rows"]) / len(growth_data["rows"])
                
                if latest_growth > avg_growth * 1.2:
                    insights.append({
                        "type": "revenue_acceleration",
                        "title": "Revenue Growth Accelerating",
                        "description": f"Latest month shows {latest_growth}% growth vs {avg_growth:.1f}% average",
                        "confidence": 0.85,
                        "recommendations": [
                            "Investigate successful marketing channels",
                            "Scale winning strategies",
                            "Prepare inventory for increased demand"
                        ]
                    })
                elif latest_growth < avg_growth * 0.5:
                    insights.append({
                        "type": "revenue_deceleration",
                        "title": "Revenue Growth Slowing",
                        "description": f"Latest month shows {latest_growth}% growth vs {avg_growth:.1f}% average",
                        "confidence": 0.80,
                        "recommendations": [
                            "Review marketing effectiveness",
                            "Analyze customer acquisition costs",
                            "Consider promotional campaigns"
                        ]
                    })
        
        except Exception as e:
            logger.error(f"Revenue pattern analysis failed: {e}")
        
        return insights
    
    def _analyze_customer_patterns(self) -> List[Dict[str, Any]]:
        """Analyze customer behavior patterns"""
        insights = []
        
        try:
            # At-risk customers analysis
            at_risk_query = """
            SELECT 
                COUNT(*) as at_risk_count,
                ROUND(AVG(lifetime_revenue), 2) as avg_value,
                ROUND(SUM(lifetime_revenue), 2) as total_at_risk_value
            FROM main.dim_customers
            WHERE customer_segment = 'At Risk'
            """
            
            at_risk_data = self.db.execute_query(at_risk_query)
            
            if at_risk_data["rows"] and at_risk_data["rows"][0]["at_risk_count"] > 0:
                at_risk_info = at_risk_data["rows"][0]
                insights.append({
                    "type": "customer_at_risk",
                    "title": "High-Value Customers At Risk",
                    "description": f"{at_risk_info['at_risk_count']} customers at risk representing ${at_risk_info['total_at_risk_value']:,.2f} in potential lost revenue",
                    "confidence": 0.90,
                    "recommendations": [
                        "Launch targeted win-back campaigns",
                        "Offer personalized incentives",
                        "Conduct customer satisfaction surveys"
                    ]
                })
        
        except Exception as e:
            logger.error(f"Customer pattern analysis failed: {e}")
        
        return insights
    
    def _analyze_product_patterns(self) -> List[Dict[str, Any]]:
        """Analyze product performance patterns"""
        insights = []
        
        try:
            # Low performing products analysis
            declining_query = """
            SELECT 
                COUNT(*) as low_performing_count,
                ROUND(SUM(total_revenue), 2) as low_performing_revenue,
                ROUND(AVG(days_since_last_sale), 2) as avg_days_since_sale
            FROM main.fct_product_performance
            WHERE performance_tier = 'Other' 
              AND days_since_last_sale > 30
            """
            
            declining_data = self.db.execute_query(declining_query)
            
            if declining_data["rows"] and declining_data["rows"][0]["low_performing_count"] > 0:
                declining_info = declining_data["rows"][0]
                insights.append({
                    "type": "product_low_performance",
                    "title": "Low Performing Products Need Attention",
                    "description": f"{declining_info['low_performing_count']} products with no recent sales (avg {declining_info['avg_days_since_sale']:.0f} days), representing ${declining_info['low_performing_revenue']:,.2f} in revenue",
                    "confidence": 0.85,
                    "recommendations": [
                        "Review pricing strategy for low-performing products",
                        "Consider promotional campaigns to boost sales",
                        "Evaluate inventory levels and discontinuation candidates",
                        "Analyze customer feedback for these products"
                    ]
                })
        
        except Exception as e:
            logger.error(f"Product pattern analysis failed: {e}")
        
        return insights

# Initialize services
db_manager = DatabaseManager(DB_PATH)
analytics_engine = BusinessAnalytics(db_manager)

# Create MCP server
server = Server("silism-commerce-360")

# ===== MCP TOOLS =====

@server.list_tools()
async def handle_list_tools() -> List[Tool]:
    """List all available MCP tools"""
    return [
        Tool(
            name="execute_sql_query",
            description="Execute SQL queries against the e-commerce data warehouse",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "SQL query to execute"
                    },
                    "limit": {
                        "type": "integer", 
                        "description": "Maximum number of rows to return",
                        "default": 100
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_table_schema",
            description="Get schema information for a specific table",
            inputSchema={
                "type": "object",
                "properties": {
                    "table_name": {
                        "type": "string",
                        "description": "Name of the table (e.g., 'main.dim_customers')"
                    }
                },
                "required": ["table_name"]
            }
        ),
        Tool(
            name="analyze_business_metrics",
            description="Generate comprehensive business analytics and insights",
            inputSchema={
                "type": "object",
                "properties": {
                    "focus_area": {
                        "type": "string",
                        "enum": ["general", "revenue", "customers", "products"],
                        "description": "Area to focus the analysis on",
                        "default": "general"
                    }
                }
            }
        ),
        Tool(
            name="get_executive_dashboard",
            description="Get executive dashboard with key business metrics",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="analyze_customer_segments",
            description="Analyze customer segmentation and behavior patterns",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="analyze_product_performance",
            description="Analyze product performance and identify opportunities",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> List[TextContent]:
    """Handle tool execution requests"""
    try:
        if name == "execute_sql_query":
            query = arguments.get("query", "")
            limit = arguments.get("limit", 100)
            
            if not query.strip():
                return [TextContent(
                    type="text",
                    text="Error: Query cannot be empty"
                )]
            
            # Security validation
            dangerous_keywords = ["DROP", "DELETE", "TRUNCATE", "INSERT", "UPDATE", "ALTER", "CREATE"]
            query_upper = query.upper()
            
            for keyword in dangerous_keywords:
                if keyword in query_upper:
                    return [TextContent(
                        type="text",
                        text=f"Error: Query contains dangerous operation: {keyword}"
                    )]
            
            result = db_manager.execute_query(query, limit)
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "get_table_schema":
            table_name = arguments.get("table_name", "")
            
            if not table_name:
                return [TextContent(
                    type="text",
                    text="Error: Table name is required"
                )]
            
            schema = db_manager.get_table_schema(table_name)
            
            return [TextContent(
                type="text",
                text=json.dumps(schema, indent=2)
            )]
        
        elif name == "analyze_business_metrics":
            focus_area = arguments.get("focus_area", "general")
            insights = analytics_engine.generate_business_insights(focus_area)
            
            return [TextContent(
                type="text",
                text=json.dumps(insights, indent=2)
            )]
        
        elif name == "get_executive_dashboard":
            dashboard = analytics_engine.get_executive_summary()
            
            return [TextContent(
                type="text",
                text=json.dumps(dashboard, indent=2)
            )]
        
        elif name == "analyze_customer_segments":
            segments = analytics_engine.analyze_customer_segments()
            
            return [TextContent(
                type="text",
                text=json.dumps(segments, indent=2)
            )]
        
        elif name == "analyze_product_performance":
            products = analytics_engine.analyze_product_performance()
            
            return [TextContent(
                type="text",
                text=json.dumps(products, indent=2)
            )]
        
        else:
            return [TextContent(
                type="text",
                text=f"Error: Unknown tool '{name}'"
            )]
    
    except Exception as e:
        logger.error(f"Tool execution failed for {name}: {e}")
        return [TextContent(
            type="text",
            text=f"Error executing tool '{name}': {str(e)}"
        )]

# ===== MCP RESOURCES =====

@server.list_resources()
async def handle_list_resources() -> List[Resource]:
    """List all available MCP resources"""
    return [
        Resource(
            uri="silism://database/tables",
            name="Database Tables",
            description="List of all available database tables",
            mimeType="application/json"
        ),
        Resource(
            uri="silism://analytics/executive-summary",
            name="Executive Summary",
            description="High-level business metrics and KPIs",
            mimeType="application/json"
        ),
        Resource(
            uri="silism://analytics/customer-segments",
            name="Customer Segments",
            description="Customer segmentation analysis",
            mimeType="application/json"
        ),
        Resource(
            uri="silism://analytics/product-performance",
            name="Product Performance",
            description="Product performance metrics and analysis",
            mimeType="application/json"
        ),
        Resource(
            uri="silism://schema/warehouse",
            name="Data Warehouse Schema",
            description="Complete schema of the data warehouse",
            mimeType="application/json"
        )
    ]

@server.read_resource()
async def handle_read_resource(uri: str) -> str:
    """Handle resource read requests"""
    try:
        if uri == "silism://database/tables":
            tables = db_manager.list_tables()
            return json.dumps({
                "tables": tables,
                "count": len(tables),
                "last_updated": datetime.now().isoformat()
            }, indent=2)
        
        elif uri == "silism://analytics/executive-summary":
            summary = analytics_engine.get_executive_summary()
            return json.dumps(summary, indent=2)
        
        elif uri == "silism://analytics/customer-segments":
            segments = analytics_engine.analyze_customer_segments()
            return json.dumps(segments, indent=2)
        
        elif uri == "silism://analytics/product-performance":
            products = analytics_engine.analyze_product_performance()
            return json.dumps(products, indent=2)
        
        elif uri == "silism://schema/warehouse":
            tables = db_manager.list_tables()
            schema_info = {}
            
            for table in tables[:10]:  # Limit to first 10 tables for performance
                try:
                    schema_info[table] = db_manager.get_table_schema(table)
                except Exception as e:
                    schema_info[table] = {"error": str(e)}
            
            return json.dumps({
                "schemas": schema_info,
                "total_tables": len(tables),
                "generated_at": datetime.now().isoformat()
            }, indent=2)
        
        else:
            raise Exception(f"Unknown resource URI: {uri}")
    
    except Exception as e:
        logger.error(f"Resource read failed for {uri}: {e}")
        return json.dumps({"error": str(e)}, indent=2)

# ===== MCP PROMPTS =====

@server.list_prompts()
async def handle_list_prompts() -> List[Prompt]:
    """List all available MCP prompts"""
    return [
        Prompt(
            name="business_analyst",
            description="Act as a senior business analyst for e-commerce data analysis",
            arguments=[
                PromptArgument(
                    name="question",
                    description="Business question to analyze",
                    required=True
                ),
                PromptArgument(
                    name="context",
                    description="Additional context or constraints",
                    required=False
                )
            ]
        ),
        Prompt(
            name="sql_generator",
            description="Generate SQL queries for business questions",
            arguments=[
                PromptArgument(
                    name="question",
                    description="Business question to convert to SQL",
                    required=True
                ),
                PromptArgument(
                    name="tables",
                    description="Specific tables to focus on",
                    required=False
                )
            ]
        ),
        Prompt(
            name="data_storyteller",
            description="Create compelling narratives from data insights",
            arguments=[
                PromptArgument(
                    name="data",
                    description="Data or insights to create story from",
                    required=True
                ),
                PromptArgument(
                    name="audience",
                    description="Target audience (executives, analysts, etc.)",
                    required=False
                )
            ]
        )
    ]

@server.get_prompt()
async def handle_get_prompt(name: str, arguments: dict) -> PromptMessage:
    """Handle prompt requests"""
    try:
        if name == "business_analyst":
            question = arguments.get("question", "")
            context = arguments.get("context", "")
            
            # Get current business data for context
            executive_summary = analytics_engine.get_executive_summary()
            customer_segments = analytics_engine.analyze_customer_segments()
            
            system_prompt = f"""You are a senior business analyst for Silism Commerce, an e-commerce company. 
You have access to comprehensive business data and should provide data-driven insights and recommendations.

Current Business Context:
- Total Revenue: ${executive_summary['key_metrics'].get('total_revenue', 0):,.2f}
- Total Customers: {executive_summary['key_metrics'].get('total_customers', 0):,}
- Total Orders: {executive_summary['key_metrics'].get('total_orders', 0):,}
- Customer Segments: {len(customer_segments['segments'])} segments identified

Question: {question}
{f'Additional Context: {context}' if context else ''}

Please provide:
1. Data-driven analysis
2. Key insights and trends
3. Actionable recommendations
4. Potential risks or opportunities
5. Specific metrics to support your analysis

Use the available MCP tools to query data as needed to support your analysis."""

            return PromptMessage(
                role=Role.user,
                content=TextContent(type="text", text=system_prompt)
            )
        
        elif name == "sql_generator":
            question = arguments.get("question", "")
            tables = arguments.get("tables", "")
            
            # Get available tables
            available_tables = db_manager.list_tables()
            
            system_prompt = f"""You are an expert SQL analyst. Generate SQL queries to answer business questions using the Silism Commerce data warehouse.

Available Tables:
{chr(10).join(f'- {table}' for table in available_tables)}

Key Tables:
- main.dim_customers: Customer dimension with segments, LTV, CLV
- main.fct_monthly_revenue: Monthly revenue facts by customer
- main.fct_product_performance: Product performance metrics
- main.fct_customer_journey: Customer journey and behavior data
- main.fct_cohort_analysis: Customer cohort retention analysis

Question: {question}
{f'Focus on tables: {tables}' if tables else ''}

Generate a SQL query that:
1. Answers the business question accurately
2. Uses appropriate JOINs and aggregations
3. Includes relevant filters and sorting
4. Limits results to reasonable size (LIMIT 100)
5. Uses proper column aliases for readability

Return only the SQL query, no explanations."""

            return PromptMessage(
                role=Role.user,
                content=TextContent(type="text", text=system_prompt)
            )
        
        elif name == "data_storyteller":
            data = arguments.get("data", "")
            audience = arguments.get("audience", "executives")
            
            system_prompt = f"""You are a data storytelling expert who creates compelling narratives from business data.

Data to analyze: {data}
Target audience: {audience}

Create a compelling data story that:
1. Starts with a clear headline/key message
2. Provides context and background
3. Highlights the most important insights
4. Uses storytelling techniques to engage the audience
5. Ends with clear, actionable recommendations
6. Adapts tone and complexity for the target audience

Structure your response as:
- Executive Summary (2-3 sentences)
- Key Findings (3-5 bullet points)
- Deep Dive Analysis (2-3 paragraphs)
- Recommendations (3-5 actionable items)
- Next Steps

Make it engaging and actionable for {audience}."""

            return PromptMessage(
                role=Role.user,
                content=TextContent(type="text", text=system_prompt)
            )
        
        else:
            raise Exception(f"Unknown prompt: {name}")
    
    except Exception as e:
        logger.error(f"Prompt generation failed for {name}: {e}")
        return PromptMessage(
            role=Role.user,
            content=TextContent(type="text", text=f"Error generating prompt '{name}': {str(e)}")
        )

async def main():
    """Main server entry point"""
    logger.info("🚀 Starting Silism Commerce 360 MCP Server")
    logger.info(f"📊 Database: {DB_PATH}")
    logger.info(f"🔧 Max query rows: {MAX_QUERY_ROWS}")
    
    # Test database connection
    try:
        tables = db_manager.list_tables()
        logger.info(f"✅ Database connected - {len(tables)} tables available")
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        sys.exit(1)
    
    # Run MCP server
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="silism-commerce-360",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={}
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())