#!/bin/bash

# Security Validation Script
# Checks for hardcoded credentials and security issues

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

# Initialize counters
ISSUES_FOUND=0
WARNINGS_FOUND=0

# Function to check for hardcoded credentials
check_hardcoded_credentials() {
    print_status "Checking for hardcoded credentials..."
    
    # Patterns to search for
    local patterns=(
        "silism123"
        "admin/admin"
        "password.*admin"
        "FERNET_KEY.*=.*[A-Za-z0-9+/]{40,}"
        "SECRET_KEY.*=.*[A-Za-z0-9+/]{20,}"
    )
    
    # Files to exclude from search
    local exclude_patterns=(
        "*.log"
        "logs/*"
        "target/*"
        "dbt_packages/*"
        "__pycache__/*"
        ".git/*"
        "scripts/validate-security.sh"
        "scripts/generate-secure-env.sh"
        "INFRASTRUCTURE_REVIEW_REPORT.md"
        "SECURITY_FIXES_SUMMARY.md"
        ".env.example"
        "Makefile"
        "monitoring/README.md"
        ".env_backup"
    )
    
    local found_issues=false
    
    for pattern in "${patterns[@]}"; do
        print_status "  Searching for pattern: $pattern"
        
        # Build exclude arguments
        local exclude_args=""
        for exclude in "${exclude_patterns[@]}"; do
            exclude_args="$exclude_args --exclude=$exclude"
        done
        
        # Search for the pattern
        local results=$(grep -r $exclude_args -l "$pattern" . 2>/dev/null || true)
        
        if [ ! -z "$results" ]; then
            print_error "  Found hardcoded credentials in:"
            echo "$results" | while read file; do
                echo "    - $file"
                # Show the actual lines (but mask sensitive data)
                grep -n "$pattern" "$file" | sed 's/silism123/***MASKED***/g' | sed 's/admin/***MASKED***/g' | head -3
            done
            found_issues=true
            ((ISSUES_FOUND++))
        fi
    done
    
    if [ "$found_issues" = false ]; then
        print_success "  No hardcoded credentials found"
    fi
}

# Function to check environment file security
check_env_files() {
    print_status "Checking environment file security..."
    
    # Check if .env files exist and are properly configured
    local env_files=(".env" ".env.production" ".env.staging")
    
    for env_file in "${env_files[@]}"; do
        if [ -f "$env_file" ]; then
            print_status "  Checking $env_file..."
            
            # Check if file has proper permissions
            local perms=$(stat -f "%A" "$env_file" 2>/dev/null || stat -c "%a" "$env_file" 2>/dev/null)
            if [ "$perms" != "600" ] && [ "$perms" != "644" ]; then
                print_warning "  $env_file has permissions $perms (should be 600 or 644)"
                ((WARNINGS_FOUND++))
            fi
            
            # Check for weak passwords
            if grep -q "POSTGRES_PASSWORD=silism123" "$env_file" 2>/dev/null; then
                print_error "  $env_file contains default PostgreSQL password"
                ((ISSUES_FOUND++))
            fi
            
            if grep -q "AIRFLOW_ADMIN_PASSWORD=admin" "$env_file" 2>/dev/null; then
                print_error "  $env_file contains default Airflow password"
                ((ISSUES_FOUND++))
            fi
            
            # Check for proper variable substitution
            if grep -q "postgresql://silism:silism123" "$env_file" 2>/dev/null; then
                print_error "  $env_file contains hardcoded database connection string"
                ((ISSUES_FOUND++))
            fi
        fi
    done
}

# Function to check Docker Compose security
check_docker_compose() {
    print_status "Checking Docker Compose security..."
    
    local compose_files=("docker-compose.yaml" "docker-compose.monitoring.yml")
    
    for compose_file in "${compose_files[@]}"; do
        if [ -f "$compose_file" ]; then
            print_status "  Checking $compose_file..."
            
            # Check for hardcoded passwords
            if grep -q "silism123" "$compose_file"; then
                print_error "  $compose_file contains hardcoded passwords"
                ((ISSUES_FOUND++))
            fi
            
            # Check for proper environment variable usage
            if grep -q "POSTGRES_PASSWORD:-silism123" "$compose_file"; then
                print_warning "  $compose_file uses weak default for POSTGRES_PASSWORD"
                ((WARNINGS_FOUND++))
            fi
            
            # Check for exposed ports without authentication
            if grep -q "ports:" "$compose_file" && ! grep -q "auth" "$compose_file"; then
                print_warning "  $compose_file exposes ports - ensure authentication is configured"
                ((WARNINGS_FOUND++))
            fi
        fi
    done
}

