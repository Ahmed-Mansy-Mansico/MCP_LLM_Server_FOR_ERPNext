"""
Get Document Tool for MCP Task.
"""

from typing import Any

import frappe

from mcp_task.core.base_tool import BaseTool


class GetDocumentTool(BaseTool):
	"""Tool for getting ERPNext documents."""

	def __init__(self):
		super().__init__()
		self.name = "get_document"
		self.description = "Get ERPNext document by doctype and name"
		self.inputSchema = {
			"type": "object",
			"properties": {"doctype": {"type": "string"}, "name": {"type": "string"}},
			"required": ["doctype", "name"],
		}

	def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
		"""Get a document."""
		try:
			doctype = arguments.get("doctype")
			name = arguments.get("name")

			if not frappe.has_permission(doctype, "read"):
				return {"success": False, "error": "No read permission"}

			doc = frappe.get_doc(doctype, name)
			return {"success": True, "document": doc.as_dict()}
		except Exception as e:
			return {"success": False, "error": f"{e!s}"}
