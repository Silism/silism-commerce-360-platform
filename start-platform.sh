#!/bin/bash

# Silism Commerce 360 — AI-Native Data Platform
# Cross-platform startup script for Windows (Git Bash/WSL), macOS, and Linux
# Starts the complete data platform with monitoring

set -e

# Colors for output (cross-platform compatible)
if [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "cygwin" ]] || [[ "$OSTYPE" == "win32" ]]; then
    # Windows - disable colors for better compatibility
    RED=''
    GREEN=''
    YELLOW=''
    BLUE=''
    NC=''
else
    # Unix-like systems (macOS, Linux)
    RED='\033[0;31m'
    GREEN='\033[0;32m'
    YELLOW='\033[1;33m'
    BLUE='\033[0;34m'
    NC='\033[0m' # No Color
fi

# Configuration
COMPOSE_PROJECT_NAME="silism"
MAIN_COMPOSE_FILE="docker-compose.yaml"
MONITORING_COMPOSE_FILE="docker-compose.monitoring.yml"

# Cross-platform compatibility functions
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo "linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        echo "macos"
    elif [[ "$OSTYPE" == "cygwin" ]] || [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
        echo "windows"
    else
        echo "unknown"
    fi
}

# Function to check if command exists (cross-platform)
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check network connectivity (cross-platform)
check_port() {
    local host="$1"
    local port="$2"
    local os_type=$(detect_os)
    
    case "$os_type" in
        "windows")
            # Windows - use PowerShell Test-NetConnection if available, fallback to telnet
            if command_exists powershell.exe; then
                powershell.exe -Command "Test-NetConnection -ComputerName $host -Port $port -InformationLevel Quiet" 2>/dev/null
            else
                # Fallback for older Windows or Git Bash
                timeout 3 bash -c "</dev/tcp/$host/$port" 2>/dev/null
            fi
            ;;
        "macos"|"linux")
            # Unix-like systems - prefer nc, fallback to bash
            if command_exists nc; then
                nc -z "$host" "$port" 2>/dev/null
            else
                timeout 3 bash -c "</dev/tcp/$host/$port" 2>/dev/null
            fi
            ;;
        *)
            # Unknown OS - try bash method
            timeout 3 bash -c "</dev/tcp/$host/$port" 2>/dev/null
            ;;
    esac
}

# Function to print colored output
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

# Function to clean up Docker environment
cleanup_docker_environment() {
    print_status "Cleaning up Docker environment..."
    
    # Stop and remove all containers for this project
    print_status "Stopping and removing existing containers..."
    docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE down --remove-orphans 2>/dev/null || true
    if [ -f "$MONITORING_COMPOSE_FILE" ]; then
        docker-compose -p $COMPOSE_PROJECT_NAME -f $MONITORING_COMPOSE_FILE down --remove-orphans 2>/dev/null || true
    fi
    
    # Remove containers by name pattern (in case some are not managed by compose)
    print_status "Removing any remaining silism containers..."
    containers_to_remove=$(docker ps -a --format "{{.Names}}" | grep -E "^silism-" || true)
    if [ ! -z "$containers_to_remove" ]; then
        echo "$containers_to_remove" | xargs docker rm -f 2>/dev/null || true
    fi
    
    # Remove volumes (including specific volume names used by the project)
    print_status "Removing project volumes..."
    volumes_to_remove=$(docker volume ls --format "{{.Name}}" | grep -E "^silism_|^postgres_data$|^kafka_data$|^duckdb_data$|^grafana_data$|^ollama_models$" || true)
    if [ ! -z "$volumes_to_remove" ]; then
        echo "$volumes_to_remove" | xargs docker volume rm -f 2>/dev/null || true
    fi
    
    # Additional cleanup: remove any orphaned volumes
    print_status "Removing orphaned volumes..."
    docker volume prune -f 2>/dev/null || true
    
    # Remove networks
    print_status "Removing project networks..."
    networks_to_remove=$(docker network ls --format "{{.Name}}" | grep -E "^silism_" || true)
    if [ ! -z "$networks_to_remove" ]; then
        echo "$networks_to_remove" | xargs docker network rm 2>/dev/null || true
    fi
    
    # Clean up dangling images (optional - commented out to avoid removing useful images)
    # print_status "Removing dangling images..."
    # docker image prune -f 2>/dev/null || true
    
    # Clean up build cache (optional - commented out to speed up rebuilds)
    # print_status "Cleaning build cache..."
    # docker builder prune -f 2>/dev/null || true
    
    # Additional cleanup: remove any dangling or unused images from this project
    print_status "Removing unused project images..."
    images_to_remove=$(docker images --format "{{.Repository}}:{{.Tag}}" | grep -E "silism" || true)
    if [ ! -z "$images_to_remove" ]; then
        echo "$images_to_remove" | xargs docker rmi -f 2>/dev/null || true
    fi
    
    print_success "Docker environment cleaned up"
}

