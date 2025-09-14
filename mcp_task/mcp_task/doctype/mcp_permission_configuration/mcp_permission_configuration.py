# Copyright (c) 2025, Mansy and contributors
# For license information, please see license.txt

import json
from typing import Any

import frappe
from frappe.model.document import Document


class MCPPermissionConfiguration(Document):
	"""DocType for configuring MCP tool permissions and access control."""

	def validate(self):
		"""Validate the permission configuration."""
		self.validate_json_fields()
		self.validate_roles()
		self.validate_tools()
		self.validate_condition_script()

	def validate_json_fields(self):
		"""Validate JSON format in field and operation restrictions."""
		if self.field_restrictions:
			try:
				json.loads(self.field_restrictions)
			except json.JSONDecodeError as e:
				frappe.throw(f"Invalid JSON in Field Restrictions: {e}")

		if self.operation_restrictions:
			try:
				json.loads(self.operation_restrictions)
			except json.JSONDecodeError as e:
				frappe.throw(f"Invalid JSON in Operation Restrictions: {e}")

	def validate_roles(self):
		"""Validate that specified roles exist."""
		if self.user_roles:
			roles = [role.strip() for role in self.user_roles.split(",")]
			for role in roles:
				if role and not frappe.db.exists("Role", role):
					frappe.throw(f"Role '{role}' does not exist")

	def validate_tools(self):
		"""Validate that specified tools are valid."""
		if self.tool_names:
			# Get available tools from registry
			from mcp_task.core.tool_registry import get_tool_registry

			registry = get_tool_registry()
			available_tools = [tool["name"] for tool in registry.list_tools()]

			tools = [tool.strip() for tool in self.tool_names.split(",")]
			for tool in tools:
				if tool and tool not in available_tools:
					frappe.msgprint(f"Warning: Tool '{tool}' is not currently available", alert=True)

	def validate_condition_script(self):
		"""Validate condition script syntax."""
		if self.condition_script:
			try:
				compile(self.condition_script, "<string>", "exec")
			except SyntaxError as e:
				frappe.throw(f"Syntax error in Condition Script: {e}")

	def check_permission(
		self,
		user: str,
		tool_name: str,
		doctype_name: str | None = None,
		operation: str | None = None,
		doc_data: dict | None = None,
	) -> dict[str, Any]:
		"""
		Check if the permission allows the specified access.

		Args:
			user: Username to check
			tool_name: Name of the tool being used
			doctype_name: DocType being accessed (if applicable)
			operation: Operation being performed (read/create/update/delete)
			doc_data: Document data for condition evaluation

		Returns:
			Dict with success status and filtered data/restrictions
		"""
		if not self.enabled:
			return {"allowed": True, "message": "Permission configuration disabled"}

		# Check user roles
		if not self._check_user_roles(user):
			return {"allowed": True, "message": "Permission does not apply to user roles"}

		# Check tool names
		if not self._check_tool_names(tool_name):
			return {"allowed": True, "message": "Permission does not apply to this tool"}

		# Check doctype
		if not self._check_doctype(doctype_name):
			return {"allowed": True, "message": "Permission does not apply to this doctype"}

		# Check operation restrictions
		operation_result = self._check_operation_restrictions(operation)
		if not operation_result["allowed"]:
			return operation_result

		# Check condition script
		condition_result = self._check_condition_script(user, doctype_name, doc_data)
		if not condition_result["allowed"]:
			return condition_result

		# Apply field restrictions
		filtered_data = self._apply_field_restrictions(doc_data)

		return {
			"allowed": True,
			"message": "Access granted with restrictions applied",
			"filtered_data": filtered_data,
			"field_restrictions": self._get_field_restrictions(),
		}

	def _check_user_roles(self, user: str) -> bool:
		"""Check if user has required roles."""
		if not self.user_roles:
			return True  # No role restriction

		required_roles = [role.strip() for role in self.user_roles.split(",")]
		user_roles = frappe.get_roles(user)

		return any(role in user_roles for role in required_roles)

	def _check_tool_names(self, tool_name: str) -> bool:
		"""Check if tool is in the restricted list."""
		if not self.tool_names:
			return True  # No tool restriction

		restricted_tools = [tool.strip() for tool in self.tool_names.split(",")]
		return tool_name in restricted_tools

	def _check_doctype(self, doctype_name: str | None) -> bool:
		"""Check if doctype matches the restriction."""
		if not self.doctype_name:
			return True  # No doctype restriction

		return doctype_name == self.doctype_name

	def _check_operation_restrictions(self, operation: str | None) -> dict[str, Any]:
		"""Check operation-level restrictions."""
		if not self.operation_restrictions:
			return {"allowed": True}

		try:
			restrictions = json.loads(self.operation_restrictions)

			# Check allowed operations
			allowed_ops = restrictions.get("allowed_operations")
			if allowed_ops and operation not in allowed_ops:
				return {
					"allowed": False,
					"message": f"Operation '{operation}' not allowed. Allowed operations: {allowed_ops}",
				}

			# Check blocked operations
			blocked_ops = restrictions.get("blocked_operations", [])
			if operation in blocked_ops:
				return {"allowed": False, "message": f"Operation '{operation}' is explicitly blocked"}

			return {"allowed": True}

		except (json.JSONDecodeError, KeyError) as e:
			frappe.log_error(f"Error processing operation restrictions: {e}", "MCP Permission")
			return {"allowed": True}  # Allow on error, but log it

	def _check_condition_script(
		self, user: str, doctype_name: str | None, doc_data: dict | None
	) -> dict[str, Any]:
		"""Execute condition script to check access."""
		if not self.condition_script:
			return {"allowed": True}

		try:
			# Prepare execution context
			context = {
				"user": user,
				"doctype": doctype_name,
				"doc": doc_data,
				"frappe": frappe,
				"result": True,  # Default result
			}

			# Execute the script
			exec(self.condition_script, context)

			# Get the result
			allowed = context.get("result", True)

			if not allowed:
				return {"allowed": False, "message": "Access denied by condition script"}

			return {"allowed": True}

		except Exception as e:
			frappe.log_error(f"Error executing condition script: {e}", "MCP Permission")
			return {"allowed": False, "message": f"Condition script execution failed: {e}"}

	def _apply_field_restrictions(self, doc_data: dict | None) -> dict:
		"""Apply field-level restrictions to document data."""
		if not self.field_restrictions or not doc_data:
			return doc_data

		try:
			restrictions = json.loads(self.field_restrictions)

			allowed_fields = restrictions.get("allowed_fields")
			blocked_fields = restrictions.get("blocked_fields", [])

			# If we have allowed fields, only keep those
			if allowed_fields:
				filtered_data = {k: v for k, v in doc_data.items() if k in allowed_fields}
			else:
				# Otherwise, remove blocked fields
				filtered_data = {k: v for k, v in doc_data.items() if k not in blocked_fields}

			return filtered_data

		except (json.JSONDecodeError, KeyError) as e:
			frappe.log_error(f"Error applying field restrictions: {e}", "MCP Permission")
			return doc_data  # Return original data on error

	def _get_field_restrictions(self) -> dict:
		"""Get field restrictions as a dict."""
		if not self.field_restrictions:
			return {}

		try:
			return json.loads(self.field_restrictions)
		except json.JSONDecodeError:
			return {}


