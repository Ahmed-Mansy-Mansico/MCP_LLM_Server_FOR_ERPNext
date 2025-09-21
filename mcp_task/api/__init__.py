"""
API endpoints for MCP Task.
Handles MCP protocol requests and chat functionality.
"""

import json
from typing import Any

import frappe
from frappe.utils import now


@frappe.whitelist(allow_guest=True)
def handle_mcp_request() -> str:
    """
    Handle MCP protocol requests.

    Returns:
        JSON-RPC 2.0 response string
    """
    try:
        # Get request data from frappe.form_dict or request body
        request_data = None

        # Try to get from request body first
        if hasattr(frappe, "request") and frappe.request.data:
            try:
                request_data = frappe.request.data.decode("utf-8")
            except (AttributeError, UnicodeDecodeError):
                request_data = str(frappe.request.data)

        # Fallback to form_dict for JSON data
        if not request_data and hasattr(frappe, "form_dict"):
            # Check if the entire request is in form_dict as a single JSON string
            for key, _value in frappe.form_dict.items():
                if key.startswith('{"jsonrpc"'):
                    request_data = key
                    break

            # If not found, try to construct from form_dict
            if not request_data and frappe.form_dict:
                request_data = json.dumps(frappe.form_dict)

        if not request_data:
            return _create_error_response(
                None, -32700, "Parse error", "No request data provided"
            )

        # Parse JSON request
        try:
            request = json.loads(request_data)
        except json.JSONDecodeError as e:
            return _create_error_response(
                None, -32700, "Parse error", f"Invalid JSON: {e!s}"
            )

        # Get request details
        method = request.get("method")
        params = request.get("params", {})
        request_id = request.get("id")

        # Route to appropriate handler
        if method == "initialize":
            result = _handle_initialize(params)
        elif method == "tools/list":
            result = _handle_tools_list(params)
        elif method == "tools/call":
            result = _handle_tools_call(params)
        elif method == "ping":
            result = _handle_ping(params)
        else:
            return _create_error_response(
                request_id, -32601, "Method not found", f"Unknown method: {method}"
            )

        return _create_success_response(request_id, result)

    except Exception as e:
        frappe.log_error(
            title="MCP Request Error", message=f"Error processing MCP request: {e!s}"
        )
        return _create_error_response(
            request.get("id") if "request" in locals() else None,
            -32603,
            "Internal error",
            "An internal error occurred",
        )


@frappe.whitelist(allow_guest=False)
def send_chat_message(
    message: str, conversation_id: str | None = None
) -> dict[str, Any]:
    """
    Send a chat message and get LLM response.

    Args:
        message: User message
        conversation_id: Optional conversation ID for context

    Returns:
        Chat response with LLM reply
    """
    try:
        # Create or get conversation
        if not conversation_id:
            conversation_id = _create_conversation()
        else:
            # Validate conversation exists and user has access
            if not _validate_conversation_access(conversation_id):
                return {
                    "success": False,
                    "error": "Invalid conversation or access denied",
                }

        # Save user message
        _save_chat_message(conversation_id, "user", message)

        # Process message with AI API (supports Groq, Claude, etc.)
        llm_result = _process_with_llm_detailed(message, conversation_id)

        # Save LLM response
        _save_chat_message(conversation_id, "assistant", llm_result["response"])

        return {
            "success": True,
            "conversation_id": conversation_id,
            "response": llm_result["response"],
            "tools_used": llm_result.get("tools_used"),
            "timestamp": now(),
        }

    except Exception as e:
        frappe.log_error(
            title="Chat Message Error", message=f"Error processing chat message: {e!s}"
        )
        return {"success": False, "error": "Failed to process chat message"}


