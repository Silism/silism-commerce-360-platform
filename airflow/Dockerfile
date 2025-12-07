FROM quay.io/astronomer/astro-runtime:11.20.0

# Upgrade root pip
RUN pip install --upgrade pip

# Install additional requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Build one shared venv for Airflow @task.external_python
RUN python -m venv /usr/local/airflow/etl_venv \
    && /usr/local/airflow/etl_venv/bin/pip install --upgrade pip \
    && /usr/local/airflow/etl_venv/bin/pip install --no-cache-dir \
        python-dotenv \
        dlt \
        dlt[duckdb] \
        dlt[postgres] \
        dlt[sql_database] \
        duckdb \
        dbt-snowflake \
        dbt-duckdb \
        sqlalchemy \
        psycopg2-binary \
    && /usr/local/airflow/etl_venv/bin/pip install --no-cache-dir \
        -i https://pypi.cloud.soda.io \
        soda-snowflake==1.12.7