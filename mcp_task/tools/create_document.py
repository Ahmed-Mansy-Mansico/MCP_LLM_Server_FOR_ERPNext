"""
Create Document Tool for MCP Task.
Handles creation of ERPNext documents with validation and permissions.
"""

from typing import Any

import frappe

from mcp_task.core.base_tool import BaseTool


class CreateDocumentTool(BaseTool):
	"""
	Tool for creating new ERPNext documents.
	"""

	def __init__(self):
		super().__init__()
		self.name = "create_document"
		self.description = """Create new ERPNext documents with proper validation and field support.

**Usage Examples:**
• Customer: {"customer_name": "ABC Corp", "customer_type": "Company"}
• Item: {"item_code": "ITEM001", "item_name": "Sample Item", "item_group": "Products"}
• Sales Invoice: {"customer": "Customer1", "items": [{"item_code": "ITEM001", "qty": 5, "rate": 200}]}

**Important Notes:**
• Child tables must be lists of dictionaries
• Referenced records must exist in system
• Check required fields using get_doctype_info tool first"""

		self.inputSchema = {
			"type": "object",
			"properties": {
				"doctype": {
					"type": "string",
					"description": "The ERPNext DocType name (e.g., 'Customer', 'Item', 'Sales Invoice')",
				},
				"data": {
					"type": "object",
					"description": "Document field data as key-value pairs with all required fields",
				},
				"submit": {
					"type": "boolean",
					"default": False,
					"description": "Whether to submit the document after creation (for submittable doctypes)",
				},
			},
			"required": ["doctype", "data"],
		}

	def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
		"""Create a new document."""
		doctype = arguments.get("doctype")
		data = arguments.get("data", {})
		submit = arguments.get("submit", False)

		if not doctype or not data:
			return {"success": False, "error": "Both 'doctype' and 'data' are required"}

		try:
			# Check if user has permission to create this doctype
			if not frappe.has_permission(doctype, "create"):
				return {"success": False, "error": f"No permission to create {doctype} documents"}

			# Create document
			doc = frappe.new_doc(doctype)

			# Get DocType metadata for proper field handling
			meta = frappe.get_meta(doctype)
			table_fields = {f.fieldname: f.options for f in meta.fields if f.fieldtype == "Table"}

			# Set field values with proper child table handling
			for field, value in data.items():
				if field in table_fields:
					# Handle child table fields
					if isinstance(value, list):
						for row_data in value:
							if isinstance(row_data, dict):
								doc.append(field, row_data)
							else:
								raise ValueError(f"Child table '{field}' requires list of dictionaries")
					else:
						raise ValueError(f"Child table '{field}' requires a list")
				else:
					# Handle regular fields
					setattr(doc, field, value)

			# Save document
			doc.insert()

			result = {
				"success": True,
				"name": doc.name,
				"doctype": doctype,
				"message": f"{doctype} '{doc.name}' created successfully",
			}

			# Submit if requested and user has permission
			if submit and doc.docstatus == 0:
				if frappe.has_permission(doctype, "submit"):
					try:
						doc.submit()
						result["submitted"] = True
						result["message"] = f"{doctype} '{doc.name}' created and submitted successfully"
					except Exception as e:
						result["submit_error"] = f"Submit failed: {e!s}"
				else:
					result["submit_error"] = "No permission to submit documents"

			return result

		except Exception as e:
			return {"success": False, "error": f"Failed to create {doctype}: {e!s}", "doctype": doctype}
