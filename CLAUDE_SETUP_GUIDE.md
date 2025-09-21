# Claude Sonnet Integration Setup Guide

## Overview
The MCP Task app now supports Claude Sonnet integration for intelligent chat responses and automated ERPNext actions. Follow these steps to configure Claude API credentials and start using the AI assistant.

## Prerequisites
1. Claude API key from Anthropic (https://console.anthropic.com/)
2. ERPNext system with MCP Task app installed
3. System Manager or MCP Administrator role

## Setup Steps

### 1. Install Required Python Package
```bash
# Navigate to your frappe-bench directory
cd /path/to/frappe-bench

# Install anthropic package in the environment
./env/bin/pip install anthropic requests
```

### 2. Configure Claude API Settings

1. **Access Settings:**
   - Go to ERPNext Desk
   - Search for "Claude API Settings" in the awesome bar
   - Click on "Claude API Settings" list

2. **Create/Edit Default Settings:**
   - Open the "Default" settings record (created automatically)
   - Or create a new settings record

3. **Configure API Key:**
   - **Setting Name**: Default (or custom name)
   - **API Key**: Your Claude API key from Anthropic (starts with `sk-ant-` or `ant-`)
   - **Model**: Select Claude model (recommended: claude-3-5-sonnet-20241022)
   - **Max Tokens**: 4096 (or adjust as needed)
   - **Temperature**: 0.1 (for more deterministic responses)
   - **Enabled**: Check this box to activate

4. **Advanced Settings:**
   - **API Base URL**: https://api.anthropic.com (default)
   - **Timeout**: 30 seconds
   - **Retry Attempts**: 3
   - **Rate Limit**: 60 requests per minute

### 3. Test Configuration

#### Method 1: API Test
```python
# In ERPNext console or custom script
import frappe
result = frappe.call("mcp_task.api.test_claude_connection")
print(result)
```

#### Method 2: Web Test
- Access the demo page: `https://your-site.com/demo.html`
- Click the chat icon in the navbar
- Send a test message like "Hello"
- Claude should respond intelligently

### 4. Grant User Permissions

1. **Create MCP Administrator Role** (done automatically during installation):
   - Role Name: MCP Administrator
   - Permissions: Full access to Claude API Settings

2. **Assign Role to Users:**
   - Go to User list
   - Edit user who needs Claude access
   - Add "MCP Administrator" role

### 5. Test ERPNext Integration

Try these example commands in the chat:

```
1. "Create a customer named Test Corp"
2. "List all users in the system"
3. "Show me open sales orders"
4. "Create a todo task: Follow up with customer"
```

## Features

### Chat Capabilities
- **Natural Language Processing**: Claude understands ERPNext context
- **Tool Integration**: Automatically executes ERPNext operations
- **Conversation Memory**: Maintains context across conversation
- **Error Handling**: Graceful fallbacks and error messages

### Supported ERPNext Operations
- **Create**: Customers, Items, Sales Orders, Invoices, Todos, etc.
- **Read**: Get document details and information
- **Update**: Modify existing documents
- **List**: Search and filter documents
- **Delete**: Remove documents (with safety checks)

### Security Features
- **Encrypted API Keys**: Stored securely using Frappe's password encryption
- **Role-Based Access**: Permission system integration
- **Rate Limiting**: Prevents API abuse
- **Audit Logging**: All tool executions are logged

## Troubleshooting

### Common Issues

1. **"No active Claude API settings found"**
   - Ensure Claude API Settings record exists and is enabled
   - Check that API key is properly set

2. **"Claude API request failed: 401"**
   - Verify API key is correct and active
   - Check Anthropic console for key status

3. **"Rate limit exceeded"**
   - Wait for rate limit reset (1 minute)
   - Adjust rate_limit_per_minute in settings

4. **"Connection timeout"**
   - Check internet connection
   - Increase timeout value in settings

### Debug Information

Check these logs for errors:
- **Error Log**: ERPNext > Setup > Error Log
- **Console**: Browser developer tools
- **Server Logs**: Frappe bench logs

### API Status Check
```python
# Check configuration status
import frappe
status = frappe.call("mcp_task.api.get_claude_settings_status")
print(status)
```

## Cost Management

### Token Usage
- Input tokens: User messages + conversation history
- Output tokens: Claude's responses
- Tool calls: Additional tokens for tool descriptions and results

### Cost Optimization Tips
1. Use appropriate max_tokens setting
2. Limit conversation history (automatically limited to last 10 messages)
3. Use less expensive models for simple tasks
4. Set reasonable rate limits

## API Models Available

| Model | Use Case | Cost | Performance |
|-------|----------|------|-------------|
| claude-3-5-sonnet-20241022 | General purpose (recommended) | Medium | Excellent |
| claude-3-5-haiku-20241022 | Fast responses | Low | Good |
| claude-3-opus-20240229 | Complex reasoning | High | Excellent |
| claude-3-sonnet-20240229 | Balanced | Medium | Very Good |
| claude-3-haiku-20240307 | Speed optimized | Low | Good |

## Support

For issues or questions:
1. Check ERPNext Error Logs
2. Review this setup guide
3. Check Anthropic API status
4. Contact system administrator

## Security Notes

- API keys are encrypted in database
- All API calls go through secure HTTPS
- User permissions are respected for all operations
- Tool executions are logged for audit trail