# Function to check if Docker is running
check_docker() {
    print_status "Checking Docker status..."
    
    if ! command_exists docker; then
        print_error "Docker is not installed. Please install Docker and try again."
        print_status "Visit: https://docs.docker.com/get-docker/"
        exit 1
    fi
    
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        local os_type=$(detect_os)
        case "$os_type" in
            "windows")
                print_status "On Windows: Start Docker Desktop from the Start menu"
                ;;
            "macos")
                print_status "On macOS: Start Docker Desktop from Applications"
                ;;
            "linux")
                print_status "On Linux: Run 'sudo systemctl start docker' or 'sudo service docker start'"
                ;;
        esac
        exit 1
    fi
    
    if ! command_exists docker-compose; then
        print_error "docker-compose is not installed. Please install docker-compose and try again."
        print_status "Visit: https://docs.docker.com/compose/install/"
        exit 1
    fi
    
    print_success "Docker is running"
}

# Function to check if required files exist
check_files() {
    print_status "Checking required files..."
    
    if [ ! -f "$MAIN_COMPOSE_FILE" ]; then
        print_error "Main compose file not found: $MAIN_COMPOSE_FILE"
        exit 1
    fi
    
    if [ ! -f "$MONITORING_COMPOSE_FILE" ]; then
        print_error "Monitoring compose file not found: $MONITORING_COMPOSE_FILE"
        exit 1
    fi
    
    if [ ! -f ".env" ]; then
        print_warning ".env file not found. Creating from .env.example..."
        if [ -f ".env.example" ]; then
            cp ".env.example" ".env"
            print_success "Created .env file from template"
        else
            print_error "Neither .env nor .env.example found. Please create .env file."
            exit 1
        fi
    fi
    
    print_success "All required files found"
}

# Function to create necessary directories (cross-platform)
create_directories() {
    print_status "Creating necessary directories..."
    
    directories=(
        "duckdb_data"
        "monitoring/grafana/dashboards"
        "monitoring/tempo-data"
        "logs"
    )
    
    for dir in "${directories[@]}"; do
        if [ ! -d "$dir" ]; then
            mkdir -p "$dir"
            print_status "Created directory: $dir"
        fi
    done
    
    # Set permissions for DuckDB data (Unix-like systems only)
    local os_type=$(detect_os)
    if [[ "$os_type" != "windows" ]]; then
        chmod 777 duckdb_data 2>/dev/null || true
    fi
    
    print_success "Directories created successfully"
}

# Function to start core infrastructure
start_core_infrastructure() {
    print_status "Starting core infrastructure (PostgreSQL, Kafka, DuckDB)..."
    
    docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE up -d \
        postgres \
        kafka \
        duckdb
    
    print_status "Waiting for core services to be healthy..."
    sleep 30
    
    # Check if services are healthy
    if docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE ps postgres | grep -q "healthy"; then
        print_success "PostgreSQL is healthy"
    else
        print_warning "PostgreSQL might not be fully ready yet"
    fi
    
    if docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE ps kafka | grep -q "healthy"; then
        print_success "Kafka is healthy"
    else
        print_warning "Kafka might not be fully ready yet"
    fi
}