@frappe.whitelist(allow_guest=False)
def test_claude_connection() -> dict[str, Any]:
    """
    Test Claude API connection and configuration.

    Returns:
            Dict with connection status and details
    """
    try:
        from mcp_task.services.claude_client import get_claude_client

        # Get Claude client
        client = get_claude_client()

        # Test with a simple message
        test_messages = [
            {
                "role": "user",
                "content": "Hello! Please respond with just 'Hello, ERPNext!' to confirm the connection.",
            }
        ]

        result = client.send_message(
            test_messages,
            "You are a test assistant. Respond briefly and exactly as requested.",
        )

        if result["success"]:
            return {
                "success": True,
                "message": "Claude API connection successful!",
                "model": client.settings.model,
                "response": result["response"],
                "usage": result.get("usage", {}),
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "Unknown error"),
                "message": "Failed to connect to Claude API",
            }

    except Exception as e:
        frappe.log_error(
            f"Claude connection test error: {str(e)}", "Claude Connection Test"
        )
        return {
            "success": False,
            "error": str(e),
            "message": "Error testing Claude API connection",
        }


@frappe.whitelist(allow_guest=False)
def debug_groq_request() -> dict[str, Any]:
    """
    Debug Groq API request to identify 400 error.

    Returns:
        Dict with detailed debugging information
    """
    try:
        from mcp_task.mcp_task.doctype.ai_api_settings.ai_api_settings import (
            AIAPISettings,
        )
        import requests

        # Get Groq settings
        settings = AIAPISettings.get_active_settings()
        if not settings or settings.provider != "Groq (Free)":
            return {"success": False, "error": "No active Groq settings found"}

        api_key = settings.get_decrypted_api_key()
        if not api_key:
            return {"success": False, "error": "No API key found"}

        # Build minimal test payload
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }

        payload = {
            "model": settings.model,
            "messages": [{"role": "user", "content": "Hello"}],
            "max_tokens": 100,
            "temperature": 0.7,
        }

        # Make request and capture full response
        response = requests.post(url, headers=headers, json=payload, timeout=30)

        return {
            "success": response.status_code == 200,
            "status_code": response.status_code,
            "response_text": response.text,
            "request_payload": payload,
            "api_key_prefix": api_key[:10] + "..." if api_key else "None",
            "model": settings.model,
            "provider": settings.provider,
        }

    except Exception as e:
        frappe.log_error(f"Debug Groq error: {str(e)}", "Debug Groq Request")
        return {"success": False, "error": str(e)}


@frappe.whitelist(allow_guest=False)
def test_ai_connection(settings_name: str = None) -> dict[str, Any]:
    """
    Test AI API connection for any configured provider.

    Args:
            settings_name: Name of settings to test (optional, uses active if not provided)

    Returns:
            Dict with connection status and details
    """
    try:
        from mcp_task.mcp_task.doctype.ai_api_settings.ai_api_settings import (
            AIAPISettings,
        )

        # Get settings
        if settings_name:
            settings = frappe.get_doc("AI API Settings", settings_name)
        else:
            settings = AIAPISettings.get_active_settings()

        if not settings:
            return {
                "success": False,
                "error": "No AI API settings found",
                "message": "Please configure AI API settings first",
            }

        if not settings.enabled:
            return {
                "success": False,
                "error": "Settings not enabled",
                "message": "Please enable the AI API settings",
            }

        # Get appropriate client
        client = settings.get_client()

        # Test with a simple message
        test_messages = [
            {
                "role": "user",
                "content": "Hello! Please respond with just 'Hello, ERPNext!' to confirm the connection.",
            }
        ]

        result = client.send_message(
            test_messages,
            "You are a test assistant. Respond briefly and exactly as requested.",
        )

        if result["success"]:
            return {
                "success": True,
                "message": f"{settings.provider} API connection successful!",
                "model": settings.model,
                "provider": settings.provider,
                "response": result["response"],
                "usage": result.get("usage", {}),
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "Unknown error"),
                "message": f"Failed to connect to {settings.provider} API",
            }

    except Exception as e:
        frappe.log_error(f"AI connection test error: {str(e)}", "AI Connection Test")
        return {
            "success": False,
            "error": str(e),
            "message": "Error testing AI API connection",
        }


