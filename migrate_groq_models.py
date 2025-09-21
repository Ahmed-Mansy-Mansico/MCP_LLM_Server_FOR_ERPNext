"""
Migration script to update deprecated Groq models to current supported ones.
Run this after updating the app to fix existing AI API Settings.
"""

import frappe


def migrate_groq_models():
    """Update deprecated Groq models to current supported ones."""

    # Mapping of old models to new models
    model_migration_map = {
        "llama-3.1-70b-versatile": "llama-3.1-8b-instant",
        "llama-3.1-405b-reasoning": "llama-3.1-8b-instant",
        # Add other deprecated models as needed
    }

    # Get all AI API Settings
    settings_list = frappe.get_all(
        "AI API Settings", fields=["name", "model", "provider"]
    )

    updated_count = 0

    for settings in settings_list:
        if settings.provider == "Groq (Free)" and settings.model in model_migration_map:
            new_model = model_migration_map[settings.model]

            # Update the document
            doc = frappe.get_doc("AI API Settings", settings.name)
            doc.model = new_model
            doc.save()

            frappe.db.commit()

            print(f"✅ Updated {settings.name}: {settings.model} → {new_model}")
            updated_count += 1

    if updated_count > 0:
        print(f"\n🎉 Successfully updated {updated_count} AI API Settings records!")
    else:
        print("ℹ️ No AI API Settings records needed updating.")


if __name__ == "__main__":
    # Run the migration
    frappe.init()
    frappe.connect()
    migrate_groq_models()
    frappe.destroy()
