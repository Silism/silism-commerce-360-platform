@echo off
REM Silism Commerce 360 — AI-Native Data Platform
REM This is a wrapper that calls the main bash script with full cross-platform support
REM Synchronized with start-platform.sh

setlocal enabledelayedexpansion

echo.
echo ========================================================================
echo   SILISM DATA PLATFORM - Windows Startup Wrapper
echo ========================================================================
echo.
echo   Starting Silism Data Platform on Windows...
echo   This script will launch the main platform using Git Bash or WSL
echo.

REM Check if Git Bash is available
where bash >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] bash not found!
    echo.
    echo Please install one of the following:
    echo   1. Git for Windows (includes Git Bash^)
    echo      Download: https://git-scm.com/download/win
    echo.
    echo   2. Windows Subsystem for Linux (WSL^)
    echo      Install: wsl --install
    echo.
    pause
    exit /b 1
)

REM Detect bash type (Git Bash or WSL)
bash -c "uname -a" | findstr /i "microsoft" >nul 2>nul
if %errorlevel% equ 0 (
    set BASH_TYPE=WSL
) else (
    set BASH_TYPE=Git Bash
)
echo [INFO] Detected: !BASH_TYPE!
echo.

REM Check if Docker is running
echo [INFO] Checking Docker status...
docker info >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Docker is not running!
    echo.
    echo Please start Docker Desktop:
    echo   1. Open Docker Desktop from the Start menu
    echo   2. Wait for Docker to fully start (whale icon in system tray^)
    echo   3. Run this script again
    echo.
    pause
    exit /b 1
)
echo [SUCCESS] Docker is running
echo.

REM Check if docker-compose is available
echo [INFO] Checking docker-compose...
docker-compose version >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] docker-compose not found!
    echo.
    echo Please install Docker Compose:
    echo   Visit: https://docs.docker.com/compose/install/
    echo.
    pause
    exit /b 1
)
echo [SUCCESS] docker-compose is available
echo.

REM Check if we're in the right directory
if not exist "docker-compose.yaml" (
    echo [ERROR] docker-compose.yaml not found!
    echo.
    echo Please run this script from the project root directory.
    echo Current directory: %CD%
    echo.
    pause
    exit /b 1
)

if not exist "start-platform.sh" (
    echo [ERROR] start-platform.sh not found!
    echo.
    echo The main startup script is missing. Please ensure all files are present.
    echo.
    pause
    exit /b 1
)

REM Show available options if help is requested
if "%1"=="--help" (
    echo.
    echo ========================================================================
    echo   USAGE GUIDE
    echo ========================================================================
    echo.
    echo Usage: %0 [OPTION]
    echo.
    echo Options:
    echo   (no args^)    Start the complete platform (with cleanup^)
    echo   --no-cleanup Start the platform without cleaning up existing containers/volumes
    echo   --logs       Show recent logs from all services
    echo   --stop       Stop all services
    echo   --restart    Restart all services
    echo   --status     Show status of all services
    echo   --help       Show this help message
    echo.
    echo Platform Components:
    echo   * Core: PostgreSQL, Kafka, DuckDB
    echo   * Pipeline: Airflow (scheduler, webserver^)
    echo   * AI: Ollama, MCP Server
    echo   * UI: Streamlit Dashboard, Kafka UI
    echo   * Monitoring: Grafana, Prometheus, Jaeger, Loki
    echo.
    echo Windows-Specific Notes:
    echo   * This script requires Git Bash or WSL
    echo   * Docker Desktop must be running
    echo   * URLs use localhost (or 127.0.0.1 if localhost doesn't work^)
    echo   * Windows Firewall may prompt for Docker access
    echo.
    echo After startup, access services at:
    echo   * Streamlit Dashboard: http://localhost:8501
    echo   * Airflow UI:          http://localhost:8080
    echo   * Grafana:             http://localhost:3000
    echo   * MCP Server API:      http://localhost:5000
    echo.
    pause
    exit /b 0
)

REM Display startup information
echo ========================================================================
echo   STARTING PLATFORM
echo ========================================================================
echo.
echo [INFO] Bash environment: !BASH_TYPE!
echo [INFO] Docker: Running
echo [INFO] Working directory: %CD%
echo.

REM Handle different command options
if "%1"=="--stop" (
    echo [INFO] Stopping all services...
    echo.
)
if "%1"=="--restart" (
    echo [INFO] Restarting all services...
    echo.
)
if "%1"=="--status" (
    echo [INFO] Checking service status...
    echo.
)
if "%1"=="--logs" (
    echo [INFO] Fetching service logs...
    echo.
)
if "%1"=="" (
    echo [INFO] Starting complete platform with cleanup...
    echo [INFO] This may take several minutes...
    echo.
)
if "%1"=="--no-cleanup" (
    echo [INFO] Starting platform without cleanup...
    echo [INFO] Existing containers and volumes will be preserved...
    echo.
)

REM Call the main bash script with all arguments
echo ========================================================================
echo   EXECUTING MAIN SCRIPT
echo ========================================================================
echo.

bash start-platform.sh %*
set SCRIPT_EXIT_CODE=%errorlevel%

echo.
echo ========================================================================

REM Handle exit code
if %SCRIPT_EXIT_CODE% equ 0 (
    echo   [SUCCESS] Platform startup completed successfully!
    echo ========================================================================
    echo.
    echo Windows-Specific Tips:
    echo   * If URLs don't work with 'localhost', try '127.0.0.1' instead
    echo   * Check Windows Firewall if services are not accessible
    echo   * Docker Desktop manages port forwarding automatically
    echo.
    echo Next Steps:
    echo   1. Open Streamlit Dashboard: http://localhost:8501
    echo   2. Monitor services in Grafana: http://localhost:3000
    echo   3. Check Airflow pipelines: http://localhost:8080
    echo.
    echo To stop the platform:
    echo   %0 --stop
    echo.
    echo To view logs:
    echo   %0 --logs
    echo.
) else (
    echo   [ERROR] Platform startup failed!
    echo ========================================================================
    echo.
    echo Troubleshooting:
    echo   1. Check Docker Desktop is running and healthy
    echo   2. Ensure no other services are using required ports
    echo   3. Review error messages above
    echo   4. Check logs: %0 --logs
    echo   5. Try restarting Docker Desktop
    echo.
    echo Common Issues:
    echo   * Port conflicts: Stop other services using ports 5432, 8080, 8501, etc.
    echo   * Docker memory: Increase Docker Desktop memory allocation
    echo   * WSL issues: Run 'wsl --update' and restart WSL
    echo.
    echo For more help:
    echo   * Documentation: ./monitoring/README.md
    echo   * Run with --help for usage information
    echo.
    pause
    exit /b %SCRIPT_EXIT_CODE%
)

REM Keep window open for a moment to read success message
timeout /t 5 /nobreak >nul

endlocal