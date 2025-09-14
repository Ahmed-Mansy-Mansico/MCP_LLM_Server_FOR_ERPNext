"""
API endpoints for MCP Task.
Handles MCP protocol requests and chat functionality.
"""

import json
from typing import Any

import frappe
from frappe.utils import now


@frappe.whitelist(allow_guest=False)
def handle_mcp_request(request_data: str) -> str:
	"""
	Handle MCP protocol requests.

	Args:
	    request_data: JSON-RPC 2.0 request string

	Returns:
	    JSON-RPC 2.0 response string
	"""
	try:
		# Parse JSON request
		try:
			request = json.loads(request_data)
		except json.JSONDecodeError as e:
			return _create_error_response(None, -32700, "Parse error", f"Invalid JSON: {e!s}")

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
			return _create_error_response(request_id, -32601, "Method not found", f"Unknown method: {method}")

		return _create_success_response(request_id, result)

	except Exception as e:
		frappe.log_error(title="MCP Request Error", message=f"Error processing MCP request: {e!s}")
		return _create_error_response(
			request.get("id") if "request" in locals() else None,
			-32603,
			"Internal error",
			"An internal error occurred",
		)


@frappe.whitelist(allow_guest=False)
def send_chat_message(message: str, conversation_id: str | None = None) -> dict[str, Any]:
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
				return {"success": False, "error": "Invalid conversation or access denied"}

		# Save user message
		_save_chat_message(conversation_id, "user", message)

		# Process message with LLM (simplified for now)
		llm_response = _process_with_llm(message, conversation_id)

		# Save LLM response
		_save_chat_message(conversation_id, "assistant", llm_response)

		return {
			"success": True,
			"conversation_id": conversation_id,
			"response": llm_response,
			"timestamp": now(),
		}

	except Exception as e:
		frappe.log_error(title="Chat Message Error", message=f"Error processing chat message: {e!s}")
		return {"success": False, "error": "Failed to process chat message"}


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
			title="Get Conversation History Error", message=f"Error getting conversation history: {e!s}"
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
	# Simplified tools list for now
	tools = [
		{
			"name": "create_document",
			"description": "Create ERPNext documents",
			"inputSchema": {
				"type": "object",
				"properties": {"doctype": {"type": "string"}, "data": {"type": "object"}},
				"required": ["doctype", "data"],
			},
		},
		{
			"name": "get_document",
			"description": "Get ERPNext document",
			"inputSchema": {
				"type": "object",
				"properties": {"doctype": {"type": "string"}, "name": {"type": "string"}},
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
		return {"content": [{"type": "text", "text": "Error: Tool name is required"}], "isError": True}

	# Simple tool execution for now
	result = _execute_simple_tool(tool_name, arguments)

	if result.get("success", False):
		return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
	else:
		return {
			"content": [{"type": "text", "text": f"Error: {result.get('error', 'Unknown error')}"}],
			"isError": True,
		}


def _handle_ping(params: dict[str, Any]) -> dict[str, Any]:
	"""Handle ping request."""
	return {"status": "ok"}


def _create_success_response(request_id: Any, result: dict[str, Any]) -> str:
	"""Create JSON-RPC 2.0 success response."""
	response = {"jsonrpc": "2.0", "id": request_id, "result": result}
	return json.dumps(response)


def _create_error_response(request_id: Any, code: int, message: str, data: Any = None) -> str:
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

			if not frappe.has_permission(doctype, "create"):
				return {"success": False, "error": f"No permission to create {doctype}"}

			doc = frappe.new_doc(doctype)
			for field, value in data.items():
				setattr(doc, field, value)
			doc.insert()

			return {"success": True, "name": doc.name, "message": f"{doctype} created successfully"}

		elif tool_name == "get_document":
			doctype = arguments.get("doctype")
			name = arguments.get("name")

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
		{"doctype": "MCP Chat Conversation", "user": frappe.session.user, "title": "New Conversation"}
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
		{"doctype": "MCP Chat Message", "conversation_id": conversation_id, "role": role, "content": content}
	).insert()


def _process_with_llm(message: str, conversation_id: str) -> str:
	"""
	Process message with LLM (simplified implementation).

	In a full implementation, this would:
	1. Get conversation context
	2. Call an LLM API (OpenAI, Claude, etc.)
	3. Handle tool calls if needed
	4. Return the response
	"""
	# For now, return a simple response
	return f"I received your message: '{message}'. This is a placeholder response. In a full implementation, this would be processed by an LLM and could trigger tool executions for ERPNext operations."
