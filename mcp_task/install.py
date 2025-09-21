"""
Installation hooks for MCP Task app.
"""

import frappe


def after_install():
    """Run after app installation."""
    create_default_ai_settings()
    create_default_claude_settings()  # For backwards compatibility
    create_mcp_administrator_role()
    frappe.db.commit()


def create_default_ai_settings():
    """Create default AI API settings with free provider."""
    try:
        from mcp_task.mcp_task.doctype.ai_api_settings.ai_api_settings import (
            AIAPISettings,
        )

        AIAPISettings.create_default_settings()
        frappe.msgprint(
            "Default AI API settings created with Groq (Free) provider. Please configure your API key in AI API Settings.",
            alert=True,
            indicator="blue",
        )
    except Exception as e:
        frappe.log_error(
            f"Failed to create default AI settings: {str(e)}", "MCP Installation"
        )


def create_default_claude_settings():
    """Create default Claude API settings."""
    try:
        from mcp_task.mcp_task.doctype.claude_api_settings.claude_api_settings import (
            ClaudeAPISettings,
        )

        ClaudeAPISettings.create_default_settings()
        frappe.msgprint(
            "Default Claude API settings created. Please configure your API key in Claude API Settings.",
            alert=True,
            indicator="blue",
        )
    except Exception as e:
        frappe.log_error(
            f"Failed to create default Claude settings: {str(e)}", "MCP Installation"
        )


def create_mcp_administrator_role():
    """Create MCP Administrator role if it doesn't exist."""
    try:
        if not frappe.db.exists("Role", "MCP Administrator"):
            role_doc = frappe.new_doc("Role")
            role_doc.role_name = "MCP Administrator"
            role_doc.desk_access = 1
            role_doc.save(ignore_permissions=True)

            # Give MCP Admin access to Claude settings
            if not frappe.db.exists(
                "Custom DocPerm",
                {"parent": "Claude API Settings", "role": "MCP Administrator"},
            ):
                frappe.get_doc(
                    {
                        "doctype": "Custom DocPerm",
                        "parent": "Claude API Settings",
                        "parenttype": "DocType",
                        "parentfield": "permissions",
                        "role": "MCP Administrator",
                        "read": 1,
                        "write": 1,
                        "create": 1,
                        "delete": 1,
                        "export": 1,
                        "print": 1,
                        "email": 1,
                        "report": 1,
                    }
                ).save(ignore_permissions=True)

            frappe.msgprint(
                "MCP Administrator role created successfully.",
                alert=True,
                indicator="green",
            )

    except Exception as e:
        frappe.log_error(
            f"Failed to create MCP Administrator role: {str(e)}", "MCP Installation"
        )
