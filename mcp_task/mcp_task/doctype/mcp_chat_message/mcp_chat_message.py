"""
MCP Chat Message controller.
"""

import frappe
from frappe.model.document import Document
from frappe.utils import now


class MCPChatMessage(Document):
	"""Controller for MCP Chat Message DocType."""

	def before_insert(self):
		"""Set created_at timestamp."""
		self.created_at = now()