# Function to start data pipeline services
start_data_services() {
    print_status "Starting data pipeline services..."
    
    docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE up -d \
        data-generator \
        airflow-init \
        airflow-webserver \
        airflow-scheduler
    
    print_status "Waiting for Airflow to initialize..."
    sleep 45
    
    print_success "Data pipeline services started"
}

# Function to start application services
start_app_services() {
    print_status "Starting application services (Ollama, MCP, Streamlit)..."
    
    docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE up -d \
        ollama \
        mcp-server \
        streamlit \
        kafka-ui
    
    print_status "Waiting for application services..."
    sleep 30
    
    print_success "Application services started"
}

# Function to start monitoring stack
start_monitoring() {
    print_status "Starting comprehensive monitoring stack..."
    
    # Start monitoring services
    docker-compose -p $COMPOSE_PROJECT_NAME -f $MONITORING_COMPOSE_FILE up -d
    
    print_status "Waiting for monitoring services to initialize..."
    sleep 45
    
    print_success "Monitoring stack started"
}

# Function to display service URLs
show_service_urls() {
    local os_type=$(detect_os)
    
    echo ""
    echo "🚀 ===== SILISM DATA PLATFORM READY ===== 🚀"
    echo ""
    echo "📊 CORE SERVICES:"
    echo "  • Airflow UI:          http://localhost:8080 (admin/check-.env)"
    echo "  • Streamlit Dashboard: http://localhost:8501"
    echo "  • MCP Server API:      http://localhost:5000"
    echo "  • Kafka UI:            http://localhost:8081"
    echo ""
    echo "🔍 MONITORING & OBSERVABILITY:"
    echo "  • Grafana (Basic):     http://localhost:3000 (auto-login)"
    echo "  • Grafana (Enhanced):  http://localhost:3001 (admin/check-.env)"
    echo "  • Prometheus Metrics:  http://localhost:9090"
    echo "  • AlertManager:        http://localhost:9093"
    echo "  • Jaeger Tracing:      http://localhost:16686"
    echo "  • Uptime Monitoring:   http://localhost:3002"
    echo "  • Loki Logs:           http://localhost:3100"
    echo ""
    echo "🗄️ DATABASES:"
    echo "  • PostgreSQL:          localhost:5433 (check .env for credentials)"
    echo "  • Kafka:               localhost:9092"
    echo ""
    echo "🤖 AI SERVICES:"
    echo "  • Ollama API:          http://localhost:11434"
    echo ""
    echo "📈 METRICS ENDPOINTS:"
    echo "  • Node Exporter:       http://localhost:9100/metrics"
    echo "  • Postgres Exporter:   http://localhost:9187/metrics"
    echo "  • Kafka Exporter:      http://localhost:9308/metrics"
    echo "  • DuckDB Exporter:     http://localhost:9200/metrics"
    echo "  • cAdvisor:            http://localhost:8082"
    echo ""
    echo "📚 DOCUMENTATION:"
    echo "  • Monitoring Guide:    ./monitoring/README.md"
    echo "  • Troubleshooting:     ./monitoring/README.md#troubleshooting"
    echo ""
    
    # OS-specific instructions
    case "$os_type" in
        "windows")
            echo "💻 WINDOWS USERS:"
            echo "  • If URLs don't work, try 127.0.0.1 instead of localhost"
            echo "  • Make sure Windows Firewall allows Docker connections"
            echo "  • For WSL2: URLs should work from Windows browser"
            ;;
        "macos")
            echo "🍎 MACOS USERS:"
            echo "  • All URLs should work directly in your browser"
            echo "  • Docker Desktop manages port forwarding automatically"
            ;;
        "linux")
            echo "🐧 LINUX USERS:"
            echo "  • All URLs should work directly in your browser"
            echo "  • Check firewall settings if URLs are not accessible"
            ;;
    esac
    echo ""
}

