## MCP Task - LLM MCP Chat Integration for ERPNext

A comprehensive LLM (Large Language Model) MCP (Model Context Protocol) Chat integration for ERPNext/Frappe Framework, enabling AI-powered assistance for standard ERPNext operations.

## 🌟 Features

- **🤖 AI Chat Interface**: Web-based chat widget with intuitive UI
- **🔧 ERPNext Tools**: Essential document operations (create, read, update, search, list)
- **💬 Conversation Management**: Persistent chat history and context
- **🔒 Security & Permissions**: Role-based access control and audit logging
- **📱 Responsive Design**: Works on desktop and mobile devices
- **🚀 Real-time Chat**: Instant responses with loading indicators

## 🏗️ Architecture

### Core Components

1. **Chat Interface** (`public/js/mcp_task.js`)
   - Floating chat widget
   - Message management
   - Real-time communication

2. **API Layer** (`api/__init__.py`)
   - MCP protocol handler
   - Chat message processing
   - Tool execution

3. **Tools System** (`tools/`)
   - Document operations
   - Search functionality
   - Permission validation

4. **DocTypes**
   - `MCP Chat Conversation`: Chat sessions
   - `MCP Chat Message`: Individual messages
   - `MCP Chat Log`: Audit trail

## 🚀 Installation

1. **Install the app:**
   ```bash
   bench get-app https://github.com/yourusername/mcp_task
   bench --site yoursite install-app mcp_task
   ```

2. **Migrate the database:**
   ```bash
   bench --site yoursite migrate
   ```

3. **Build assets:**
   ```bash
   bench build
   ```

## 🎯 Usage

### Basic Chat

1. **Open Chat**: Click the chat icon in the navbar
2. **Start Conversation**: Type your message and press Enter
3. **AI Assistance**: Get help with ERPNext operations

### Example Conversations

**Create a Customer:**
```
User: Create a new customer called "ABC Corporation"
AI: I'll help you create a customer. Let me create a Customer document with the name "ABC Corporation".
```

**Search Documents:**
```
User: Show me all sales invoices for this month
AI: I'll search for sales invoices from this month and display the results.
```

**Get Document Info:**
```
User: Show me details of customer CUST-001
AI: Here are the details for customer CUST-001: [document details]
```

## 🛠️ Development

### Adding New Tools

1. Create a new tool class in `tools/`:
   ```python
   from mcp_task.core.base_tool import BaseTool
   
   class MyCustomTool(BaseTool):
       def __init__(self):
           super().__init__()
           self.name = "my_tool"
           self.description = "Description of what the tool does"
           # ... configure inputSchema
       
       def execute(self, arguments):
           # Tool implementation
           return {"success": True, "result": "..."}
   ```

2. Register the tool in `core/tool_registry.py`

### Customizing Chat Interface

The chat interface can be customized by modifying:
- CSS styles in `public/js/mcp_task.js`
- Message templates and formatting
- Widget positioning and behavior

## 📋 API Reference

### Chat Endpoints

- `mcp_task.api.send_chat_message`: Send a chat message
- `mcp_task.api.get_conversation_history`: Get conversation history
- `mcp_task.api.handle_mcp_request`: Handle MCP protocol requests

### Available Tools

- `create_document`: Create ERPNext documents
- `get_document`: Retrieve document details
- `list_documents`: List documents with filters
- `search_documents`: Search documents by text
- `update_document`: Update document fields

## 🔒 Security

### Permissions

- Users must be logged in to access chat
- Document operations respect ERPNext permissions
- Tool execution is logged for audit

### Data Privacy

- Conversations are stored per user
- Sensitive fields are filtered
- Audit logs track all interactions

## 🎨 UI Components

### Chat Widget Features

- **Floating Interface**: Non-intrusive chat overlay
- **Message Bubbles**: User and assistant message styling
- **Typing Indicators**: Shows when AI is processing
- **Responsive Design**: Adapts to mobile screens
- **Conversation History**: Persistent chat sessions

### Integration Points

- **Navbar Icon**: Easy access from any page
- **Auto-loading**: Initializes on page load
- **Event Handling**: Keyboard shortcuts and click handlers

## 🔧 Configuration

### Enable Chat for Users

The chat is available to all logged-in users by default. You can customize access by modifying permissions in the DocType settings.

### Customize AI Responses

In `api/__init__.py`, modify the `_process_with_llm` function to integrate with your preferred LLM provider (OpenAI, Claude, etc.).

## 📊 Monitoring

### Chat Logs

All tool executions are logged in the `MCP Chat Log` DocType for:
- Audit compliance
- Performance monitoring
- Error tracking
- Usage analytics

### Conversation Analytics

Monitor chat usage through:
- Conversation counts per user
- Popular tool usage
- Error rates
- Response times

## 🚀 Roadmap

- [ ] Integration with external LLM APIs (OpenAI, Claude)
- [ ] Advanced tool chaining and workflows
- [ ] Voice chat capabilities
- [ ] Multi-language support
- [ ] Plugin architecture for custom tools
- [ ] Advanced analytics dashboard

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

For issues and questions:
- Create an issue on GitHub
- Check the documentation
- Contact: ahmedmansy265@gmail.com

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch develop
bench install-app mcp_task
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/mcp_task
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### License

mit