@frappe.whitelist(allow_guest=False)
def get_claude_settings_status() -> dict[str, Any]:
    """
    Get status of Claude API settings configuration.

    Returns:
            Dict with configuration status
    """
    try:
        from mcp_task.mcp_task.doctype.claude_api_settings.claude_api_settings import (
            ClaudeAPISettings,
        )

        settings = ClaudeAPISettings.get_active_settings()

        if not settings:
            return {
                "configured": False,
                "message": "No Claude API settings found. Please create settings first.",
                "needs_setup": True,
            }

        # Check if API key is set
        api_key = settings.get_decrypted_api_key()

        if not api_key:
            return {
                "configured": False,
                "message": "Claude API key not set. Please configure your API key.",
                "settings_exist": True,
                "needs_api_key": True,
            }

        return {
            "configured": True,
            "message": "Claude API settings configured successfully",
            "model": settings.model,
            "enabled": settings.enabled,
            "settings_name": settings.name,
        }

    except Exception as e:
        frappe.log_error(
            f"Claude settings status error: {str(e)}", "Claude Settings Status"
        )
        return {
            "configured": False,
            "error": str(e),
            "message": "Error checking Claude API settings",
        }


@frappe.whitelist(allow_guest=False)
def get_ai_settings_status() -> dict[str, Any]:
    """
    Get status of AI API settings configuration (supports all providers).

    Returns:
            Dict with configuration status
    """
    try:
        from mcp_task.mcp_task.doctype.ai_api_settings.ai_api_settings import (
            AIAPISettings,
        )

        settings = AIAPISettings.get_active_settings()

        if not settings:
            return {
                "configured": False,
                "message": "No AI API settings found. Please create settings first.",
                "needs_setup": True,
            }

        # Check if API key is set
        api_key = settings.get_decrypted_api_key()

        if not api_key:
            return {
                "configured": False,
                "message": "AI API key not set. Please configure your API key.",
                "settings_exist": True,
                "needs_api_key": True,
                "provider": settings.provider,
            }

        return {
            "configured": True,
            "message": f"{settings.provider} API settings configured successfully",
            "provider": settings.provider,
            "model": settings.model,
            "enabled": settings.enabled,
            "settings_name": settings.name,
        }

    except Exception as e:
        frappe.log_error(f"AI settings status error: {str(e)}", "AI Settings Status")
        return {
            "configured": False,
            "error": str(e),
            "message": "Error checking AI API settings",
        }


@frappe.whitelist(allow_guest=False)
def get_conversation_history(conversation_id: str) -> dict[str, Any]:
    """
    Get conversation history.

    Args:
        conversation_id: Conversation ID

    Returns:
        Conversation history
    """
    try:
        if not _validate_conversation_access(conversation_id):
            return {"success": False, "error": "Invalid conversation or access denied"}

        messages = frappe.get_all(
            "MCP Chat Message",
            filters={"conversation_id": conversation_id},
            fields=["role", "content", "creation"],
            order_by="creation asc",
        )

        return {"success": True, "messages": messages}

    except Exception as e:
        frappe.log_error(
            title="Get Conversation History Error",
            message=f"Error getting conversation history: {e!s}",
        )
        return {"success": False, "error": "Failed to get conversation history"}


def _handle_initialize(params: dict[str, Any]) -> dict[str, Any]:
    """Handle MCP initialize request."""
    return {
        "protocolVersion": "2024-11-05",
        "capabilities": {"tools": {}},
        "serverInfo": {"name": "mcp-task", "version": "1.0.0"},
    }


def _handle_tools_list(params: dict[str, Any]) -> dict[str, Any]:
    """Handle MCP tools/list request."""
    try:
        from mcp_task.core.tool_registry import get_tool_registry

        registry = get_tool_registry()
        tools = registry.list_tools()
        return {"tools": tools}
    except ImportError:
        # Fallback to basic tools if registry not available
        tools = [
            {
                "name": "create_document",
                "description": "Create ERPNext documents",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doctype": {"type": "string"},
                        "data": {"type": "object"},
                    },
                    "required": ["doctype", "data"],
                },
            },
            {
                "name": "get_document",
                "description": "Get ERPNext document",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doctype": {"type": "string"},
                        "name": {"type": "string"},
                    },
                    "required": ["doctype", "name"],
                },
            },
        ]
        return {"tools": tools}


