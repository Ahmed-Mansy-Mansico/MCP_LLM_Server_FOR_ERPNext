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

	def validate_permissions(
		self,
		user: str | None = None,
		doctype: str | None = None,
		operation: str | None = None,
		doc_data: dict | None = None,
	) -> dict[str, Any]:
		"""
		Validate if the current user has permission to use this tool.

		Args:
		    user: Username to check permissions for (defaults to current user)
		    doctype: DocType being accessed (if applicable)
		    operation: Operation being performed (read/create/update/delete)
		    doc_data: Document data for advanced permission checks

		Returns:
		    Dictionary with success status and error message if applicable
		"""
		if not user:
			user = frappe.session.user

		if user == "Guest":
			return {"success": False, "error": "Authentication required. Please log in to use this tool."}

		# Basic Frappe permission check
		if self.requires_permission:
			if not frappe.has_permission(self.requires_permission):
				return {
					"success": False,
					"error": f"Insufficient permissions. Required permission: {self.requires_permission}",
				}

		# Advanced MCP permission check
		try:
			from mcp_task.mcp_task.doctype.mcp_permission_configuration.mcp_permission_configuration import (
				check_mcp_permissions,
			)

			mcp_result = check_mcp_permissions(
				user=user, tool_name=self.name, doctype_name=doctype, operation=operation, doc_data=doc_data
			)

			if not mcp_result.get("allowed", True):
				return {
					"success": False,
					"error": mcp_result.get("message", "Access denied by MCP permission configuration"),
					"mcp_restrictions": True,
				}

			# Store any field restrictions for later use
			if mcp_result.get("filtered_data"):
				return {
					"success": True,
					"filtered_data": mcp_result["filtered_data"],
					"field_restrictions_applied": True,
				}

		except ImportError:
			# MCP Permission Configuration not available, skip advanced checks
			pass
		except Exception as e:
			frappe.log_error(f"Error checking MCP permissions: {e}", "MCP Permission Check")
			# Continue with basic permissions if MCP check fails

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
