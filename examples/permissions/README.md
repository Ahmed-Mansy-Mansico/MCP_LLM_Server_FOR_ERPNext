# MCP Task - Permission Configuration Examples

This directory contains example permission configurations demonstrating various access control scenarios for MCP Task.

## Configuration Examples

### 1. Basic User Restrictions (`basic_user_restrictions.json`)
Limits standard users to read-only access with sensitive field filtering.

### 2. Department-Specific Access (`hr_department_access.json`) 
Allows HR users full access to Employee records with conditional restrictions.

### 3. Financial Data Protection (`financial_data_protection.json`)
Restricts access to financial documents and sensitive monetary fields.

### 4. Sales Team Configuration (`sales_team_config.json`)
Gives Sales users comprehensive access to customer and sales data with territory restrictions.

### 5. Time-Based Access Control (`time_based_access.json`)
Implements business hours restrictions and conditional weekend access.

## Installation Instructions

1. **Navigate to MCP Permission Configuration**:
   Setup > MCP Task > MCP Permission Configuration

2. **Import Configuration**:
   - Click "New" to create a new configuration
   - Copy the JSON content from the example files
   - Paste into the appropriate fields
   - Save and enable the configuration

3. **Test Configuration**:
   - Use the chat interface with a test user having the specified roles
   - Verify that restrictions are properly applied

## Customization Guide

Each example can be customized by modifying:
- `user_roles`: Which user roles the configuration applies to
- `doctype_name`: Specific DocType to restrict (leave blank for all)
- `tool_names`: Which tools are affected (leave blank for all tools)
- `field_restrictions`: Which fields to show/hide
- `operation_restrictions`: Which operations are allowed
- `condition_script`: Custom Python logic for dynamic restrictions

## Security Notes

- Always test configurations in a development environment first
- Start with restrictive permissions and gradually expand access
- Monitor audit logs to ensure configurations work as expected
- Regular review and update of permission rules is recommended
