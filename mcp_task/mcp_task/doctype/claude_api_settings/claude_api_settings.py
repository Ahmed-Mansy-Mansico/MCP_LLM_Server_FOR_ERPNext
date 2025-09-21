# Copyright (c) 2025, Mansy and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.password import get_decrypted_password


class ClaudeAPISettings(Document):
    """DocType for managing Claude API credentials and configuration."""

    def validate(self):
        """Validate settings before saving."""
        self.validate_api_key()
        self.validate_temperature()
        self.validate_max_tokens()
        self.validate_url()

    def validate_api_key(self):
        """Validate API key format."""
        if self.api_key:
            # Basic validation for Claude API key format
            if not self.api_key.startswith(("sk-ant-", "ant-")):
                frappe.msgprint(
                    _("API Key should start with 'sk-ant-' or 'ant-'"),
                    alert=True,
                    indicator="orange",
                )

    def validate_temperature(self):
        """Validate temperature range."""
        if self.temperature is not None:
            if not 0.0 <= self.temperature <= 1.0:
                frappe.throw(_("Temperature must be between 0.0 and 1.0"))

    def validate_max_tokens(self):
        """Validate max tokens range."""
        if self.max_tokens and self.max_tokens < 1:
            frappe.throw(_("Max tokens must be greater than 0"))
        if self.max_tokens and self.max_tokens > 200000:
            frappe.throw(_("Max tokens cannot exceed 200,000"))

    def validate_url(self):
        """Validate API base URL."""
        if self.api_base_url:
            if not self.api_base_url.startswith(("http://", "https://")):
                frappe.throw(_("API Base URL must start with http:// or https://"))

    def get_decrypted_api_key(self):
        """Get decrypted API key."""
        try:
            return get_decrypted_password("Claude API Settings", self.name, "api_key")
        except Exception:
            frappe.log_error("Failed to decrypt Claude API key")
            return None

    @staticmethod
    def get_active_settings():
        """Get the active Claude API settings."""
        settings = frappe.db.get_list(
            "Claude API Settings",
            filters={"enabled": 1},
            fields=[
                "name",
                "model",
                "max_tokens",
                "temperature",
                "api_base_url",
                "timeout",
                "retry_attempts",
                "rate_limit_per_minute",
            ],
            limit=1,
        )

        if settings:
            setting = frappe.get_doc("Claude API Settings", settings[0].name)
            return setting
        return None

    @staticmethod
    def create_default_settings():
        """Create default Claude API settings if none exist."""
        if not frappe.db.exists("Claude API Settings", "Default"):
            doc = frappe.new_doc("Claude API Settings")
            doc.setting_name = "Default"
            doc.model = "claude-3-5-sonnet-20241022"
            doc.max_tokens = 4096
            doc.temperature = 0.1
            doc.api_base_url = "https://api.anthropic.com"
            doc.timeout = 30
            doc.retry_attempts = 3
            doc.rate_limit_per_minute = 60
            doc.enabled = 0  # Disabled by default until API key is set
            doc.save(ignore_permissions=True)
            frappe.db.commit()
            return doc
        return frappe.get_doc("Claude API Settings", "Default")
