#!/bin/bash

# MCP Task Installation Script
# This script helps install and set up the MCP Task app

echo "🚀 Installing MCP Task - LLM MCP Chat Integration for ERPNext"
echo "================================================================"

# Check if we're in a Frappe bench directory
if [ ! -f "sites/common_site_config.json" ]; then
    echo "❌ Error: This script must be run from the Frappe bench directory"
    exit 1
fi

echo "📥 Installing MCP Task app..."

# Install the app on the site
SITE_NAME=${1:-$(ls sites/ | grep -v common_site_config.json | grep -v assets | head -1)}

if [ -z "$SITE_NAME" ]; then
    echo "❌ Error: No site found. Please specify a site name as an argument."
    echo "Usage: ./install.sh [site-name]"
    exit 1
fi

echo "🔧 Installing on site: $SITE_NAME"

# Install the app
bench --site $SITE_NAME install-app mcp_task

if [ $? -eq 0 ]; then
    echo "✅ MCP Task app installed successfully!"
else
    echo "❌ Error installing MCP Task app"
    exit 1
fi

# Migrate the database
echo "🗄️  Migrating database..."
bench --site $SITE_NAME migrate

if [ $? -eq 0 ]; then
    echo "✅ Database migration completed!"
else
    echo "❌ Error during database migration"
    exit 1
fi

# Build assets
echo "🏗️  Building assets..."
bench build

if [ $? -eq 0 ]; then
    echo "✅ Assets built successfully!"
else
    echo "❌ Error building assets"
    exit 1
fi

echo ""
echo "🎉 MCP Task installation completed successfully!"
echo ""
echo "📋 Next Steps:"
echo "1. Access your ERPNext site: http://localhost:8000"
echo "2. Log in with your credentials"
echo "3. Look for the chat icon in the navbar"
echo "4. Click it to start chatting with the AI assistant!"
echo ""
echo "🔧 Testing:"
echo "- Visit: http://localhost:8000/demo.html for a standalone demo"
echo "- Try creating documents, searching, and asking questions"
echo ""
echo "📚 Documentation:"
echo "- Check README.md for detailed usage instructions"
echo "- See /apps/mcp_task/ for source code"
echo ""
echo "🆘 Support:"
echo "- Email: ahmedmansy265@gmail.com"
echo "- Create issues on GitHub for bugs or feature requests"
