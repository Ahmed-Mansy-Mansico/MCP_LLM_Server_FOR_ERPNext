#!/usr/bin/env python3
"""
Debug script to test Groq API directly.
Run this to identify the 400 error issue.
"""

import json
import requests


# Test basic Groq API call
def test_groq_api(api_key):
    """Test basic Groq API call with minimal payload."""

    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}

    # Start with minimal payload
    payload = {
        "model": "llama-3.1-70b-versatile",
        "messages": [{"role": "user", "content": "Hello, how are you?"}],
        "max_tokens": 100,
    }

    print("Testing Groq API with payload:")
    print(json.dumps(payload, indent=2))
    print()

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")

        if response.status_code == 200:
            print("✅ SUCCESS: Groq API is working!")
            return True
        else:
            print("❌ FAILED: Groq API returned error")
            return False

    except Exception as e:
        print(f"❌ EXCEPTION: {e}")
        return False


if __name__ == "__main__":
    # You need to set your Groq API key here for testing
    api_key = "YOUR_GROQ_API_KEY_HERE"  # Replace with actual key

    if api_key == "YOUR_GROQ_API_KEY_HERE":
        print("Please set your Groq API key in this script to test")
    else:
        test_groq_api(api_key)
