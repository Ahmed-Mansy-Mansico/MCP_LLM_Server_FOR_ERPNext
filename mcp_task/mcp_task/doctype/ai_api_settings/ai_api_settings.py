# Copyright (c) 2025, Mansy and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.password import get_decrypted_password


class AIAPISettings(Document):
    """DocType for managing AI API credentials and configuration for multiple providers."""

    def validate(self):
        """Validate settings before saving."""
        self.validate_api_key()
        self.validate_temperature()
        self.validate_max_tokens()
        self.validate_url()
        self.set_default_values_for_provider()

    def validate_api_key(self):
        """Validate API key format based on provider."""
        if not self.api_key:
            return

        provider = self.provider

        if provider == "Groq (Free)":
            if not self.api_key.startswith("gsk_"):
                frappe.msgprint(
                    _("Groq API Key should start with 'gsk_'"),
                    alert=True,
                    indicator="orange",
                )
        elif provider == "Claude (Anthropic)":
            if not self.api_key.startswith(("sk-ant-", "ant-")):
                frappe.msgprint(
                    _("Claude API Key should start with 'sk-ant-' or 'ant-'"),
                    alert=True,
                    indicator="orange",
                )
        elif provider == "OpenAI (Paid)":
            if not self.api_key.startswith("sk-"):
                frappe.msgprint(
                    _("OpenAI API Key should start with 'sk-'"),
                    alert=True,
                    indicator="orange",
                )
        elif provider == "Hugging Face (Free)":
            if not self.api_key.startswith("hf_"):
                frappe.msgprint(
                    _("Hugging Face token should start with 'hf_'"),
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
        if self.max_tokens and self.max_tokens > 32768:
            frappe.throw(_("Max tokens cannot exceed 32,768"))

    def validate_url(self):
        """Validate API base URL."""
        if self.api_base_url:
            if not self.api_base_url.startswith(("http://", "https://")):
                frappe.throw(_("API Base URL must start with http:// or https://"))

    def set_default_values_for_provider(self):
        """Set default values based on selected provider."""
        provider_defaults = {
            "Groq (Free)": {
                "api_base_url": "https://api.groq.com",
                "model": "llama-3.1-8b-instant",
                "rate_limit_per_minute": 20,
            },
            "Claude (Anthropic)": {
                "api_base_url": "https://api.anthropic.com",
                "model": "claude-3-5-sonnet-20241022",
                "rate_limit_per_minute": 60,
            },
            "OpenAI (Paid)": {
                "api_base_url": "https://api.openai.com",
                "model": "gpt-4o-mini",
                "rate_limit_per_minute": 60,
            },
            "Hugging Face (Free)": {
                "api_base_url": "https://api-inference.huggingface.co",
                "model": "microsoft/DialoGPT-medium",
                "rate_limit_per_minute": 10,
            },
            "Cohere (Free)": {
                "api_base_url": "https://api.cohere.ai",
                "model": "command",
                "rate_limit_per_minute": 5,
            },
            "Together AI (Free)": {
                "api_base_url": "https://api.together.xyz",
                "model": "meta-llama/Llama-2-70b-chat-hf",
                "rate_limit_per_minute": 10,
            },
        }

        defaults = provider_defaults.get(self.provider, {})

        # Only set if not already set
        if not self.api_base_url and defaults.get("api_base_url"):
            self.api_base_url = defaults["api_base_url"]
        if not self.model and defaults.get("model"):
            self.model = defaults["model"]
        if not self.rate_limit_per_minute and defaults.get("rate_limit_per_minute"):
            self.rate_limit_per_minute = defaults["rate_limit_per_minute"]

    def get_decrypted_api_key(self):
        """Get decrypted API key."""
        try:
            return get_decrypted_password("AI API Settings", self.name, "api_key")
        except Exception:
            frappe.log_error("Failed to decrypt AI API key")
            return None

    @staticmethod
    def get_active_settings():
        """Get the active AI API settings."""
        settings = frappe.db.get_list(
            "AI API Settings",
            filters={"enabled": 1},
            fields=[
                "name",
                "provider",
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
            setting = frappe.get_doc("AI API Settings", settings[0].name)
            return setting
        return None

    @staticmethod
    def create_default_settings():
        """Create default AI API settings if none exist."""
        if not frappe.db.exists("AI API Settings", "Claude Default"):
            doc = frappe.new_doc("AI API Settings")
            doc.setting_name = "Claude Default"
            doc.provider = "Claude (Anthropic)"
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
        return frappe.get_doc("AI API Settings", "Claude Default")

    def get_client(self):
        """Get appropriate API client based on provider."""
        provider = self.provider

        if provider == "Groq (Free)":
            from mcp_task.services.groq_client import get_groq_client

            return get_groq_client()
        elif provider == "Claude (Anthropic)":
            from mcp_task.services.claude_client import get_claude_client

            return get_claude_client()
        else:
            frappe.throw(
                f"Provider {provider} not yet implemented. Use Groq (Free) or Claude (Anthropic)."
            )
