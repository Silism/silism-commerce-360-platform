#!/bin/bash
set -e

echo "🚀 Starting Silism Streamlit Application..."

# Create data directory if it doesn't exist
mkdir -p /app/data

# Check if database exists and is accessible
if [ ! -f "/app/data/silism_commerce.duckdb" ]; then
    echo "⚠️  DuckDB database not found at /app/data/silism_commerce.duckdb"
    echo "📋 The database should be created by your dbt pipeline in Airflow"
    echo "🔄 Please ensure Airflow DAGs have run successfully to populate the database"
    echo "📊 MCP server will create an empty database automatically"
fi

echo "🔧 Starting metrics server..."
python3 /app/metrics_server.py &

echo "🌟 Starting Streamlit application..."
cd /app && streamlit run app.py --server.port=8501 --server.address=0.0.0.0