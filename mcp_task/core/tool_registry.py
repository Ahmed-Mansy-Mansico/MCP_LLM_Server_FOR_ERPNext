"""
Tool Registry for MCP Task.
Manages registration and discovery of available tools.
"""

from typing import Any

import frappe


class ToolRegistry:
	"""
	Registry for managing MCP tools.
	"""

	def __init__(self):
		self._tools = {}

	def register_tool(self, tool_instance):
		"""
		Register a tool instance.

		Args:
		    tool_instance: Instance of a tool class that inherits from BaseTool
		"""
		self._tools[tool_instance.name] = tool_instance

	def get_tool(self, tool_name: str):
		"""
		Get a tool by name.

		Args:
		    tool_name: Name of the tool to retrieve

		Returns:
		    Tool instance or None if not found
		"""
		return self._tools.get(tool_name)

	def list_tools(self) -> list[dict[str, Any]]:
		"""
		Get list of all available tools.

		Returns:
		    List of tool information dictionaries
		"""
		tools = []
		for tool in self._tools.values():
			# Check permissions for current user
			perm_result = tool.validate_permissions()
			if perm_result.get("success", False):
				tool_info = tool.get_info()
				# Add permission info if restrictions were applied
				if perm_result.get("field_restrictions_applied"):
					tool_info["field_restrictions_applied"] = True
				tools.append(tool_info)
		return tools

	def execute_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
		"""
		Execute a tool with given arguments.

		Args:
		    tool_name: Name of the tool to execute
		    arguments: Arguments to pass to the tool

		Returns:
		    Tool execution result
		"""
		tool = self.get_tool(tool_name)
		if not tool:
			return {"success": False, "error": f"Tool '{tool_name}' not found"}

		# Check permissions
		perm_result = tool.validate_permissions()
		if not perm_result.get("success", False):
			return perm_result

		try:
			result = tool.execute(arguments)
			tool.log_execution(arguments, result)
			return result
		except Exception as e:
			error_result = {"success": False, "error": str(e), "tool_name": tool_name}
			tool.log_execution(arguments, error_result)
			return error_result

	def load_tools(self):
		"""
		Load all available tools from the tools directory.
		"""
		try:
			# Import and register tools
			from mcp_task.tools.create_document import CreateDocumentTool
			from mcp_task.tools.delete_document import DeleteDocumentTool
			from mcp_task.tools.get_document import GetDocumentTool
			from mcp_task.tools.list_documents import ListDocumentsTool
			from mcp_task.tools.search_documents import SearchDocumentsTool
			from mcp_task.tools.update_document import UpdateDocumentTool

			# Register tools
			self.register_tool(CreateDocumentTool())
			self.register_tool(DeleteDocumentTool())
			self.register_tool(GetDocumentTool())
			self.register_tool(ListDocumentsTool())
			self.register_tool(SearchDocumentsTool())
			self.register_tool(UpdateDocumentTool())

		except ImportError as e:
			frappe.log_error(f"Failed to load tools: {e!s}", "MCP Tool Registry")


# Global registry instance
_registry = None


def get_tool_registry() -> ToolRegistry:
	"""
	Get the global tool registry instance.

	Returns:
	    ToolRegistry instance
	"""
	global _registry
	if _registry is None:
		_registry = ToolRegistry()
		_registry.load_tools()
	return _registry
