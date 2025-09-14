"""
Base Tool class for MCP Task tools.
Provides the foundation for creating MCP-compatible tools for ERPNext operations.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional

import frappe


class BaseTool(ABC):
	"""
	Abstract base class for all MCP tools.

	Provides the basic structure and interface that all tools must implement.
	"""

	def __init__(self):
		self.name = ""
		self.description = ""
		self.requires_permission = None
		self.inputSchema = {}

	@abstractmethod
	def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
		"""
		Execute the tool with given arguments.

		Args:
		    arguments: Dictionary containing tool arguments

		Returns:
		    Dictionary containing the tool result
		"""
		pass

	def get_info(self) -> dict[str, Any]:
		"""
		Get tool information for MCP protocol.

		Returns:
		    Dictionary containing tool information
		"""
		return {"name": self.name, "description": self.description, "inputSchema": self.inputSchema}

	def validate_permissions(self, user: str | None = None) -> dict[str, Any]:
		"""
		Validate if the current user has permission to use this tool.

		Args:
		    user: Username to check permissions for (defaults to current user)

		Returns:
		    Dictionary with success status and error message if applicable
		"""
		if not user:
			user = frappe.session.user

		if user == "Guest":
			return {"success": False, "error": "Authentication required. Please log in to use this tool."}

		if self.requires_permission:
			if not frappe.has_permission(self.requires_permission):
				return {
					"success": False,
					"error": f"Insufficient permissions. Required permission: {self.requires_permission}",
				}

		return {"success": True}

	def log_execution(self, arguments: dict[str, Any], result: dict[str, Any], user: str | None = None):
		"""
		Log tool execution for audit purposes.

		Args:
		    arguments: Tool arguments used
		    result: Tool execution result
		    user: Username (defaults to current user)
		"""
		if not user:
			user = frappe.session.user

		try:
			frappe.get_doc(
				{
					"doctype": "MCP Chat Log",
					"user": user,
					"tool_name": self.name,
					"arguments": frappe.as_json(arguments),
					"result": frappe.as_json(result),
					"success": result.get("success", False),
				}
			).insert(ignore_permissions=True)
		except Exception:
			# Don't fail tool execution if logging fails
			pass
