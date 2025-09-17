#!/usr/bin/env python3
"""
MCP Bridge for ERPNext MCP Task
Provides a bridge between MCP clients and ERPNext MCP Task API
"""

import json
import sys
import requests
import argparse
from typing import Any, Dict


class MCPBridge:
	"""Bridge between MCP clients and ERPNext MCP Task API."""

	def __init__(self, base_url: str, api_key: str = None, api_secret: str = None):
		"""
		Initialize MCP Bridge.

		Args:
		    base_url: ERPNext base URL (e.g., http://localhost:8000)
		    api_key: ERPNext API key (optional)
		    api_secret: ERPNext API secret (optional)
		"""
		self.base_url = base_url.rstrip("/")
		self.api_key = api_key
		self.api_secret = api_secret
		self.session = requests.Session()

		# Set up authentication
		if api_key and api_secret:
			self.session.headers.update({"Authorization": f"token {api_key}:{api_secret}"})

	def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
		"""
		Handle MCP request and forward to ERPNext.

		Args:
		    request: MCP JSON-RPC 2.0 request

		Returns:
		    MCP JSON-RPC 2.0 response
		"""
		try:
			# Forward request to ERPNext MCP Task API
			response = self.session.post(
				f"{self.base_url}/api/method/mcp_task.api.handle_mcp_request",
				json=request,
				headers={"Content-Type": "application/json"},
			)

			if response.status_code == 200:
				return response.json()
			else:
				return {
					"jsonrpc": "2.0",
					"id": request.get("id"),
					"error": {"code": -32603, "message": f"HTTP {response.status_code}: {response.text}"},
				}

		except Exception as e:
			return {
				"jsonrpc": "2.0",
				"id": request.get("id"),
				"error": {"code": -32603, "message": f"Bridge error: {str(e)}"},
			}

	def run_stdio(self):
		"""Run bridge in stdio mode for MCP clients."""
		try:
			while True:
				# Read request from stdin
				line = sys.stdin.readline()
				if not line:
					break

				try:
					request = json.loads(line.strip())
					response = self.handle_request(request)

					# Write response to stdout
					print(json.dumps(response), flush=True)

				except json.JSONDecodeError as e:
					error_response = {
						"jsonrpc": "2.0",
						"id": None,
						"error": {"code": -32700, "message": f"Parse error: {str(e)}"},
					}
					print(json.dumps(error_response), flush=True)

		except KeyboardInterrupt:
			pass
		except Exception as e:
			error_response = {
				"jsonrpc": "2.0",
				"id": None,
				"error": {"code": -32603, "message": f"Bridge error: {str(e)}"},
			}
			print(json.dumps(error_response), flush=True)


def main():
	"""Main entry point."""
	parser = argparse.ArgumentParser(description="MCP Bridge for ERPNext")
	parser.add_argument("--url", required=True, help="ERPNext base URL")
	parser.add_argument("--api-key", help="ERPNext API key")
	parser.add_argument("--api-secret", help="ERPNext API secret")
	parser.add_argument("--test", action="store_true", help="Run test commands")

	args = parser.parse_args()

	# Create bridge
	bridge = MCPBridge(args.url, args.api_key, args.api_secret)

	if args.test:
		# Run test commands
		test_requests = [
			{
				"jsonrpc": "2.0",
				"method": "initialize",
				"params": {"protocolVersion": "2024-11-05", "capabilities": {}},
				"id": 1,
			},
			{"jsonrpc": "2.0", "method": "tools/list", "params": {}, "id": 2},
		]

		for request in test_requests:
			print(f"Request: {json.dumps(request, indent=2)}")
			response = bridge.handle_request(request)
			print(f"Response: {json.dumps(response, indent=2)}")
			print("-" * 50)

	else:
		# Run in stdio mode
		bridge.run_stdio()


if __name__ == "__main__":
	main()
