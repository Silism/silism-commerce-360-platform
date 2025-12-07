from airflow.decorators import dag, task, task_group
from datetime import datetime
import os

from include.dbt.cosmos_config import DBT_PROJECT_CONFIG, DBT_CONFIG, EXECUTION_CONFIG, config
from cosmos.airflow.task_group import DbtTaskGroup
from cosmos.constants import LoadMode
from cosmos.config import RenderConfig
from typing import Dict, Any, Optional
from airflow.operators.dummy import DummyOperator

# import dlt
# from dlt.source.sql_database import sql_database

@dag(
    start_date=datetime(2025, 1, 1),
    schedule=None,
    catchup=False,
    tags=['ecom', 'dlt', 'dbt', 'soda'],
    dag_id='ecom_data_pipeline',
    description='E-commerce Data Pipeline with Soda, dlt, and dbt',
    max_active_tasks=1,  # Add this to ensure only one task runs at a time(duckdb does not support multiple runs)
    max_active_runs=1    # Add this to ensure only one DAG run at a time(duckdb does not support multiple runs)
)
def silism_ecom_360_dag():
    """
    Silism Ecom 360 DAG
    
    Configurable via .env file:
    - DBT_TARGET: snowflake, databricks, or duckdb
    - USE_SODA: true or false
    """

    print(f"🚀 Starting DAG with configuration:")
    print(f"   📦 Data Warehouse: {config.dbt_target}")
    print(f"   🧪 Data Quality (Soda): {'Enabled' if config.use_soda else 'Disabled'}")

    # Soda check before transform
    if config.use_soda:
        @task.external_python(python='/usr/local/airflow/etl_venv/bin/python')
        def soda_scan_sources(scan_name='soda_scan_sources', checks_subpath='sources', data_source='raw_tpch_data_snowflake'):
            from include.soda.check_function import check
            return check(scan_name, data_source, checks_subpath)
        soda_load_check = soda_scan_sources()
    else:
        @task
        def skip_soda_sources():
            print("⏭️  Soda pre-checks skipped (USE_SODA=false)")
            return None
        soda_load_check = skip_soda_sources()
    # I know we tested the source data using Soda, but I also want to demonstrate an alternative approach (for cases where Soda isn't a requirement).
    @task
    def dbt_deps():
        import subprocess
        print(f"🧪 Running dbt deps with target: {config.dbt_target}")
        subprocess.run([
            "/usr/local/airflow/etl_venv/bin/dbt",
            "deps",
            "--project-dir", "/usr/local/airflow/include/dbt",
            "--profiles-dir", "/usr/local/airflow/include/dbt",
            "--profile", "data_pipeline",
            "--target", config.dbt_target
        ], check=True)

    @task
    def run_source_tests():
        import subprocess
        print(f"🧪 Running dbt source tests with target: {config.dbt_target}")
        subprocess.run([
            "/usr/local/airflow/etl_venv/bin/dbt",
            "test",
            "--project-dir", "/usr/local/airflow/include/dbt",
            "--profiles-dir", "/usr/local/airflow/include/dbt",
            "--profile", "data_pipeline",
            "--target", config.dbt_target,
            "--select", "source:tpch"
        ], check=True)

    # ===== Data Ingestion Task Groups =====
    @task_group(group_id='postgres_ingestion')
    def postgres_ingestion_group():
        """Ingest data from PostgreSQL using dlt"""
        import dlt
        from dlt.sources.sql_database import sql_database, sql_table, Table
        from dlt.sources.credentials import ConnectionStringCredentials
        from dlt.destinations import duckdb
        from include.config import get_config
        # from airflow.sdk import chain
        from airflow.models.baseoperator import chain
        
        config = get_config()
        credentials = ConnectionStringCredentials(
            f"postgresql://{os.getenv('POSTGRES_USER', 'silism')}:{os.getenv('POSTGRES_PASSWORD', 'silism123')}@postgres:5432/ecom"
        )  

        def _ingest_table(table_name: str, timestamp_column: Optional[str] = None) -> Dict[str, Any]:
            try:
                pipeline = dlt.pipeline(
                    pipeline_name=f'pg_{table_name}', 
                    destination=duckdb(f"duckdb:///{config.duckdb_path}"), 
                    dataset_name="ecom_warehouse",
                ) 
                source_1 = sql_database(credentials).with_resources(table_name)
                if timestamp_column:
                    # source_1.apply_hints(incremental=dlt.sources.incremental(timestamp_column))
                    # Get the table resource by name and apply hints to it
                    getattr(source_1, table_name).apply_hints(
                        incremental=dlt.sources.incremental(timestamp_column)
                    )
                    load_info = pipeline.run(source_1, write_disposition="merge")
                else:
                    load_info = pipeline.run(source_1, write_disposition="replace")

                # Convert LoadInfo to a simple dict
                result = {
                    "table": table_name,
                    "status": "success",
                    "destination": str(pipeline.pipeline_name),
                    "dataset": pipeline.dataset_name,
                    "timestamp": datetime.utcnow().isoformat()
                }
                print(f"Load info for {table_name}: {result}")
                return result
            except Exception as e:
                error_msg = f"Error ingesting table {table_name}: {e}"
                print(error_msg)
                return {
                    "table": table_name,
                    "status": "failed",
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                }

        # Define tasks for each table
        # tables = [
        #     'customers', 'products', 'orders', 'order_items',
        #     'payments', 'web_events', 'incidents', 'support_tickets',
        #     'marketing_spend'
        # ]
        tables_config = {
            'customers': None,  # From customers table schema
            'products': None,          # From products table schema
            'orders': 'order_date',            # From orders table schema
            'order_items': None,               # No timestamp in schema, but we can use the order's timestamp
            'payments': 'created_at',          # From payments table schema
            'incidents': 'start_time',         # From incidents table schema (could also use created_at)
            'support_tickets': 'created_at',   # From support_tickets table schema
            'marketing_spend': 'spend_date'    # From marketing_spend table schema
        }
        
        tasks = []
        for  table_name, timestamp_column in tables_config.items():
            @task(task_id=f'ingest_pg_{table_name}')
            def ingest_table(tbl=table_name, timestamp_column=timestamp_column):
                return _ingest_table(tbl, timestamp_column)
            tasks.append(ingest_table())
        
        # Create a chain of tasks to run sequentially: it is because of duckdb lock limitation
        if tasks:
            return chain(*tasks)
        return None


    # ===== Kafka Ingestion Task Group =====
    @task_group(group_id='kafka_ingestion')
    def kafka_ingestion_group():
        """Ingest web_events from Kafka using dlt"""
        
        @task(task_id='ingest_kafka_web_events')
        def ingest_web_events_from_kafka():
            """Ingest web_events from Kafka topic using dlt"""
            import dlt
            from dlt.destinations import duckdb
            from include.config import get_config
            from kafka import KafkaConsumer
            import json
            from typing import Iterator, Dict, Any
            
            config = get_config()
            
            def kafka_web_events_source() -> Iterator[Dict[str, Any]]:
                """Custom dlt source for Kafka web_events"""
                consumer = KafkaConsumer(
                    'web_events',
                    bootstrap_servers=['kafka:29092'],
                    group_id='airflow_web_events_consumer',
                    auto_offset_reset='earliest',
                    enable_auto_commit=True,
                    value_deserializer=lambda x: json.loads(x.decode('utf-8')) if x else None,
                    consumer_timeout_ms=30000  # 30 second timeout
                )
                
                print("🔄 Starting to consume web_events from Kafka...")
                message_count = 0
                
                try:
                    for message in consumer:
                        if message.value:
                            message_count += 1
                            # Transform the Kafka message to match the expected schema
                            event_data = {
                                'event_id': message.value.get('event_id'),
                                'session_id': message.value.get('session_id'),
                                'customer_id': message.value.get('customer_id'),
                                'event_type': message.value.get('event_type'),
                                'page_url': message.value.get('page_url', ''),
                                'referrer_url': message.value.get('referrer_url', ''),
                                'device_type': message.value.get('device_type', ''),
                                'browser': message.value.get('browser', ''),
                                'ip_address': message.value.get('ip_address', ''),
                                'event_timestamp': message.value.get('event_timestamp'),
                                'properties': message.value.get('properties', '{}')
                            }
                            yield event_data
                            
                            # Log progress every 1000 messages
                            if message_count % 1000 == 0:
                                print(f"📊 Processed {message_count} web events from Kafka")
                                
                except Exception as e:
                    print(f"❌ Error consuming from Kafka: {e}")
                    raise
                finally:
                    consumer.close()
                    print(f"✅ Kafka consumer closed. Total messages processed: {message_count}")
            
            try:
                # Create dlt pipeline
                pipeline = dlt.pipeline(
                    pipeline_name='kafka_web_events',
                    destination=duckdb(f"duckdb:///{config.duckdb_path}"),
                    dataset_name='ecom_warehouse',
                )
                
                # Create the source
                source = dlt.resource(
                    kafka_web_events_source(),
                    name='web_events',
                    write_disposition='append'  # Append new events
                )
                
                # Run the pipeline
                load_info = pipeline.run(source)
                
                result = {
                    "source": "kafka",
                    "topic": "web_events", 
                    "status": "success",
                    "pipeline": pipeline.pipeline_name,
                    "dataset": pipeline.dataset_name,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                print(f"✅ Kafka web_events ingestion completed: {result}")
                return result
                
            except Exception as e:
                error_msg = f"❌ Error ingesting web_events from Kafka: {e}"
                print(error_msg)
                return {
                    "source": "kafka",
                    "topic": "web_events",
                    "status": "failed", 
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                }
        
        return ingest_web_events_from_kafka()

    dbt_staging = DbtTaskGroup(
        group_id='dbt_staging',
        project_config=DBT_PROJECT_CONFIG,
        profile_config=DBT_CONFIG,
        execution_config=EXECUTION_CONFIG,        
        render_config=RenderConfig(
            load_method=LoadMode.DBT_LS,
            select=['path:models/staging']
        )
    )

    dbt_marts = DbtTaskGroup(
        group_id='dbt_marts',
        project_config=DBT_PROJECT_CONFIG,
        profile_config=DBT_CONFIG,
        execution_config=EXECUTION_CONFIG,        
        render_config=RenderConfig(
            load_method=LoadMode.DBT_LS,
            select=['path:models/marts']
        )
    )
    start_task = DummyOperator(task_id='start_pipeline')
    end_task = DummyOperator(task_id='end_pipeline')
    # Define task graph
    postgres_ingestion_task_group = postgres_ingestion_group()
    kafka_ingestion_task_group = kafka_ingestion_group()
    dbt_deps_task = dbt_deps()
    dbt_source_tests = run_source_tests()

    # Both ingestion groups can run in parallel, then dbt staging processes all data
    start_task >> dbt_deps_task >> dbt_source_tests 
    dbt_source_tests >> [postgres_ingestion_task_group, kafka_ingestion_task_group] >> dbt_staging >> dbt_marts >> end_task

# Create Airflow dag:
dag = silism_ecom_360_dag()