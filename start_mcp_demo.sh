#!/bin/bash

# MCP Task - Complete Testing Startup Script
# This script sets up and starts everything needed to test MCP Task with real LLM integration

set -e

echo "🚀 MCP Task - Complete Setup & Test Script"
echo "=========================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
ERPNEXT_DIR="/home/mansy/budget-bench"
FRAPPE_ENV="/home/mansy/frappe-env"
SITE_NAME=""  # Will be detected
BASE_URL="http://localhost:8000"

# Function to print colored output
print_step() {
    echo -e "${BLUE}📋 Step $1:${NC} $2"
}

print_success() {
    echo -e "${GREEN}✅${NC} $1"
}

print_error() {
    echo -e "${RED}❌${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠️${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ️${NC} $1"
}

# Function to check if a service is running
check_service() {
    if curl -s "$1" > /dev/null; then
        return 0
    else
        return 1
    fi
}

# Function to wait for service
wait_for_service() {
    local url=$1
    local timeout=${2:-30}
    local count=0
    
    echo -n "Waiting for service at $url"
    while [ $count -lt $timeout ]; do
        if check_service "$url"; then
            echo ""
            return 0
        fi
        echo -n "."
        sleep 1
        count=$((count + 1))
    done
    echo ""
    return 1
}

# Step 1: Environment Setup
print_step "1" "Setting up environment"

if [ ! -d "$FRAPPE_ENV" ]; then
    print_error "Frappe environment not found at $FRAPPE_ENV"
    print_info "Please ensure Frappe is properly installed"
    exit 1
fi

if [ ! -d "$ERPNEXT_DIR" ]; then
    print_error "ERPNext directory not found at $ERPNEXT_DIR"
    exit 1
fi

print_success "Environment directories found"

# Step 2: Activate Environment
print_step "2" "Activating Frappe environment"

cd "$ERPNEXT_DIR"
source "$FRAPPE_ENV/bin/activate"

print_success "Frappe environment activated"

# Step 3: Detect Site Name
print_step "3" "Detecting site configuration"

if [ -d "sites" ]; then
    SITE_NAME=$(ls sites/ | grep -v "sites.txt" | grep -v "common_site_config.json" | head -1)
    if [ -n "$SITE_NAME" ]; then
        print_success "Detected site: $SITE_NAME"
    else
        print_warning "No site detected, using default configuration"
    fi
else
    print_warning "Sites directory not found"
fi

# Step 4: Check if MCP Task is installed
print_step "4" "Checking MCP Task installation"

if bench --site="${SITE_NAME:-demo.localhost}" list-apps | grep -q "mcp_task"; then
    print_success "MCP Task is installed"
else
    print_warning "MCP Task not found, attempting to install..."
    
    if bench --site="${SITE_NAME:-demo.localhost}" install-app mcp_task; then
        print_success "MCP Task installed successfully"
    else
        print_error "Failed to install MCP Task"
        exit 1
    fi
fi

# Step 5: Build the application
print_step "5" "Building MCP Task application"

if bench build --app mcp_task; then
    print_success "MCP Task built successfully"
else
    print_error "Failed to build MCP Task"
    exit 1
fi

# Step 6: Start ERPNext (if not already running)
print_step "6" "Starting ERPNext development server"

if check_service "$BASE_URL"; then
    print_success "ERPNext is already running at $BASE_URL"
else
    print_info "Starting ERPNext development server..."
    
    # Start bench in background
    nohup bench start > bench_startup.log 2>&1 &
    BENCH_PID=$!
    
    # Wait for ERPNext to start
    if wait_for_service "$BASE_URL" 60; then
        print_success "ERPNext started successfully"
        print_info "Bench process ID: $BENCH_PID"
        echo "$BENCH_PID" > bench.pid
    else
        print_error "ERPNext failed to start within 60 seconds"
        print_info "Check bench_startup.log for details"
        exit 1
    fi
fi

# Step 7: Test MCP API endpoints
print_step "7" "Testing MCP API endpoints"

# Test basic connectivity
if curl -s "$BASE_URL/api/method/mcp_task.api.handle_mcp_request" -X POST \
   -H "Content-Type: application/json" \
   -d '{"jsonrpc": "2.0", "method": "ping", "id": 1}' > /dev/null; then
    print_success "MCP API endpoint is accessible"
