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
			doc_data = doc.as_dict()

			# Enhanced permission check with MCP configuration
			perm_result = self.validate_permissions(doctype=doctype, operation="read", doc_data=doc_data)
			if not perm_result.get("success", False):
				return {"success": False, "error": perm_result.get("error", "Permission denied")}

			# Apply field restrictions if any
			if perm_result.get("filtered_data"):
				doc_data = perm_result["filtered_data"]

			return {"success": True, "document": doc_data}
		except Exception as e:
			return {"success": False, "error": f"{e!s}"}
