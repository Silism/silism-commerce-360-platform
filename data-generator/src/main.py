import os
import sys
import logging
import time
from typing import Dict, Any, List
from .database import create_tables, insert_data, get_db_connection
from .generator import (generate_web_events, generate_marketing_spend, 
                       generate_incidents, generate_support_tickets, 
                       generate_customers, generate_products, 
                       generate_orders, update_product_costs, generate_payments)
from .kafka_producer import KafkaEventProducer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def wait_for_database(max_retries=30, delay=2):
    """Wait for the database to become available."""
    import os
    import psycopg2
    import time
    
    db_params = {
        'dbname': os.getenv('POSTGRES_DB', 'ecom'),
        'user': os.getenv('POSTGRES_USER', 'silism'),
        'password': os.getenv('POSTGRES_PASSWORD', 'silism123'),  # TODO: Remove default for production
        'host': os.getenv('DB_HOST', 'postgres'),
        'port': os.getenv('DB_PORT', '5432')
    }
    
    for attempt in range(max_retries):
        try:
            conn = psycopg2.connect(**db_params)
            logger.info("Successfully connected to the database")

            # Create database if not exists
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM pg_database WHERE datname = 'ecom'")
                if not cur.fetchone():
                    print("Creating database...")
                    cur.execute("CREATE DATABASE ecom;")

            conn.close()
            print("Database is ready!")
            return True
        except Exception as e:
            logger.warning(f"Database connection attempt {attempt + 1}/{max_retries} failed: {str(e)}")
            if attempt < max_retries - 1:
                time.sleep(delay)
    
    logger.error("Failed to connect to the database after multiple attempts")
    return False


class DataGenerator:
    def __init__(self):
        self.kafka_producer = KafkaEventProducer()
        self.data: Dict[str, List[Dict[str, Any]]] = {
            'customers': [],
            'products': [],
            'orders': [],
            'order_items': [],
            'payments': [],
            'incidents': [],
            'support_tickets': [],
            'marketing_spend': []
        }

    def generate_sample_data(self) -> None:
        """Generate all sample data"""
        logger.info("Generating customers...")
        self.data['customers'] = generate_customers(200)
        
        logger.info("Generating products...")
        self.data['products'] = generate_products(100)
        update_product_costs(self.data['products'])  # Set product costs
        
        logger.info("Generating orders and order items...")
        orders, order_items = generate_orders(
            self.data['customers'], 
            self.data['products'], 
            2000  # 2000 orders
        )
        self.data['orders'] = orders
        self.data['order_items'] = order_items
        
        logger.info("Generating payments...")
        self.data['payments'] = generate_payments(self.data['orders'], 2500)  # Some orders may have multiple payments
        
        logger.info("Generating incidents...")
        self.data['incidents'] = generate_incidents(30)  # 30 incidents
        
        logger.info("Generating support tickets...")
        self.data['support_tickets'] = generate_support_tickets(
            self.data['customers'], 
            self.data['orders'], 
            300  # 300 support tickets
        )
        
        logger.info("Generating marketing spend...")
        self.data['marketing_spend'] = generate_marketing_spend(100)  # 100 marketing campaigns

    def load_data_to_postgres(self) -> None:
        """Load generated data into PostgreSQL in the correct order to respect foreign key constraints"""
        logger.info("Creating database tables...")
        create_tables()
        
        logger.info("Loading data into PostgreSQL...")
        
        # First, insert customers and products
        for table_name in ['customers', 'products']:
            records = self.data.get(table_name, [])
            if records:
                logger.info(f"Inserting {len(records)} records into {table_name}...")
                try:
                    insert_data(table_name, records)
                    logger.info(f"Successfully inserted {len(records)} records into {table_name}")
                except Exception as e:
                    logger.error(f"Error inserting into {table_name}: {str(e)}")
                    raise
        
        # Now get the list of valid customer and product IDs from the database
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT customer_id FROM customers")
                valid_customer_ids = {row[0] for row in cur.fetchall()}
                
                cur.execute("SELECT product_id FROM products")
                valid_product_ids = {row[0] for row in cur.fetchall()}
        
        # Filter orders to only include those with valid customer IDs
        valid_orders = [order for order in self.data['orders'] 
                        if order['customer_id'] in valid_customer_ids]
        
        # Update the orders list with only valid orders
        self.data['orders'] = valid_orders
        
        # Now filter order_items to only include those with valid order IDs and product IDs
        valid_order_ids = {order['order_id'] for order in valid_orders}
        self.data['order_items'] = [item for item in self.data['order_items'] 
                                if item['order_id'] in valid_order_ids and 
                                    item['product_id'] in valid_product_ids]
        
        # Filter payments to only include those with valid order IDs
        self.data['payments'] = [payment for payment in self.data['payments'] 
                            if payment['order_id'] in valid_order_ids]
        
        # Filter support tickets to ensure valid customer_id and order_id (if present)
        self.data['support_tickets'] = [ticket for ticket in self.data['support_tickets'] 
                                   if ticket['customer_id'] in valid_customer_ids and 
                                      (ticket['order_id'] is None or ticket['order_id'] in valid_order_ids)]
        
        # Define the order of table insertion to respect foreign key constraints
        tables_in_order = [
            'orders',
            'order_items',
            'payments',
            'incidents',
            'support_tickets',
            'marketing_spend'
        ]
        
        for table_name in tables_in_order:
            records = self.data.get(table_name, [])
            if records:
                logger.info(f"Inserting {len(records)} records into {table_name}...")
                try:
                    insert_data(table_name, records)
                    logger.info(f"Successfully inserted {len(records)} records into {table_name}")
                except Exception as e:
                    logger.error(f"Error inserting into {table_name}: {str(e)}")
                    logger.error(f"First record: {records[0]}")
                    raise

    def stream_events_to_kafka(self) -> None:
        """Stream web events to Kafka only"""
        logger.info("Generating and streaming web events to Kafka...")
        web_events = generate_web_events(self.data['customers'], 10000)  # 10,000 web events
        self.kafka_producer.send_web_events(web_events)
        
        self.kafka_producer.flush()

    def run(self) -> None:
        """Run the data generation process"""
        try:
            start_time = time.time()
            
            # Generate sample data
            self.generate_sample_data()
            
            # Load to PostgreSQL
            self.load_data_to_postgres()
            
            # Stream to Kafka
            self.stream_events_to_kafka()
            
            # Log completion
            duration = time.time() - start_time
            logger.info(f"Data generation completed in {duration:.2f} seconds")
            exit()
            
        except Exception as e:
            logger.error(f"Error during data generation: {str(e)}")
            raise
        finally:
            self.kafka_producer.close()

if __name__ == "__main__":
    if os.getenv('WAIT_FOR_DB', 'false').lower() == 'true':
        if not wait_for_database():
            logger.error("Exiting due to database connection failure")
            sys.exit(1)
    
    generator = DataGenerator()
    generator.run()    