def get_permission_configurations(user: str, tool_name: str, doctype_name: str | None = None) -> list:
	"""
	Get all applicable permission configurations for the given context.

	Args:
		user: Username
		tool_name: Tool name
		doctype_name: DocType name (optional)

	Returns:
		List of applicable MCP Permission Configuration documents
	"""
	filters = {"enabled": 1}

	# Build OR conditions for flexible matching
	or_filters = []

	# Configurations that apply to all tools or specific tool
	or_filters.append({"tool_names": ["like", f"%{tool_name}%"]})
	or_filters.append({"tool_names": ["in", ["", None]]})

	# Configurations that apply to all doctypes or specific doctype
	if doctype_name:
		or_filters.append({"doctype_name": doctype_name})
	or_filters.append({"doctype_name": ["in", ["", None]]})

	# Get user roles and add role-based filters
	user_roles = frappe.get_roles(user)
	for role in user_roles:
		or_filters.append({"user_roles": ["like", f"%{role}%"]})
	or_filters.append({"user_roles": ["in", ["", None]]})

	# Query for applicable configurations
	configs = frappe.get_all(
		"MCP Permission Configuration", filters=filters, fields=["name", "title", "priority"]
	)

	# Load and return the documents
	return [frappe.get_doc("MCP Permission Configuration", config.name) for config in configs]


def check_mcp_permissions(
	user: str,
	tool_name: str,
	doctype_name: str | None = None,
	operation: str | None = None,
	doc_data: dict | None = None,
) -> dict[str, Any]:
	"""
	Check MCP permissions for the given context.

	Args:
		user: Username
		tool_name: Tool name
		doctype_name: DocType name
		operation: Operation (read/create/update/delete)
		doc_data: Document data

	Returns:
		Dict with permission result and any applied restrictions
	"""
	# Get applicable permission configurations
	configs = get_permission_configurations(user, tool_name, doctype_name)

	if not configs:
		return {"allowed": True, "message": "No specific restrictions apply"}

	# Check each configuration (most restrictive wins)
	for config in configs:
		result = config.check_permission(user, tool_name, doctype_name, operation, doc_data)
		if not result.get("allowed", True):
			return result

	# If all configurations allow access, apply any field restrictions from the last one
	final_result = {"allowed": True, "message": "Access granted"}

	# Merge field restrictions from all applicable configs
	if doc_data and configs:
		filtered_data = doc_data
		for config in configs:
			temp_result = config.check_permission(user, tool_name, doctype_name, operation, filtered_data)
			if temp_result.get("filtered_data"):
				filtered_data = temp_result["filtered_data"]

		if filtered_data != doc_data:
			final_result["filtered_data"] = filtered_data
			final_result["field_restrictions_applied"] = True

	return final_result
