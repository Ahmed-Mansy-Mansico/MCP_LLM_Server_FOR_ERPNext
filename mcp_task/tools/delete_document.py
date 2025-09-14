"""
Delete Document Tool for MCP Task.
Handles deletion of ERPNext documents with validation and permissions.
"""

from typing import Any

import frappe

from mcp_task.core.base_tool import BaseTool


class DeleteDocumentTool(BaseTool):
	"""
	Tool for deleting ERPNext documents.
	"""

	def __init__(self):
		super().__init__()
		self.name = "delete_document"
		self.description = """Delete ERPNext documents with proper validation and permission checks.

**Usage Examples:**
• Delete a draft document: {"doctype": "Sales Order", "name": "SO-001"}
• Force delete (if permitted): {"doctype": "Customer", "name": "CUST-001", "force": true}

**Important Notes:**
• Cannot delete submitted documents (must cancel first)
• Respects ERPNext deletion rules and validations
• Requires delete permissions for the DocType
• Some documents may have restrictions due to linked documents"""

		self.inputSchema = {
			"type": "object",
			"properties": {
				"doctype": {
					"type": "string",
					"description": "The ERPNext DocType name (e.g., 'Customer', 'Item', 'Sales Invoice')",
				},
				"name": {
					"type": "string",
					"description": "The name/ID of the document to delete",
				},
				"force": {
					"type": "boolean",
					"description": "Force delete even if document has links (use with caution)",
					"default": False,
				},
			},
			"required": ["doctype", "name"],
		}

	def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
		"""
		Execute document deletion.

		Args:
		    arguments: Dictionary containing doctype, name, and optional force flag

		Returns:
		    Dictionary containing deletion result
		"""
		try:
			doctype = arguments.get("doctype")
			name = arguments.get("name")
			force = arguments.get("force", False)

			if not doctype or not name:
				return {"success": False, "error": "Both doctype and name are required"}

			# Check if user has permission to delete this doctype
			if not frappe.has_permission(doctype, "delete"):
				return {"success": False, "error": f"No permission to delete {doctype} documents"}

			# Check if document exists
			if not frappe.db.exists(doctype, name):
				return {"success": False, "error": f"Document {doctype} '{name}' not found"}

			# Get the document
			doc = frappe.get_doc(doctype, name)

			# Check if document is submitted
			if hasattr(doc, "docstatus") and doc.docstatus == 1:
				return {
					"success": False,
					"error": "Cannot delete submitted document. Please cancel first.",
					"docstatus": doc.docstatus,
				}

			# Check if document is cancelled (docstatus = 2)
			if hasattr(doc, "docstatus") and doc.docstatus == 2:
				return {
					"success": False,
					"error": "Cannot delete cancelled document. Document is already cancelled.",
					"docstatus": doc.docstatus,
				}

			# Check for linked documents unless force delete
			if not force:
				linked_docs = self._get_linked_documents(doctype, name)
				if linked_docs:
					return {
						"success": False,
						"error": "Cannot delete document. It is linked to other documents.",
						"linked_documents": linked_docs,
						"suggestion": "Use force=true to delete anyway (use with caution)",
					}

			# Attempt deletion
			try:
				doc.delete(force=force)
				frappe.db.commit()

				result = {
					"success": True,
					"message": f"Successfully deleted {doctype} '{name}'",
					"doctype": doctype,
					"name": name,
					"force_delete": force,
				}

				# Add warning if force delete was used
				if force:
					result["warning"] = "Force delete was used. Linked document references may be broken."

				return result

			except frappe.LinkExistsError as e:
				return {
					"success": False,
					"error": f"Cannot delete document due to existing links: {e!s}",
					"suggestion": "Cancel or delete linked documents first, or use force=true",
				}

			except frappe.ValidationError as e:
				return {"success": False, "error": f"Validation error: {e!s}"}

		except frappe.PermissionError:
			return {"success": False, "error": "Permission denied for document deletion"}

		except Exception as e:
			frappe.log_error(f"Delete document error: {e!s}", "MCP Delete Document Tool")
			return {"success": False, "error": f"Error deleting document: {e!s}"}

	def _get_linked_documents(self, doctype: str, name: str) -> list[dict[str, Any]]:
		"""
		Get list of documents that link to this document.

		Args:
		    doctype: The DocType of the document
		    name: The name of the document

		Returns:
		    List of linked documents with doctype and count
		"""
		try:
			linked_docs = []

			# Get all DocTypes that have links to this DocType
			meta = frappe.get_meta(doctype)
			if not meta:
				return linked_docs

			# Find DocTypes with Link fields pointing to this DocType
			link_fields = frappe.db.sql(
				"""
				SELECT parent, fieldname
				FROM `tabDocField`
				WHERE fieldtype = 'Link'
				AND options = %s
				AND parent != %s
			""",
				(doctype, doctype),
				as_dict=True,
			)

			for link_field in link_fields:
				try:
					# Count documents linking to our document
					count = frappe.db.count(link_field.parent, {link_field.fieldname: name})
					if count > 0:
						linked_docs.append(
							{"doctype": link_field.parent, "field": link_field.fieldname, "count": count}
						)
				except Exception:
					# Skip if there's an error checking this link
					continue

			# Also check Dynamic Link fields
			dynamic_links = frappe.db.sql(
				"""
				SELECT parent, fieldname, options
				FROM `tabDocField`
				WHERE fieldtype = 'Dynamic Link'
			""",
				as_dict=True,
			)

			for dynamic_link in dynamic_links:
				try:
					# Get the reference DocType field name
					ref_doctype_field = dynamic_link.options
					if ref_doctype_field:
						count = frappe.db.count(
							dynamic_link.parent, {ref_doctype_field: doctype, dynamic_link.fieldname: name}
						)
						if count > 0:
							linked_docs.append(
								{
									"doctype": dynamic_link.parent,
									"field": dynamic_link.fieldname,
									"count": count,
									"type": "dynamic_link",
								}
							)
				except Exception:
					continue

			return linked_docs

		except Exception as e:
			frappe.log_error(f"Error getting linked documents: {e!s}", "MCP Delete Document Tool")
			return []