def _handle_tools_call(params: dict[str, Any]) -> dict[str, Any]:
    """Handle MCP tools/call request."""
    tool_name = params.get("name")
    arguments = params.get("arguments", {})

    if not tool_name:
        return {
            "content": [{"type": "text", "text": "Error: Tool name is required"}],
            "isError": True,
        }

    try:
        from mcp_task.core.tool_registry import get_tool_registry

        registry = get_tool_registry()
        result = registry.execute_tool(tool_name, arguments)

        if result.get("success", False):
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        else:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"Error: {result.get('error', 'Unknown error')}",
                    }
                ],
                "isError": True,
            }
    except ImportError:
        # Fallback to simple tool execution
        result = _execute_simple_tool(tool_name, arguments)

        if result.get("success", False):
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        else:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"Error: {result.get('error', 'Unknown error')}",
                    }
                ],
                "isError": True,
            }


def _handle_ping(params: dict[str, Any]) -> dict[str, Any]:
    """Handle ping request."""
    return {"status": "ok"}


def _create_success_response(request_id: Any, result: dict[str, Any]) -> str:
    """Create JSON-RPC 2.0 success response."""
    response = {"jsonrpc": "2.0", "id": request_id, "result": result}
    return json.dumps(response)


def _create_error_response(
    request_id: Any, code: int, message: str, data: Any = None
) -> str:
    """Create JSON-RPC 2.0 error response."""
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data

    response = {"jsonrpc": "2.0", "id": request_id, "error": error}
    return json.dumps(response)


