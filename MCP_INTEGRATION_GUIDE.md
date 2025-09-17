# MCP Task - Real LLM Integration Setup

## Overview
This guide helps you integrate the MCP Task demo with real LLM servers and test the complete functionality.

## Quick Setup Steps

### 1. Start ERPNext Development Server

```bash
# Navigate to your ERPNext directory
cd /home/mansy
source frappe-env/bin/activate
cd budget-bench

# Start the development server
bench start
```

### 2. Access the Demo

Once ERPNext is running, you can access the demo at:
```
http://localhost:8000/demo
```

### 3. Test Chat Functionality

The demo now includes:
- ✅ Real API integration with MCP Task backend
- ✅ Advanced message formatting (bold, italic, code blocks)
- ✅ Error handling with specific error messages
- ✅ Example command buttons for quick testing
- ✅ Tool usage indicators
- ✅ Better visual styling

### 4. Example Commands to Try

Click the example buttons or type these commands:

**Document Creation:**
- "Create a customer named ABC Corporation"
- "Create a todo task: Follow up with client"
- "Make a new item called Product X"

**Document Retrieval:**
- "Get customer details for [customer-name]"
- "Show me user Administrator"
- "Find sales order SO-2024-001"

**Document Listing:**
- "List all customers"
- "Show open todos"
- "List users by role Sales User"

**Tool Information:**
- "Show me available tools"
- "What can you help me with?"
- "List MCP capabilities"

## Advanced Integration Options

### Option 1: Claude Desktop Integration

Create `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "erpnext-mcp": {
      "command": "python",
      "args": ["-m", "mcp_bridge", "--url", "http://localhost:8000/api/method/mcp_task.api.handle_mcp_request"],
      "env": {
        "API_KEY": "your-api-key",
        "API_SECRET": "your-api-secret"
      }
    }
  }
}
```

### Option 2: OpenAI Custom Actions

Configure webhook URL:
```
POST http://localhost:8000/api/method/mcp_task.api.handle_mcp_request
```

Headers:
```
Authorization: token YOUR_API_KEY:YOUR_API_SECRET
Content-Type: application/json
```

### Option 3: Direct MCP Protocol Testing

Test with curl commands:

```bash
# Initialize connection
curl -X POST http://localhost:8000/api/method/mcp_task.api.handle_mcp_request \
  -H "Content-Type: application/json" \
  -H "Authorization: token YOUR_API_KEY:YOUR_API_SECRET" \
  -d '{
    "jsonrpc": "2.0",
    "method": "initialize",
    "params": {
      "protocolVersion": "2024-11-05",
      "capabilities": {}
    },
    "id": 1
  }'

# List available tools
curl -X POST http://localhost:8000/api/method/mcp_task.api.handle_mcp_request \
  -H "Content-Type: application/json" \
  -H "Authorization: token YOUR_API_KEY:YOUR_API_SECRET" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/list",
    "params": {},
    "id": 2
  }'

# Execute a tool
curl -X POST http://localhost:8000/api/method/mcp_task.api.handle_mcp_request \
  -H "Content-Type: application/json" \
  -H "Authorization: token YOUR_API_KEY:YOUR_API_SECRET" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
      "name": "list_documents",
      "arguments": {
        "doctype": "User",
        "fields": ["name", "full_name"],
        "limit": 5
      }
    },
    "id": 3
  }'
```

## API Credentials Setup

To get API credentials for testing:

1. **Login to ERPNext**: Go to `http://localhost:8000`
2. **Login as Administrator**: Use your admin credentials
3. **Navigate to User Settings**: Settings → Users → Administrator
4. **Generate API Keys**: Go to "API Access" section and click "Generate Keys"
5. **Copy the credentials**: Save the API Key and Secret for testing

## Demo Features

### Enhanced Chat Interface
- **Smart Responses**: Context-aware responses based on message analysis
- **Tool Integration**: Automatic tool selection and execution
- **Error Handling**: Detailed error messages with resolution suggestions
- **Visual Indicators**: Shows when tools are being used
- **Example Commands**: Quick-start buttons for common operations

### Real-time Tool Execution
- **Create Documents**: Real ERPNext document creation
- **Read Documents**: Retrieve and display document details
- **Update Documents**: Modify existing records
- **List Documents**: Search and filter with advanced criteria
- **Delete Documents**: Safe deletion with dependency checking

### Permission Integration
- **Role-based Access**: Respects ERPNext user roles
- **Field Filtering**: Hide sensitive fields based on permissions
- **Operation Restrictions**: Control create/read/update/delete access
- **Audit Logging**: Complete activity tracking

## Troubleshooting

### Common Issues

**1. "Connection Error"**
- Ensure ERPNext is running on port 8000
- Check that MCP Task app is installed and built

**2. "Authentication Required"**
- Login to ERPNext in another browser tab
- Or provide API credentials in the request headers

**3. "API Endpoint Not Found"**
- Verify MCP Task is properly installed: `bench --site [site-name] list-apps`
- Rebuild the app: `bench build --app mcp_task`

**4. "Permission Denied"**
- Check user has appropriate ERPNext permissions
- Review MCP Permission Configuration settings

### Debug Mode

Enable debug logging by adding to your site config:
```json
{
  "developer_mode": 1,
  "logging": 2
}
```

### Support

For issues or questions:
1. Check the ERPNext error logs: `tail -f sites/[site-name]/logs/frappe.log`
2. Review MCP Task specific logs in the logs directory
3. Use browser developer tools to inspect network requests
4. Test individual MCP protocol methods using curl commands

## Next Steps

Once the demo is working:
1. **Production Deployment**: Configure for production environment
2. **Custom Tools**: Add your own business-specific tools
3. **Permission Tuning**: Set up organization-specific access controls
4. **LLM Integration**: Connect with your preferred LLM service
5. **Monitoring**: Set up comprehensive logging and monitoring

The demo provides a complete working example of MCP protocol integration with ERPNext, suitable for both development and production use cases.
