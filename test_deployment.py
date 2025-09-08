#!/usr/bin/env python3
"""
Post-deployment test script for FastAPI MCP Bridge on Render
Run this after deploying to verify everything works correctly
"""
import requests
import sys
import json

def test_deployed_bridge(base_url, api_key, team_id):
    """Test the deployed bridge functionality"""
    
    print(f"🧪 Testing deployed bridge at: {base_url}")
    print("=" * 60)
    
    headers = {
        "X-ClickUp-API-Key": api_key,
        "X-ClickUp-Team-ID": team_id,
        "Content-Type": "application/json"
    }
    
    tests_passed = 0
    total_tests = 3
    
    # Test 1: Health Check
    print("\n1. 🏥 Health Check...")
    try:
        response = requests.get(f"{base_url}/health", timeout=30)
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'healthy':
                print("   ✅ Health check passed")
                tests_passed += 1
            else:
                print(f"   ❌ Unhealthy status: {data}")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Health check error: {e}")
    
    # Test 2: Tools Authentication
    print("\n2. 🔧 Tools with Authentication...")
    try:
        response = requests.get(f"{base_url}/tools-with-auth", headers=headers, timeout=60)
        if response.status_code == 200:
            data = response.json()
            tools_count = len(data.get('tools', []))
            if tools_count > 0:
                print(f"   ✅ Got {tools_count} tools")
                tests_passed += 1
            else:
                print("   ❌ No tools returned")
        else:
            print(f"   ❌ Tools request failed: {response.status_code}")
            print(f"      Response: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Tools request error: {e}")
    
    # Test 3: Simple Query
    print("\n3. 📝 Simple Query Test...")
    try:
        query_data = {"query": "Get my workspace hierarchy"}
        response = requests.post(
            f"{base_url}/query-with-auth",
            headers=headers,
            json=query_data,
            timeout=120
        )
        if response.status_code == 200:
            data = response.json()
            if 'messages' in data and len(data['messages']) > 0:
                print("   ✅ Query executed successfully")
                tests_passed += 1
            else:
                print("   ⚠️  Query responded but no messages")
        else:
            print(f"   ❌ Query failed: {response.status_code}")
            print(f"      Response: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Query error: {e}")
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 POST-DEPLOYMENT TEST SUMMARY")
    print("=" * 60)
    
    success_rate = (tests_passed / total_tests) * 100
    
    if tests_passed == total_tests:
        print("🎉 ALL TESTS PASSED!")
        print("   Your deployment is working perfectly!")
    elif tests_passed > 0:
        print(f"⚠️  PARTIAL SUCCESS ({tests_passed}/{total_tests} tests passed)")
        print("   Some functionality may need attention.")
    else:
        print("❌ ALL TESTS FAILED")
        print("   Please check your deployment configuration.")
    
    print(f"\nSuccess Rate: {success_rate:.1f}%")
    
    if tests_passed < total_tests:
        print("\n🔧 Troubleshooting Tips:")
        print("   1. Check environment variables in Render dashboard")
        print("   2. Verify ClickUp API key and Team ID are correct")
        print("   3. Check deployment logs in Render dashboard")
        print("   4. Ensure ClickUp MCP server is accessible")
    
    return tests_passed == total_tests

def main():
    """Main function"""
    if len(sys.argv) != 4:
        print("Usage: python test_deployment.py <BASE_URL> <API_KEY> <TEAM_ID>")
        print()
        print("Example:")
        print("  python test_deployment.py https://your-app.onrender.com pk_your_api_key your_team_id")
        sys.exit(1)
    
    base_url = sys.argv[1].rstrip('/')
    api_key = sys.argv[2]
    team_id = sys.argv[3]
    
    success = test_deployed_bridge(base_url, api_key, team_id)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