def _execute_simple_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Simple tool execution placeholder."""
    try:
        if tool_name == "create_document":
            doctype = arguments.get("doctype")
            data = arguments.get("data", {})

            if not doctype:
                return {"success": False, "error": "DocType is required"}

            if not frappe.has_permission(doctype, "create"):
                return {"success": False, "error": f"No permission to create {doctype}"}

            doc = frappe.new_doc(doctype)
            for field, value in data.items():
                setattr(doc, field, value)
            doc.insert()

            return {
                "success": True,
                "name": doc.name,
                "message": f"{doctype} created successfully",
            }

        elif tool_name == "get_document":
            doctype = arguments.get("doctype")
            name = arguments.get("name")

            if not doctype or not name:
                return {"success": False, "error": "DocType and name are required"}

            if not frappe.has_permission(doctype, "read"):
                return {"success": False, "error": f"No permission to read {doctype}"}

            doc = frappe.get_doc(doctype, name)
            return {"success": True, "document": doc.as_dict()}

        else:
            return {"success": False, "error": f"Unknown tool: {tool_name}"}

    except Exception as e:
        return {"success": False, "error": f"Tool execution failed: {e!s}"}


def _create_conversation() -> str:
    """Create a new conversation."""
    doc = frappe.get_doc(
        {
            "doctype": "MCP Chat Conversation",
            "user": frappe.session.user,
            "title": "New Conversation",
        }
    )
    doc.insert()
    return str(doc.name or "")


def _validate_conversation_access(conversation_id: str) -> bool:
    """Validate user has access to conversation."""
    try:
        conversation = frappe.get_doc("MCP Chat Conversation", conversation_id)
        return conversation.get("user") == frappe.session.user
    except frappe.DoesNotExistError:
        return False


def _save_chat_message(conversation_id: str, role: str, content: str):
    """Save a chat message."""
    frappe.get_doc(
        {
            "doctype": "MCP Chat Message",
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
        }
    ).insert()


def _process_with_llm_detailed(message: str, conversation_id: str) -> dict[str, Any]:
    """
    Process message with AI API (supports multiple providers including Groq) and return detailed results.

    Returns:
            Dict with response, tools_used, and other metadata
    """
    try:
        # Get AI API settings
        from mcp_task.mcp_task.doctype.ai_api_settings.ai_api_settings import (
            AIAPISettings,
        )

        settings = AIAPISettings.get_active_settings()
        if not settings:
            frappe.log_error("No active AI API settings found", "AI API Error")
            return {
                "response": _generate_simple_response(message),
                "tools_used": [],
                "fallback": True,
            }

        # Get conversation history for context
        history = _get_conversation_context(conversation_id)

        # Convert history to message format
        ai_messages = []
        for msg in history[:-10]:  # Limit to last 10 messages for context
            if msg.get("role") in ["user", "assistant"]:
                ai_messages.append({"role": msg["role"], "content": msg["content"]})

        # Get AI client and process conversation
        client = settings.get_client()
        result = client.process_conversation_turn(message, ai_messages)

        if result["success"]:
            return {
                "response": result["response"],
                "tools_used": result.get("tool_calls_made", []),
                "usage": result.get("usage", {}),
            }
        else:
            frappe.log_error(
                f"AI API error ({settings.ai_provider}): {result.get('error', 'Unknown error')}",
                "AI API Error",
            )
            # Fallback to simple response
            return {
                "response": _generate_simple_response(message),
                "tools_used": [],
                "fallback": True,
            }

    except ImportError as e:
        frappe.log_error(f"AI client import error: {e!s}", "AI Import Error")
        # Fallback when AI client is not available
        return {
            "response": _analyze_and_respond(
                message, _get_conversation_context(conversation_id)
            ),
            "tools_used": [],
            "fallback": True,
        }
    except Exception as e:
        frappe.log_error(f"AI processing error: {e!s}", "MCP AI Processing")
        # Try fallback processing
        try:
            return {
                "response": _analyze_and_respond(
                    message, _get_conversation_context(conversation_id)
                ),
                "tools_used": [],
                "fallback": True,
            }
        except Exception:
            return {
                "response": "I encountered an error processing your request. Please try again.",
                "tools_used": [],
                "error": True,
            }


def _process_with_llm(message: str, conversation_id: str) -> str:
    """
    Process message with LLM and return just the response text.
    Simplified version of _process_with_llm_detailed for backwards compatibility.
    """
    result = _process_with_llm_detailed(message, conversation_id)
    return result["response"]


def _get_conversation_context(conversation_id: str) -> list[dict[str, Any]]:
    """Get recent conversation messages for context."""
    try:
        messages = frappe.get_all(
            "MCP Chat Message",
            filters={"conversation_id": conversation_id},
            fields=["role", "content", "creation"],
            order_by="creation desc",
            limit=10,
        )
        return list(reversed(messages))  # Return in chronological order
    except Exception:
        return []


def _analyze_and_respond(message: str, history: list[dict[str, Any]]) -> str:
    """Analyze message and generate appropriate response with tool usage."""
    message_lower = message.lower()

    # Check for document creation requests
    if any(word in message_lower for word in ["create", "new", "add", "make"]):
        return _handle_creation_request(message)

    # Check for document retrieval requests
    elif any(
        word in message_lower for word in ["get", "show", "find", "search", "retrieve"]
    ):
        return _handle_retrieval_request(message)

    # Check for listing requests
    elif any(word in message_lower for word in ["list", "show all", "display"]):
        return _handle_listing_request(message)

    # Check for update requests
    elif any(word in message_lower for word in ["update", "modify", "change", "edit"]):
        return _handle_update_request(message)

    # Check for deletion requests
    elif any(word in message_lower for word in ["delete", "remove", "cancel"]):
        return _handle_deletion_request(message)

    # General help or conversation
    else:
        return _generate_help_response(message)


def _handle_creation_request(message: str) -> str:
    """Handle document creation requests."""
    message_lower = message.lower()

    # Try to identify document type
    common_doctypes = [
        "customer",
        "item",
        "sales order",
        "invoice",
        "todo",
        "task",
        "lead",
        "contact",
    ]
    detected_doctype = None

    for doctype in common_doctypes:
        if doctype in message_lower:
            detected_doctype = doctype.title().replace(" ", " ")
            break

    if detected_doctype:
        return f"""I can help you create a {detected_doctype}. To create a document, I'll need specific information.

