"""
Claude API Client Service for MCP Task.
Handles communication with Anthropic's Claude API for chat responses and tool calling.
"""

import json
import time
from typing import Any, Dict, List

import frappe
import requests
from frappe.utils import cint, flt


class ClaudeAPIClient:
    """Client for interacting with Claude API."""

    def __init__(self, settings=None):
        """Initialize Claude API client with settings."""
        self.settings = settings or self._get_settings()
        self.session = requests.Session()

        # Rate limiting
        self.last_request_time = 0
        self.request_count = 0
        self.minute_start = time.time()

    def _get_settings(self):
        """Get Claude API settings."""
        from mcp_task.mcp_task.doctype.claude_api_settings.claude_api_settings import (
            ClaudeAPISettings,
        )

        settings = ClaudeAPISettings.get_active_settings()
        if not settings:
            frappe.throw(
                "No active Claude API settings found. Please configure Claude API settings first."
            )

        api_key = settings.get_decrypted_api_key()
        if not api_key:
            frappe.throw("Claude API key not found or could not be decrypted.")

        return settings

    def _check_rate_limit(self):
        """Check and enforce rate limiting."""
        current_time = time.time()

        # Reset counter every minute
        if current_time - self.minute_start > 60:
            self.minute_start = current_time
            self.request_count = 0

        # Check if we've exceeded rate limit
        if self.request_count >= self.settings.rate_limit_per_minute:
            wait_time = 60 - (current_time - self.minute_start)
            if wait_time > 0:
                frappe.throw(
                    f"Rate limit exceeded. Please wait {wait_time:.1f} seconds."
                )

        self.request_count += 1

    def _make_request(
        self, messages: List[Dict], system_prompt: str = None, tools: List[Dict] = None
    ) -> Dict[str, Any]:
        """Make request to Claude API."""
        self._check_rate_limit()

        api_key = self.settings.get_decrypted_api_key()

        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        }

        payload = {
            "model": self.settings.model,
            "max_tokens": cint(self.settings.max_tokens),
            "temperature": flt(self.settings.temperature),
            "messages": messages,
        }

        if system_prompt:
            payload["system"] = system_prompt

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = {"type": "auto"}

        url = f"{self.settings.api_base_url.rstrip('/')}/v1/messages"

        for attempt in range(self.settings.retry_attempts):
            try:
                response = self.session.post(
                    url, headers=headers, json=payload, timeout=self.settings.timeout
                )

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429:
                    # Rate limited, wait and retry
                    wait_time = 2**attempt
                    frappe.log_error(
                        f"Rate limited, waiting {wait_time}s before retry {attempt + 1}"
                    )
                    time.sleep(wait_time)
                    continue
                else:
                    error_msg = (
                        f"Claude API error {response.status_code}: {response.text}"
                    )
                    frappe.log_error(error_msg, "Claude API Error")
                    if attempt == self.settings.retry_attempts - 1:
                        frappe.throw(
                            f"Claude API request failed: {response.status_code}"
                        )

            except requests.exceptions.Timeout:
                if attempt == self.settings.retry_attempts - 1:
                    frappe.throw("Claude API request timed out")
                time.sleep(2**attempt)

            except requests.exceptions.RequestException as e:
                if attempt == self.settings.retry_attempts - 1:
                    frappe.throw(f"Claude API request failed: {str(e)}")
                time.sleep(2**attempt)

        frappe.throw("All retry attempts failed")

    def send_message(
        self,
        messages: List[Dict],
        system_prompt: str = None,
        available_tools: List[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Send message to Claude and get response.

        Args:
                messages: List of message objects with role and content
                system_prompt: Optional system prompt
                available_tools: List of available MCP tools

        Returns:
                Dict containing response and any tool calls
        """
        try:
            # Prepare tools for Claude API format
            claude_tools = []
            if available_tools:
                claude_tools = self._convert_mcp_tools_to_claude_format(available_tools)

            response_data = self._make_request(messages, system_prompt, claude_tools)

            # Process response
            response_text = ""
            tool_calls = []

            if "content" in response_data:
                for content_block in response_data["content"]:
                    if content_block["type"] == "text":
                        response_text += content_block["text"]
                    elif content_block["type"] == "tool_use":
                        tool_calls.append(
                            {
                                "id": content_block["id"],
                                "name": content_block["name"],
                                "arguments": content_block["input"],
                            }
                        )

            return {
                "success": True,
                "response": response_text,
                "tool_calls": tool_calls,
                "usage": response_data.get("usage", {}),
            }

        except Exception as e:
            frappe.log_error(f"Claude API client error: {str(e)}", "Claude API Client")
            return {
                "success": False,
                "error": str(e),
                "response": "I'm sorry, I encountered an error while processing your request.",
            }

    def _convert_mcp_tools_to_claude_format(self, mcp_tools: List[Dict]) -> List[Dict]:
        """Convert MCP tool format to Claude API tool format."""
        claude_tools = []

        for tool in mcp_tools:
            claude_tool = {
                "name": tool["name"],
                "description": tool["description"],
                "input_schema": tool.get("inputSchema", {}),
            }
            claude_tools.append(claude_tool)

        return claude_tools

    def execute_tool_calls(self, tool_calls: List[Dict]) -> List[Dict]:
        """Execute tool calls and return results."""
        results = []

        try:
            from mcp_task.core.tool_registry import get_tool_registry

            registry = get_tool_registry()

            for tool_call in tool_calls:
                try:
                    result = registry.execute_tool(
                        tool_call["name"], tool_call["arguments"]
                    )
                    results.append(
                        {
                            "tool_call_id": tool_call["id"],
                            "type": "tool_result",
                            "content": json.dumps(result, indent=2)
                            if isinstance(result, dict)
                            else str(result),
                        }
                    )
                except Exception as e:
                    results.append(
                        {
                            "tool_call_id": tool_call["id"],
                            "type": "tool_result",
                            "content": f"Error executing tool: {str(e)}",
                            "is_error": True,
                        }
                    )

        except Exception as e:
            frappe.log_error(f"Tool execution error: {str(e)}", "Claude Tool Execution")
            results.append(
                {
                    "tool_call_id": "error",
                    "type": "tool_result",
                    "content": f"Tool registry error: {str(e)}",
                    "is_error": True,
                }
            )

        return results

    def process_conversation_turn(
        self, user_message: str, conversation_history: List[Dict] = None
    ) -> Dict[str, Any]:
        """
        Process a complete conversation turn with tool support.

        Args:
                user_message: User's message
                conversation_history: Previous conversation messages

        Returns:
                Dict with final response and metadata
        """
        try:
            # Get available tools
            from mcp_task.core.tool_registry import get_tool_registry

            registry = get_tool_registry()
            available_tools = registry.list_tools()

            # Build message history
            messages = conversation_history or []
            messages.append({"role": "user", "content": user_message})

            # System prompt for ERPNext context
            system_prompt = """You are an AI assistant for ERPNext, a comprehensive ERP system. You have access to various tools to help users manage their ERPNext data.

Your capabilities include:
- Creating, reading, updating, and deleting ERPNext documents
- Searching and listing documents with filters
- Managing customers, items, sales orders, invoices, and other business documents
- User management and system administration tasks

When users ask for help:
1. Understand their request clearly
2. Use the appropriate tools to fulfill their needs
3. Provide clear, helpful responses
4. If a task requires multiple steps, explain what you're doing
5. Always respect user permissions and system constraints

Be helpful, accurate, and professional in all interactions."""

            # Initial request to Claude
            response = self.send_message(messages, system_prompt, available_tools)

            if not response["success"]:
                return response

            # Handle tool calls if any
            if response["tool_calls"]:
                # Execute tools
                tool_results = self.execute_tool_calls(response["tool_calls"])

                # Add assistant message with tool calls
                assistant_message = {"role": "assistant", "content": []}

                if response["response"]:
                    assistant_message["content"].append(
                        {"type": "text", "text": response["response"]}
                    )

                for tool_call in response["tool_calls"]:
                    assistant_message["content"].append(
                        {
                            "type": "tool_use",
                            "id": tool_call["id"],
                            "name": tool_call["name"],
                            "input": tool_call["arguments"],
                        }
                    )

                messages.append(assistant_message)

                # Add tool results
                messages.append({"role": "user", "content": tool_results})

                # Get final response from Claude
                final_response = self.send_message(messages, system_prompt)

                if final_response["success"]:
                    return {
                        "success": True,
                        "response": final_response["response"],
                        "tool_calls_made": [
                            tool["name"] for tool in response["tool_calls"]
                        ],
                        "usage": {
                            "initial_tokens": response.get("usage", {}),
                            "final_tokens": final_response.get("usage", {}),
                        },
                    }
                else:
                    return final_response

            else:
                # No tools needed, return direct response
                return response

        except Exception as e:
            frappe.log_error(
                f"Conversation processing error: {str(e)}", "Claude Conversation"
            )
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error while processing your request. Please try again.",
            }


def get_claude_client():
    """Get initialized Claude API client."""
    return ClaudeAPIClient()