# Function to check file permissions
check_file_permissions() {
    print_status "Checking file permissions..."
    
    # Check script permissions
    local scripts=("scripts/generate-secure-env.sh" "scripts/validate-security.sh" "start-platform.sh")
    
    for script in "${scripts[@]}"; do
        if [ -f "$script" ]; then
            local perms=$(stat -f "%A" "$script" 2>/dev/null || stat -c "%a" "$script" 2>/dev/null)
            if [ "$perms" != "755" ] && [ "$perms" != "744" ]; then
                print_warning "  $script has permissions $perms (should be 755)"
                ((WARNINGS_FOUND++))
            fi
        fi
    done
}

# Function to check for secrets in git
check_git_security() {
    print_status "Checking git security..."
    
    if [ -d ".git" ]; then
        # Check if .env files are tracked
        local tracked_env=$(git ls-files | grep -E "\\.env" || true)
        if [ ! -z "$tracked_env" ]; then
            print_error "  Environment files are tracked in git:"
            echo "$tracked_env" | while read file; do
                echo "    - $file"
            done
            print_error "  Run: git rm --cached <file> to untrack them"
            ((ISSUES_FOUND++))
        fi
        
        # Check gitignore
        if [ -f ".gitignore" ]; then
            if ! grep -q ".env" ".gitignore"; then
                print_error "  .gitignore doesn't exclude .env files"
                ((ISSUES_FOUND++))
            fi
        else
            print_error "  No .gitignore file found"
            ((ISSUES_FOUND++))
        fi
    fi
}

# Function to generate security report
generate_report() {
    echo ""
    echo "🔒 ===== SECURITY VALIDATION REPORT ===== 🔒"
    echo ""
    
    if [ $ISSUES_FOUND -eq 0 ] && [ $WARNINGS_FOUND -eq 0 ]; then
        print_success "✅ No security issues found!"
        echo ""
        echo "🎉 Your infrastructure configuration appears secure."
        echo ""
        echo "📋 Recommendations:"
        echo "  • Regularly rotate credentials"
        echo "  • Use ./scripts/generate-secure-env.sh for production"
        echo "  • Monitor access logs"
        echo "  • Keep dependencies updated"
        return 0
    else
        echo "📊 Security Issues Summary:"
        echo "  🔴 Critical Issues: $ISSUES_FOUND"
        echo "  🟡 Warnings: $WARNINGS_FOUND"
        echo ""
        
        if [ $ISSUES_FOUND -gt 0 ]; then
            print_error "❌ CRITICAL ISSUES FOUND - Must be fixed before production deployment!"
            echo ""
            echo "🔧 Recommended Actions:"
            echo "  1. Run: ./scripts/generate-secure-env.sh .env.production"
            echo "  2. Update all hardcoded credentials with environment variables"
            echo "  3. Remove any tracked .env files from git"
            echo "  4. Review and fix all flagged files"
            echo ""
            return 1
        else
            print_warning "⚠️  Some warnings found - review and address if needed"
            echo ""
            return 0
        fi
    fi
}

# Main execution
main() {
    echo "🔍 Security Validation for Silism Data Platform"
    echo "=============================================="
    echo ""
    
    case "${1:-}" in
        --help|-h)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  --help, -h     Show this help message"
            echo "  --fix          Show fix recommendations"
            echo ""
            echo "This script checks for:"
            echo "  • Hardcoded credentials in code"
            echo "  • Weak default passwords"
            echo "  • Insecure file permissions"
            echo "  • Git security issues"
            echo "  • Environment file security"
            exit 0
            ;;
        --fix)
            echo "🔧 Security Fix Recommendations:"
            echo ""
            echo "1. Generate secure credentials:"
            echo "   ./scripts/generate-secure-env.sh .env.production"
            echo ""
            echo "2. Remove hardcoded credentials:"
            echo "   - Replace all 'silism123' with \${POSTGRES_PASSWORD}"
            echo "   - Replace all 'admin' passwords with \${ADMIN_PASSWORD}"
            echo "   - Use environment variables in all config files"
            echo ""
            echo "3. Secure file permissions:"
            echo "   chmod 600 .env*"
            echo "   chmod 755 scripts/*.sh"
            echo ""
            echo "4. Git security:"
            echo "   git rm --cached .env"
            echo "   echo '.env*' >> .gitignore"
            echo ""
            exit 0
            ;;
    esac
    
    # Run all security checks
    check_hardcoded_credentials
    check_env_files
    check_docker_compose
    check_file_permissions
    check_git_security
    
    # Generate final report
    generate_report
}

# Execute main function
main "$@"