from typing import List, Dict, Any
from psycopg2.extras import execute_batch
import psycopg2
import os
from contextlib import contextmanager
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

def get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv('POSTGRES_DB', 'ecom'),
        user=os.getenv('POSTGRES_USER', 'silism'),
        password=os.getenv('POSTGRES_PASSWORD', 'silism123'),  # TODO: Remove default for production
        host=os.getenv('DB_HOST', 'postgres'),
        port=os.getenv('DB_PORT', '5432')
    )

def create_tables():
    """Create necessary tables if they don't exist"""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            # Customers table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id VARCHAR(36) PRIMARY KEY,
                first_name VARCHAR(100),
                last_name VARCHAR(100),
                email VARCHAR(255) UNIQUE,
                phone VARCHAR(50),
                address TEXT,
                city VARCHAR(100),
                country VARCHAR(100),
                registration_date TIMESTAMP
            );
            """)

            # Products table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id VARCHAR(36) PRIMARY KEY,
                name VARCHAR(255),
                category VARCHAR(100),
                price DECIMAL(10, 2),
                cost DECIMAL(10, 2),
                stock_quantity INT,
                created_at TIMESTAMP
            );
            """)

            # Orders table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id VARCHAR(36) PRIMARY KEY,
                customer_id VARCHAR(36) REFERENCES customers(customer_id),
                order_date TIMESTAMP,
                total_amount DECIMAL(10, 2),
                status VARCHAR(50),
                shipping_address TEXT
            );
            """)

            # Order items table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                order_item_id VARCHAR(36) PRIMARY KEY,
                order_id VARCHAR(36) REFERENCES orders(order_id),
                product_id VARCHAR(36) REFERENCES products(product_id),
                quantity INT,
                unit_price DECIMAL(10, 2),
                total_price DECIMAL(10, 2)
            );
            """)

            # Payments table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                payment_id VARCHAR(36) PRIMARY KEY,
                order_id VARCHAR(36) REFERENCES orders(order_id),
                amount DECIMAL(10, 2) NOT NULL,
                payment_method VARCHAR(50),
                status VARCHAR(50),
                transaction_id VARCHAR(100),
                created_at TIMESTAMP,
                updated_at TIMESTAMP
            );
            """)

            # Incidents table (for Kafka stream)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id VARCHAR(36) PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                service VARCHAR(100) NOT NULL,
                severity VARCHAR(20) CHECK (severity IN ('critical', 'high', 'medium', 'low')),
                status VARCHAR(20) CHECK (status IN ('open', 'investigating', 'resolved', 'closed')),
                start_time TIMESTAMP NOT NULL,
                end_time TIMESTAMP,
                resolution_time_minutes INTEGER,
                impact_description TEXT,
                created_at TIMESTAMP,
                updated_at TIMESTAMP
            );
            """)

            # Support tickets table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS support_tickets (
                ticket_id VARCHAR(36) PRIMARY KEY,
                customer_id VARCHAR(36) NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
                order_id VARCHAR(36) REFERENCES orders(order_id) ON DELETE SET NULL,
                subject VARCHAR(255) NOT NULL,
                description TEXT,
                status VARCHAR(50),
                priority VARCHAR(20) CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
                assigned_to VARCHAR(100),
                created_at TIMESTAMP,
                resolved_at TIMESTAMP,
                resolution_time_minutes INTEGER
            );
            """)

            # Marketing spend table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS marketing_spend (
                spend_id VARCHAR(36) PRIMARY KEY,
                campaign_name VARCHAR(255) NOT NULL,
                channel VARCHAR(100) NOT NULL,
                spend_date DATE NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                currency VARCHAR(3) DEFAULT 'USD',
                impressions INTEGER,
                clicks INTEGER,
                conversions INTEGER,
                created_at TIMESTAMP
            );
            """)
            conn.commit()

def insert_data(table_name: str, records: List[Dict[str, Any]]) -> None:
    """Insert data into the specified table in batches."""
    if not records:
        return

    # Get column names from the first record
    columns = list(records[0].keys())
    if not columns:
        return

    # Create placeholders for the values
    placeholders = ', '.join(['%s'] * len(columns))
    columns_str = ', '.join([f'"{col}"' for col in columns])
    
    # Build the query
    query = f'INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders}) ON CONFLICT DO NOTHING'
    
    # Prepare the values
    values = []
    for record in records:
        # Convert any UUID objects to strings
        record_values = []
        for col in columns:
            val = record.get(col)
            if val is not None:
                # Convert UUID to string if needed
                if hasattr(val, 'hex'):
                    val = str(val)
                # Ensure string values don't exceed their column's max length
                elif isinstance(val, str) and len(val) > 255:  # Adjust max length as needed
                    val = val[:255]  # Truncate to max length
            record_values.append(val)
        values.append(record_values)

    # Insert in batches
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            try:
                execute_batch(cur, query, values, page_size=100)
                conn.commit()
                logger.info(f"Inserted {len(records)} records into {table_name}")
            except Exception as e:
                conn.rollback()
                logger.error(f"Error inserting into {table_name}: {str(e)}")
                if records:
                    logger.error(f"First record: {records[0]}")
                raise