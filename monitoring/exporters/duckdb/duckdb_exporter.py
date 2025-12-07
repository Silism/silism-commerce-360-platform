#!/usr/bin/env python3
"""
DuckDB Metrics Exporter for Prometheus
Senior Data Engineer / SRE Custom Monitoring Solution

Exports business and technical metrics from DuckDB data warehouse
"""

import os
import time
import logging
import duckdb
import schedule
from prometheus_client import start_http_server, Gauge, Counter, Histogram
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
DUCKDB_PATH = os.getenv('DUCKDB_PATH', '/data/warehouse.duckdb')
METRICS_PORT = int(os.getenv('METRICS_PORT', 9200))
UPDATE_INTERVAL = int(os.getenv('UPDATE_INTERVAL', 60))  # seconds

# Prometheus Metrics
# Business Metrics
revenue_today = Gauge('revenue_today', 'Total revenue for today')
revenue_yesterday = Gauge('revenue_yesterday', 'Total revenue for yesterday')
orders_per_hour = Gauge('orders_per_hour', 'Orders per hour (current)')
orders_per_hour_avg_7d = Gauge('orders_per_hour_avg_7d', 'Average orders per hour (7-day)')
active_customers_today = Gauge('active_customers_today', 'Active customers today')
conversion_rate = Gauge('conversion_rate', 'Conversion rate percentage')

# Data Quality Metrics
dbt_test_failures_total = Gauge('dbt_test_failures_total', 'Total dbt test failures')
data_freshness_minutes = Gauge('data_freshness_minutes', 'Data freshness in minutes', ['table'])
record_count = Gauge('record_count', 'Record count by table', ['schema', 'table'])

# Pipeline Metrics
dlt_pipeline_runs_total = Counter('dlt_pipeline_runs_total', 'Total dlt pipeline runs')
dlt_pipeline_runs_failed_total = Counter('dlt_pipeline_runs_failed_total', 'Failed dlt pipeline runs')
data_ingestion_duration = Histogram('data_ingestion_duration_seconds', 'Data ingestion duration')

# System Metrics
database_size_bytes = Gauge('database_size_bytes', 'Database size in bytes')
table_size_bytes = Gauge('table_size_bytes', 'Table size in bytes', ['schema', 'table'])

class DuckDBExporter:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None
        
    def connect(self):
        """Establish DuckDB connection"""
        try:
            self.conn = duckdb.connect(self.db_path, read_only=True)
            logger.info(f"Connected to DuckDB at {self.db_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to DuckDB: {e}")
            return False
    
    def disconnect(self):
        """Close DuckDB connection"""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def execute_query(self, query):
        """Execute query safely with error handling"""
        try:
            if not self.conn:
                if not self.connect():
                    return None
            return self.conn.execute(query).fetchall()
        except Exception as e:
            logger.error(f"Query failed: {query[:100]}... Error: {e}")
            return None
    
    def update_business_metrics(self):
        """Update business-related metrics"""
        logger.info("Updating business metrics...")
        
        # Today's revenue
        query = """
        SELECT COALESCE(SUM(total_amount), 0) as revenue
        FROM main.fct_orders 
        WHERE DATE(order_date) = CURRENT_DATE
        """
        result = self.execute_query(query)
        if result:
            revenue_today.set(float(result[0][0]))
        
        # Yesterday's revenue
        query = """
        SELECT COALESCE(SUM(total_amount), 0) as revenue
        FROM main.fct_orders 
        WHERE DATE(order_date) = CURRENT_DATE - INTERVAL '1 day'
        """
        result = self.execute_query(query)
        if result:
            revenue_yesterday.set(float(result[0][0]))
        
        # Orders per hour (current)
        query = """
        SELECT COUNT(*) as orders
        FROM main.fct_orders 
        WHERE order_date >= CURRENT_TIMESTAMP - INTERVAL '1 hour'
        """
        result = self.execute_query(query)
        if result:
            orders_per_hour.set(float(result[0][0]))
        
        # Active customers today
        query = """
        SELECT COUNT(DISTINCT customer_id) as active_customers
        FROM main.fct_orders 
        WHERE DATE(order_date) = CURRENT_DATE
        """
        result = self.execute_query(query)
        if result:
            active_customers_today.set(float(result[0][0]))
    
    def update_data_quality_metrics(self):
        """Update data quality metrics"""
        logger.info("Updating data quality metrics...")
        
        # Record counts by table
        tables = [
            ('main', 'fct_orders'),
            ('main', 'fct_monthly_revenue'),
            ('main', 'dim_customers'),
            ('ecom_warehouse', 'orders'),
            ('ecom_warehouse', 'customers'),
            ('ecom_warehouse', 'web_events')
        ]
        
        for schema, table in tables:
            query = f"SELECT COUNT(*) FROM {schema}.{table}"
            result = self.execute_query(query)
            if result:
                record_count.labels(schema=schema, table=table).set(float(result[0][0]))
        
        # Data freshness (example for orders table)
        query = """
        SELECT EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - MAX(order_date))) / 60 as freshness_minutes
        FROM ecom_warehouse.orders
        """
        result = self.execute_query(query)
        if result and result[0][0] is not None:
            data_freshness_minutes.labels(table='orders').set(float(result[0][0]))
    
    def update_system_metrics(self):
        """Update system-level metrics"""
        logger.info("Updating system metrics...")
        
        # Database size (approximate)
        try:
            db_size = os.path.getsize(self.db_path)
            database_size_bytes.set(float(db_size))
        except Exception as e:
            logger.error(f"Failed to get database size: {e}")
    
    def update_all_metrics(self):
        """Update all metrics"""
        try:
            self.update_business_metrics()
            self.update_data_quality_metrics()
            self.update_system_metrics()
            logger.info("Successfully updated all metrics")
        except Exception as e:
            logger.error(f"Error updating metrics: {e}")
        finally:
            # Reconnect on next update to handle connection issues
            self.disconnect()

def main():
    """Main function"""
    logger.info(f"Starting DuckDB Exporter on port {METRICS_PORT}")
    logger.info(f"DuckDB path: {DUCKDB_PATH}")
    logger.info(f"Update interval: {UPDATE_INTERVAL} seconds")
    
    # Initialize exporter
    exporter = DuckDBExporter(DUCKDB_PATH)
    
    # Start Prometheus metrics server
    start_http_server(METRICS_PORT)
    logger.info(f"Metrics server started on port {METRICS_PORT}")
    
    # Schedule metrics updates
    schedule.every(UPDATE_INTERVAL).seconds.do(exporter.update_all_metrics)
    
    # Initial metrics update
    exporter.update_all_metrics()
    
    # Keep the server running
    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == '__main__':
    main()