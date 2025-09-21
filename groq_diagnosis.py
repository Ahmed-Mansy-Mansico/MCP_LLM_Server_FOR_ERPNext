"""
Simple test script to help diagnose Groq API 400 error.
Run this to check your setup step by step.
"""


def main():
    print("🔍 Groq API 400 Error Diagnosis")
    print("=" * 50)

    print("\n1. First, check your Groq API key:")
    print("   - Go to: https://console.groq.com/")
    print("   - Make sure your API key starts with 'gsk_'")
    print("   - Verify you have credits/quota available")

    print("\n2. Check ERPNext AI API Settings:")
    print("   - Go to ERPNext → Search 'AI API Settings'")
    print("   - Verify these settings:")
    print("     * Provider: 'Groq (Free)'")
    print("     * Model: 'llama-3.1-70b-versatile' or 'llama-3.1-8b-instant'")
    print("     * API Key: Your gsk_xxx key")
    print("     * Enabled: ✅ Checked")
    print("     * Max Tokens: 100-4000 (not more than 32768)")
    print("     * Temperature: 0.1-1.0")

    print("\n3. Test the debug endpoint:")
    print("   - Open browser")
    print("   - Go to: http://your-site/api/method/mcp_task.api.debug_groq_request")
    print("   - Check the response for specific error details")

    print("\n4. Common 400 error causes:")
    print("   ❌ Invalid model name")
    print("   ❌ Invalid API key format")
    print("   ❌ Empty or malformed messages")
    print("   ❌ Temperature outside 0.0-2.0 range")
    print("   ❌ Max tokens > 32768")
    print("   ❌ Quota exceeded")

    print("\n5. To fix, try:")
    print("   ✅ Use model: 'llama-3.1-70b-versatile'")
    print("   ✅ Set max_tokens: 1000")
    print("   ✅ Set temperature: 0.7")
    print("   ✅ Verify API key format: gsk_...")
    print("   ✅ Check Groq console for quota")


if __name__ == "__main__":
    main()