# Function to check service health (cross-platform)
check_service_health() {
    print_status "Performing health checks..."
    
    services=(
        "postgres:5433"
        "kafka:9092"
        "airflow-webserver:8080"
        "mcp-server:5000"
        "streamlit:8501"
        "grafana:3000"
        "prometheus:9090"
    )
    
    for service in "${services[@]}"; do
        service_name=$(echo $service | cut -d':' -f1)
        port=$(echo $service | cut -d':' -f2)
        
        if check_port "localhost" "$port"; then
            print_success "$service_name is responding on port $port"
        else
            print_warning "$service_name might not be ready on port $port"
        fi
    done
}

# Function to show logs for troubleshooting
show_logs() {
    if [ "$1" = "--logs" ]; then
        print_status "Showing recent logs from all services..."
        docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE -f $MONITORING_COMPOSE_FILE logs --tail=50
    fi
}

# Function to show help
show_help() {
    echo "Silism Data Platform - Cross-Platform Startup Script"
    echo "===================================================="
    echo ""
    echo "Usage: $0 [OPTION]"
    echo ""
    echo "Options:"
    echo "  (no args)    Start the complete platform (with cleanup)"
    echo "  --no-cleanup Start the platform without cleaning up existing containers/volumes"
    echo "  --logs       Show recent logs from all services"
    echo "  --stop       Stop all services"
    echo "  --restart    Restart all services"
    echo "  --status     Show status of all services"
    echo "  --help       Show this help message"
    echo ""
    echo "Platform Components:"
    echo "  • Core: PostgreSQL, Kafka, DuckDB"
    echo "  • Pipeline: Airflow (scheduler, webserver)"
    echo "  • AI: Ollama, MCP Server"
    echo "  • UI: Streamlit Dashboard, Kafka UI"
    echo "  • Monitoring: Grafana, Prometheus, Jaeger, Loki"
    echo ""
    echo "Supported Platforms:"
    echo "  • Windows (Git Bash, WSL, PowerShell)"
    echo "  • macOS (Terminal, iTerm)"
    echo "  • Linux (bash, zsh)"
    echo ""
}

# Main execution
main() {
    local os_type=$(detect_os)
    
    echo "🏗️  Starting Silism Data Platform with Full Monitoring"
    echo "=================================================="
    echo "🖥️  Detected OS: $os_type"
    echo ""
    
    # Parse command line arguments
    SKIP_CLEANUP=false
    case "${1:-}" in
        --help|-h)
            show_help
            exit 0
            ;;
        --no-cleanup)
            SKIP_CLEANUP=true
            print_warning "Skipping Docker environment cleanup"
            ;;
        --logs)
            show_logs --logs
            exit 0
            ;;
        --stop)
            print_status "Stopping all services..."
            docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE -f $MONITORING_COMPOSE_FILE down
            print_success "All services stopped"
            exit 0
            ;;
        --restart)
            print_status "Restarting all services..."
            docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE -f $MONITORING_COMPOSE_FILE down
            sleep 5
            ;;
        --status)
            print_status "Checking service status..."
            docker-compose -p $COMPOSE_PROJECT_NAME -f $MAIN_COMPOSE_FILE -f $MONITORING_COMPOSE_FILE ps
            exit 0
            ;;
    esac
    
    # Pre-flight checks
    check_docker
    check_files
    create_directories
    
    # Clean up existing Docker environment (unless skipped)
    if [ "$SKIP_CLEANUP" = false ]; then
        cleanup_docker_environment
    fi
    
    # Start services in order
    start_core_infrastructure
    start_data_services
    start_app_services
    start_monitoring
    
    # Post-startup checks
    check_service_health
    show_service_urls
    
    print_success "🎉 Silism Data Platform is fully operational!"
    print_status "Monitor the platform at: http://localhost:3000"
    print_status "Use './start-platform.sh --logs' to view logs"
    print_status "Use './start-platform.sh --stop' to stop all services"
    print_status "Use './start-platform.sh --help' for more options"
}

# Execute main function
main "$@"