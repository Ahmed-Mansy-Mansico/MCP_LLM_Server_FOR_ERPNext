"""
List Documents Tool for MCP Task.
"""

from typing import Any

import frappe

from mcp_task.core.base_tool import BaseTool


class ListDocumentsTool(BaseTool):
	"""Tool for listing ERPNext documents."""

	def __init__(self):
		super().__init__()
		self.name = "list_documents"
		self.description = "List ERPNext documents with filters and pagination"
		self.inputSchema = {
			"type": "object",
			"properties": {
				"doctype": {"type": "string"},
				"filters": {"type": "object"},
				"limit": {"type": "integer", "default": 20},
			},
			"required": ["doctype"],
		}

	def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
		"""List documents."""
		try:
			doctype = arguments.get("doctype")
			filters = arguments.get("filters", {})
			limit = arguments.get("limit", 20)

			if not frappe.has_permission(doctype, "read"):
				return {"success": False, "error": "No read permission"}

			documents = frappe.get_all(doctype, filters=filters, limit=limit)
			return {"success": True, "documents": documents}
		except Exception as e:
			return {"success": False, "error": f"{e!s}"}
