"""
MCP Chat Log controller.
"""

import frappe
from frappe.model.document import Document
from frappe.utils import now


class MCPChatLog(Document):
	"""Controller for MCP Chat Log DocType."""

	def before_insert(self):
		"""Set created_at timestamp."""
		self.created_at = now()
