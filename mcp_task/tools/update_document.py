"""
Update Document Tool for MCP Task.
"""

from typing import Any

import frappe

from mcp_task.core.base_tool import BaseTool


class UpdateDocumentTool(BaseTool):
	"""Tool for updating ERPNext documents."""

	def __init__(self):
		super().__init__()
		self.name = "update_document"
		self.description = "Update ERPNext document fields"
		self.inputSchema = {
			"type": "object",
			"properties": {
				"doctype": {"type": "string"},
				"name": {"type": "string"},
				"data": {"type": "object"},
			},
			"required": ["doctype", "name", "data"],
		}

	def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
		"""Update a document."""
		try:
			doctype = arguments.get("doctype")
			name = arguments.get("name")
			data = arguments.get("data", {})

			if not frappe.has_permission(doctype, "write"):
				return {"success": False, "error": "No write permission"}

			doc = frappe.get_doc(doctype, name)

			for field, value in data.items():
				setattr(doc, field, value)

			doc.save()

			return {"success": True, "name": doc.name, "message": f"{doctype} '{name}' updated successfully"}
		except Exception as e:
			return {"success": False, "error": f"{e!s}"}
