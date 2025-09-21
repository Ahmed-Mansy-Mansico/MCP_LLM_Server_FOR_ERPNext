"""
Quick script to test the debug endpoint for Groq API issues.
"""

import requests
import json


def test_debug_endpoint():
    """Test the debug endpoint."""

    # Replace with your actual site URL
    base_url = "http://emam.local:8000"  # Adjust port/domain as needed

    url = f"{base_url}/api/method/mcp_task.api.debug_groq_request"

    try:
        response = requests.get(url, timeout=30)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")

        if response.status_code == 200:
            data = response.json()
            print("\n=== DEBUG RESULTS ===")
            print(json.dumps(data, indent=2))

    except Exception as e:
        print(f"Error calling debug endpoint: {e}")


if __name__ == "__main__":
    test_debug_endpoint()