else
    print_error "MCP API endpoint is not accessible"
    print_info "Make sure you're logged into ERPNext or have valid API credentials"
fi

# Step 8: Open demo page
print_step "8" "Opening demo interface"

DEMO_URL="$BASE_URL/demo"

if check_service "$DEMO_URL"; then
    print_success "Demo page is accessible at: $DEMO_URL"
    
    # Try to open in browser (if available)
    if command -v xdg-open > /dev/null; then
        print_info "Opening demo in browser..."
        xdg-open "$DEMO_URL" 2>/dev/null || true
    elif command -v open > /dev/null; then
        print_info "Opening demo in browser..."
        open "$DEMO_URL" 2>/dev/null || true
    fi
else
    print_warning "Demo page might not be accessible"
fi

# Step 9: Display testing information
print_step "9" "Setup complete - Testing information"

echo ""
echo "🎉 MCP Task is now ready for testing!"
echo "===================================="
echo ""
echo "📍 Access Points:"
echo "   • Demo Interface: $DEMO_URL"
echo "   • ERPNext Admin: $BASE_URL/desk"
echo "   • MCP API Endpoint: $BASE_URL/api/method/mcp_task.api.handle_mcp_request"
echo ""
echo "🔧 Testing Options:"
echo ""
echo "1. 🌐 Web Demo (Recommended):"
echo "   • Open: $DEMO_URL"
echo "   • Try the example command buttons"
echo "   • Test chat functionality with real ERPNext integration"
echo ""
echo "2. 📟 Command Line Testing:"
echo "   • Run quick tests: ./quick_test.sh"
echo "   • Manual curl commands (see TESTING_GUIDE.md)"
echo "   • MCP Bridge: python3 mcp_bridge.py --url $BASE_URL --test"
echo ""
echo "3. 🔗 LLM Client Integration:"
echo "   • Claude Desktop: Use mcp_bridge.py as MCP server"
echo "   • OpenAI Custom Actions: Configure webhook to MCP API"
echo "   • Direct MCP Protocol: Use JSON-RPC 2.0 requests"
echo ""
echo "📚 Documentation:"
echo "   • Complete Testing Guide: TESTING_GUIDE.md"
echo "   • Integration Guide: MCP_INTEGRATION_GUIDE.md"
echo "   • Example Commands: Try 'Create a customer named Test Corp'"
echo ""
echo "🔐 Authentication:"
echo "   • For API access, generate API keys in ERPNext:"
echo "     Settings → Users → [Your User] → API Access → Generate Keys"
echo ""

# Step 10: Interactive menu
echo "What would you like to do next?"
echo ""
echo "1) Open demo in browser (if not already open)"
echo "2) Run quick API tests"
echo "3) Test MCP bridge"
echo "4) Show example commands"
echo "5) View logs"
echo "9) Exit"
echo ""

while true; do
    read -p "Choose an option (1-5, 9): " choice
    case $choice in
        1)
            if command -v xdg-open > /dev/null; then
                xdg-open "$DEMO_URL"
            elif command -v open > /dev/null; then
                open "$DEMO_URL"
            else
                print_info "Please open $DEMO_URL in your browser"
            fi
            ;;
        2)
            print_info "Running quick API tests..."
            if [ -f "quick_test.sh" ]; then
                ./quick_test.sh
            else
                print_error "quick_test.sh not found"
            fi
            ;;
        3)
            print_info "Testing MCP bridge..."
            python3 mcp_bridge.py --url "$BASE_URL" --test
            ;;
        4)
            echo ""
            echo "📝 Example Commands to try in the demo:"
            echo "   • 'Create a customer named ABC Corporation'"
            echo "   • 'List all users'"
            echo "   • 'Create a todo task: Test MCP integration'"
            echo "   • 'Show me available tools'"
            echo "   • 'Get user Administrator details'"
            echo ""
            ;;
        5)
            if [ -f "bench_startup.log" ]; then
                print_info "Showing recent logs..."
                tail -20 bench_startup.log
            else
                print_info "No startup logs found"
            fi
            ;;
        9)
            break
            ;;
        *)
            print_warning "Invalid option. Please choose 1-5 or 9."
            ;;
    esac
    echo ""
done

print_success "Happy testing! 🚀"

# Optional: Save process information
if [ -f "bench.pid" ]; then
    echo ""
    print_info "To stop ERPNext later, run: kill \$(cat bench.pid)"
fi