For example, to create a Customer, I would need:
- Customer Name
- Customer Type (Individual/Company)
- Customer Group
- Territory

Could you provide the specific details you'd like to include in the {detected_doctype}?

You can also use direct commands like:
"Create a Customer named ABC Corp in Mumbai territory"
"""
    else:
        return """I can help you create various ERPNext documents like:

• **Customers** - "Create a customer named ABC Corp"
• **Items** - "Create an item called Product X"  
• **Sales Orders** - "Create a sales order for customer ABC"
• **ToDos** - "Create a todo task for follow up"
• **Leads** - "Create a lead for potential customer"

What type of document would you like to create? Please provide the specific details."""


def _handle_retrieval_request(message: str) -> str:
    """Handle document retrieval requests."""
    return """I can help you retrieve and display ERPNext documents. 

Examples of what I can do:
• "Get customer ABC Corp details"
• "Show me sales order SO-2024-001"
• "Find item details for Product X"
• "Get user information for john@company.com"

To retrieve a specific document, please tell me:
1. **Document Type** (Customer, Item, Sales Order, etc.)
2. **Document Name/ID** (the specific identifier)

What document would you like me to retrieve?"""


def _handle_listing_request(message: str) -> str:
    """Handle document listing requests."""
    return """I can list various ERPNext documents with filters:

Examples:
• "List all customers in Mumbai"
• "Show open sales orders"
• "List items with low stock"
• "Show pending todos"
• "List users by role"

For better results, specify:
1. **Document Type** (what to list)
2. **Filters** (optional - status, territory, etc.)
3. **Limit** (optional - how many to show)

What would you like me to list?"""


def _handle_update_request(message: str) -> str:
    """Handle document update requests."""
    return """I can help you update ERPNext documents.

Examples:
• "Update customer ABC Corp's territory to Delhi"
• "Change sales order SO-2024-001 status to Completed"
• "Modify item Product X price to 100"

To update a document, please specify:
1. **Document Type and Name** (what to update)
2. **Field(s) to change** (what to modify)
3. **New Value(s)** (what to change it to)

What document would you like to update?"""


def _handle_deletion_request(message: str) -> str:
    """Handle document deletion requests."""
    return """I can help you delete ERPNext documents, but this requires careful consideration.

⚠️ **Important Notes:**
• Only draft documents can be deleted
• Submitted documents must be cancelled first
• Some documents may have linked records

Examples:
• "Delete todo TODO-2024-001"
• "Remove draft sales order SO-2024-002"

For safety, please specify:
1. **Document Type and Name** (what to delete)
2. **Confirmation** (to ensure it's intentional)

What document would you like to delete? Please be specific and confirm this action."""


def _generate_help_response(message: str) -> str:
    """Generate a helpful response for general queries."""
    return f"""Hello! I'm your ERPNext AI assistant. I can help you with:

**📝 Document Operations:**
• Create new documents (Customers, Items, Sales Orders, etc.)
• Retrieve and display document details
• Update existing documents
• List documents with filters
• Delete documents (when appropriate)

**🔍 Search & Analysis:**
• Find specific records
• Generate reports
• Search across multiple document types

**💡 Available Commands:**
• "Create a customer named [Name]"
• "Show me sales order [SO-XXX]"
• "List all open todos"
• "Update customer [Name] territory to [Territory]"

You said: "{message}"

How can I help you with your ERPNext tasks today?"""


def _generate_simple_response(message: str) -> str:
    """Generate a simple response when advanced features are not available."""
    return f"""I received your message: "{message}"

I'm your ERPNext AI assistant and I can help you with various tasks. However, some advanced features may not be available in this environment.

You can try:
• Asking about ERPNext documents
• Requesting information about customers, items, sales orders
• General ERPNext questions

How else can I assist you?"""
