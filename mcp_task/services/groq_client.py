"""
Groq API Client Service for MCP Task.
Free AI API alternative to Claude with fast inference.
"""

import json
import time
from typing import Any, Dict, List

import frappe
import requests
from frappe.utils import cint, flt


class GroqAPIClient:
    """Client for interacting with Groq API (free tier)."""

    def __init__(self, settings=None):
        """Initialize Groq API client with settings."""
        self.settings = settings or self._get_settings()
        self.session = requests.Session()

        # Rate limiting
        self.last_request_time = 0
        self.request_count = 0
        self.minute_start = time.time()

    def _get_settings(self):
        """Get AI API settings."""
        from mcp_task.mcp_task.doctype.ai_api_settings.ai_api_settings import (
            AIAPISettings,
        )

        settings = AIAPISettings.get_active_settings()
        if not settings:
            frappe.throw(
                "No active AI API settings found. Please configure AI API settings first."
            )

        api_key = settings.get_decrypted_api_key()
        if not api_key:
            frappe.throw("AI API key not found or could not be decrypted.")

        return settings

    def _check_rate_limit(self):
        """Check and enforce rate limiting."""
        current_time = time.time()

        # Reset counter every minute
        if current_time - self.minute_start > 60:
            self.minute_start = current_time
            self.request_count = 0

        # Check if we've exceeded rate limit (conservative limit)
        if self.request_count >= 20:  # 20 requests per minute to be safe
            wait_time = 60 - (current_time - self.minute_start)
            if wait_time > 0:
                frappe.throw(
                    f"Rate limit exceeded. Please wait {wait_time:.1f} seconds."
                )

        self.request_count += 1

    def _make_request(
        self, messages: List[Dict], system_prompt: str = None, tools: List[Dict] = None
    ) -> Dict[str, Any]:
        """Make request to Groq API."""
        self._check_rate_limit()

        api_key = self.settings.get_decrypted_api_key()

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }

        # Prepare messages with system prompt
        formatted_messages = []

        if system_prompt:
            formatted_messages.append({"role": "system", "content": str(system_prompt)})

        # Validate and clean messages
        for msg in messages:
            if isinstance(msg, dict) and "role" in msg and "content" in msg:
                # Ensure content is string and not empty
                content = str(msg["content"]).strip()
                if content:
                    formatted_messages.append({"role": msg["role"], "content": content})

        # Ensure we have at least one message
        if not formatted_messages or not any(
            msg["role"] == "user" for msg in formatted_messages
        ):
            frappe.throw("At least one user message is required")

        # Validate and clean up parameters for Groq API compatibility
        max_tokens = cint(self.settings.max_tokens)
        temperature = flt(self.settings.temperature)

        # Groq API constraints
        if max_tokens > 32768:
            max_tokens = 32768
        if max_tokens < 1:
            max_tokens = 100
        if temperature > 2.0:
            temperature = 1.0
        if temperature < 0.0:
            temperature = 0.0

        payload = {
            "model": self.settings.model,
            "messages": formatted_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        # Add tool support only for compatible models and if tools provided
        if tools and self.settings.model in [
            "llama-3.1-8b-instant",
            "llama-3.2-1b-preview",
            "llama-3.2-3b-preview",
            "mixtral-8x7b-32768",
        ]:
            # Validate tools format for Groq
            valid_tools = []
            for tool in tools:
                if isinstance(tool, dict) and "type" in tool and "function" in tool:
                    valid_tools.append(tool)

            if valid_tools:
                payload["tools"] = valid_tools
                payload["tool_choice"] = "auto"

        url = "https://api.groq.com/openai/v1/chat/completions"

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
                        f"Groq API error {response.status_code}: {response.text}"
                    )
                    frappe.log_error(error_msg, "Groq API Error")
                    # Log the payload for debugging 400 errors
                    if response.status_code == 400:
                        frappe.log_error(
                            f"Request payload: {json.dumps(payload, indent=2)}",
                            "Groq API Bad Request",
                        )
                    if attempt == self.settings.retry_attempts - 1:
                        frappe.throw(
                            f"Groq API request failed: {response.status_code} - {response.text}"
                        )

            except requests.exceptions.Timeout:
                if attempt == self.settings.retry_attempts - 1:
                    frappe.throw("Groq API request timed out")
                time.sleep(2**attempt)

            except requests.exceptions.RequestException as e:
                if attempt == self.settings.retry_attempts - 1:
                    frappe.throw(f"Groq API request failed: {str(e)}")
                time.sleep(2**attempt)

        frappe.throw("All retry attempts failed")

    def send_message(
        self,
        messages: List[Dict],
        system_prompt: str = None,
        available_tools: List[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Send message to Groq and get response.

        Args:
                messages: List of message objects with role and content
                system_prompt: Optional system prompt
                available_tools: List of available MCP tools (limited support)

        Returns:
                Dict containing response and any tool calls
        """
        try:
            # Convert MCP tools to OpenAI format (if supported)
            openai_tools = []
            if available_tools and self.settings.model in [
                "llama-3.1-8b-instant",
                "llama-3.2-1b-preview",
                "llama-3.2-3b-preview",
                "mixtral-8x7b-32768",
            ]:
                openai_tools = self._convert_mcp_tools_to_openai_format(available_tools)

            response_data = self._make_request(messages, system_prompt, openai_tools)

            # Process response
            response_text = ""
            tool_calls = []

            if "choices" in response_data and len(response_data["choices"]) > 0:
                message = response_data["choices"][0]["message"]
                response_text = message.get("content", "")

                # Handle tool calls (if supported)
                if message.get("tool_calls"):
                    for tool_call in message["tool_calls"]:
                        if tool_call["type"] == "function":
                            tool_calls.append(
                                {
                                    "id": tool_call["id"],
                                    "name": tool_call["function"]["name"],
                                    "arguments": json.loads(
                                        tool_call["function"]["arguments"]
                                    ),
                                }
                            )

            return {
                "success": True,
                "response": response_text,
                "tool_calls": tool_calls,
                "usage": response_data.get("usage", {}),
            }

        except Exception as e:
            frappe.log_error(f"Groq API client error: {str(e)}", "Groq API Client")
            return {
                "success": False,
                "error": str(e),
                "response": "I'm sorry, I encountered an error while processing your request.",
            }

    def _convert_mcp_tools_to_openai_format(self, mcp_tools: List[Dict]) -> List[Dict]:
        """Convert MCP tool format to OpenAI tool format."""
        openai_tools = []

        for tool in mcp_tools:
            # Enhanced description for create_document to be clear about data structure
            description = tool["description"]
            if tool["name"] == "create_document":
                description += """

CRITICAL: Parameters must be structured as:
{
  "doctype": "Customer",
  "data": {
    "customer_name": "Name Here",
    "customer_type": "Individual",
    "email_id": "email@example.com"
  }
}

Do NOT put fields directly at root level. All document fields go inside the "data" object."""

            openai_tool = {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": description,
                    "parameters": tool.get("inputSchema", {}),
                },
            }
            openai_tools.append(openai_tool)

        return openai_tools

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
                            "role": "tool",
                            "content": json.dumps(result, indent=2)
                            if isinstance(result, dict)
                            else str(result),
                        }
                    )
                except Exception as e:
                    results.append(
                        {
                            "tool_call_id": tool_call["id"],
                            "role": "tool",
                            "content": f"Error executing tool: {str(e)}",
                        }
                    )

        except Exception as e:
            frappe.log_error(f"Tool execution error: {str(e)}", "Groq Tool Execution")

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

            # Build message history (limit to last 6 messages for free tier)
            messages = (conversation_history or [])[-6:]
            messages.append({"role": "user", "content": user_message})

            # System prompt for ERPNext context
            system_prompt = """You are an AI assistant for ERPNext with access to powerful tools for managing ERP data.

CRITICAL: When users request ERPNext operations (create customer, make item, etc.), you MUST use the available tools to actually perform the actions in ERPNext.

TOOL USAGE FORMAT (VERY IMPORTANT):
For create_document, structure parameters as:
{
  "doctype": "Customer", 
  "data": {
    "customer_name": "Ahmed Mansy",
    "customer_type": "Individual", 
    "email_id": "ahmedmansy25@gmail.com"
  }
}

DO NOT put document fields at root level. All fields must go inside the "data" object.

Available capabilities:
- create_document: Create new ERPNext documents (customers, items, sales orders, etc.)
- read_document: Get details of existing documents  
- update_document: Modify existing documents
- list_documents: Search and filter documents
- delete_document: Remove documents (with safety checks)

Guidelines:
1. ALWAYS use tools for ERPNext operations - don't just describe what you would do
2. Structure tool parameters correctly with "data" wrapper for document fields
3. Provide clear status updates about what you're actually doing
4. Ask for clarification if required fields are missing
5. Confirm successful operations with specific details (like document names/IDs)

Be helpful, accurate, and ACTUALLY execute the requested ERPNext operations using tools with correct parameter structure."""

            # Initial request
            response = self.send_message(messages, system_prompt, available_tools)

            if not response["success"]:
                return response

            # Handle tool calls if any
            if response["tool_calls"]:
                # Execute tools
                tool_results = self.execute_tool_calls(response["tool_calls"])

                # Add assistant message with tool calls - Groq requires proper format
                assistant_msg = {
                    "role": "assistant",
                    "content": response["response"]
                    or "I'll execute the requested action for you.",
                    "tool_calls": [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": json.dumps(tc["arguments"]),
                            },
                        }
                        for tc in response["tool_calls"]
                    ],
                }

                messages.append(assistant_msg)

                # Add tool results with proper Groq format
                for tool_result in tool_results:
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_result["tool_call_id"],
                            "content": tool_result["content"],
                        }
                    )

                # Get final response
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
                f"Conversation processing error: {str(e)}", "Groq Conversation"
            )
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error while processing your request. Please try again.",
            }


def get_groq_client():
    """Get initialized Groq API client."""
    return GroqAPIClient()
