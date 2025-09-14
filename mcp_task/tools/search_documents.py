"""
Search Documents Tool for MCP Task.
"""

from typing import Any

import frappe

from mcp_task.core.base_tool import BaseTool


class SearchDocumentsTool(BaseTool):
	"""Tool for searching ERPNext documents."""

	def __init__(self):
		super().__init__()
		self.name = "search_documents"
		self.description = "Search ERPNext documents by text"
		self.inputSchema = {
			"type": "object",
			"properties": {
				"doctype": {"type": "string"},
				"query": {"type": "string"},
				"limit": {"type": "integer", "default": 20},
			},
			"required": ["doctype", "query"],
		}

	def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
		"""Search documents."""
		try:
			doctype = arguments.get("doctype")
			query = arguments.get("query")
			limit = arguments.get("limit", 20)

			if not frappe.has_permission(doctype, "read"):
				return {"success": False, "error": "No read permission"}

			# Simple search implementation
			meta = frappe.get_meta(doctype)
			search_fields = [f.fieldname for f in meta.fields if f.in_global_search]

			if not search_fields:
				search_fields = ["name"]

			filters = []
			for field in search_fields[:3]:  # Limit to first 3 search fields
				filters.append([doctype, field, "like", f"%{query}%"])

			documents = frappe.get_all(doctype, or_filters=filters, limit=limit)

			return {"success": True, "documents": documents, "query": query}
		except Exception as e:
			return {"success": False, "error": f"{e!s}"}
