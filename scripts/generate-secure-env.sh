#!/bin/bash

# Secure Environment Generator Script
# Generates secure passwords and keys for production deployment

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to generate secure password
generate_password() {
    openssl rand -base64 32 | tr -d "=+/" | cut -c1-25
}

# Function to generate Fernet key
generate_fernet_key() {
    python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
}

# Check if required tools are available
check_requirements() {
    print_status "Checking requirements..."
    
    if ! command -v openssl &> /dev/null; then
        print_error "openssl is required but not installed"
        exit 1
    fi
    
    if ! command -v python3 &> /dev/null; then
        print_error "python3 is required but not installed"
        exit 1
    fi
    
    if ! python3 -c "import cryptography" &> /dev/null; then
        print_error "cryptography package is required. Install with: pip install cryptography"
        exit 1
    fi
    
    print_success "All requirements met"
}

# Generate secure environment file
generate_secure_env() {
    local env_file="${1:-.env.secure}"
    
    print_status "Generating secure environment file: $env_file"
    
    # Generate secure passwords
    POSTGRES_PASSWORD=$(generate_password)
    AIRFLOW_ADMIN_PASSWORD=$(generate_password)
    GRAFANA_ADMIN_PASSWORD=$(generate_password)
    MCP_API_KEY=$(generate_password)
    
    # Generate secure keys
    AIRFLOW_FERNET_KEY=$(generate_fernet_key)
    AIRFLOW_SECRET_KEY=$(generate_password)
    GRAFANA_SECRET_KEY=$(generate_password)
    
    # Create secure environment file
    cat > "$env_file" << EOF
# =============================================================================
# SECURE PRODUCTION ENVIRONMENT CONFIGURATION
# Generated on: $(date)
# =============================================================================
# 
# ⚠️  SECURITY WARNING:
# - Keep this file secure and never commit to version control
# - Use different credentials for each environment
# - Rotate credentials regularly
# 
# =============================================================================

# Database Configuration
POSTGRES_USER=silism_prod
POSTGRES_PASSWORD=$POSTGRES_PASSWORD
POSTGRES_DB=ecom_prod

# MCP Server Configuration
MCP_SERVER_HOST=0.0.0.0
MCP_SERVER_PORT=5000
MCP_SERVER_URL="http://mcp-server:5000"
MCP_API_KEY=$MCP_API_KEY

# Streamlit Configuration
STREAMLIT_SERVER_PORT=8501

# Ollama Configuration
OLLAMA_URL=http://ollama:11434
OLLAMA_MODEL=mistral

# Airflow Configuration
AIRFLOW__CORE__EXECUTOR=LocalExecutor
AIRFLOW__CORE__SQL_ALCHEMY_CONN=postgresql+psycopg2://\${POSTGRES_USER}:\${POSTGRES_PASSWORD}@postgres:5432/airflow
AIRFLOW__CORE__LOAD_EXAMPLES=false

# Airflow Security Keys
AIRFLOW__CORE__FERNET_KEY=$AIRFLOW_FERNET_KEY
AIRFLOW__WEBSERVER__SECRET_KEY=$AIRFLOW_SECRET_KEY
AIRFLOW_ADMIN_PASSWORD=$AIRFLOW_ADMIN_PASSWORD

# Airflow User Configuration
_AIRFLOW_DB_UPGRADE=true
_AIRFLOW_WWW_USER_CREATE=true
_AIRFLOW_WWW_USER_USERNAME=admin
_AIRFLOW_WWW_USER_PASSWORD=\${AIRFLOW_ADMIN_PASSWORD}
_AIRFLOW_WWW_USER_FIRSTNAME=Admin
_AIRFLOW_WWW_USER_LASTNAME=User
_AIRFLOW_WWW_USER_ROLE=Admin
_AIRFLOW_WWW_USER_EMAIL=admin@example.com

# Monitoring Configuration
GRAFANA_ADMIN_PASSWORD=$GRAFANA_ADMIN_PASSWORD
GRAFANA_SECRET_KEY=$GRAFANA_SECRET_KEY

# =============================================================================
# CREDENTIAL SUMMARY (for your reference)
# =============================================================================
# PostgreSQL: silism_prod / $POSTGRES_PASSWORD
# Airflow:    admin / $AIRFLOW_ADMIN_PASSWORD  
# Grafana:    admin / $GRAFANA_ADMIN_PASSWORD
# MCP API:    $MCP_API_KEY
# =============================================================================
EOF

    print_success "Secure environment file generated: $env_file"
    print_warning "Please save these credentials securely:"
    echo ""
    echo "📊 PostgreSQL:  silism_prod / $POSTGRES_PASSWORD"
    echo "✈️  Airflow:     admin / $AIRFLOW_ADMIN_PASSWORD"
    echo "📈 Grafana:     admin / $GRAFANA_ADMIN_PASSWORD"
    echo "🔑 MCP API Key: $MCP_API_KEY"
    echo ""
    print_warning "Keep the $env_file file secure and never commit it to version control!"
}

# Main execution
main() {
    echo "🔐 Secure Environment Generator for Silism Data Platform"
    echo "======================================================="
    
    case "${1:-}" in
        --help|-h)
            echo "Usage: $0 [options] [filename]"
            echo ""
            echo "Options:"
            echo "  --help, -h     Show this help message"
            echo "  --check        Check requirements only"
            echo ""
            echo "Arguments:"
            echo "  filename       Output filename (default: .env.secure)"
            echo ""
            echo "Examples:"
            echo "  $0                          # Generate .env.secure"
            echo "  $0 .env.production          # Generate .env.production"
            echo "  $0 --check                  # Check requirements only"
            exit 0
            ;;
        --check)
            check_requirements
            exit 0
            ;;
    esac
    
    check_requirements
    generate_secure_env "$1"
    
    print_success "🎉 Secure environment generation completed!"
    print_status "Next steps:"
    echo "  1. Review the generated credentials"
    echo "  2. Copy $1 to .env for development or use directly for production"
    echo "  3. Deploy with: docker-compose --env-file $1 up -d"
    echo "  4. Store credentials securely (password manager, vault, etc.)"
}

# Execute main function
main "$@"