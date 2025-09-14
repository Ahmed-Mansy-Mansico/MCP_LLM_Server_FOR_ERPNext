"""
MCP Chat Conversation controller.
"""

import frappe
from frappe.model.document import Document
from frappe.utils import now


class MCPChatConversation(Document):
	"""Controller for MCP Chat Conversation DocType."""

	def before_insert(self):
		"""Set created_at timestamp."""
		self.created_at = now()
		self.updated_at = now()

	def before_save(self):
		"""Set updated_at timestamp."""
		self.updated_at = now()

	def validate(self):
		"""Validate conversation data."""
		if not self.user:
			self.user = frappe.session.user

		if not self.title:
			self.title = "New Conversation"
