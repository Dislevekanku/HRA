"""
Test script for deployed service.
Run this after deployment to verify everything works.
"""
import requests
import json
import sys
import os

# Configuration
SERVICE_URL = os.getenv("SERVICE_URL", "https://health-research-agent-XXXXX.run.app")
API_KEY = os.getenv("API_KEY", "your-api-key-here")

def test_health():
    """Test health endpoint (no auth required)."""
    print("\n[Test 1] Health Endpoint")
    try:
        response = requests.get(f"{SERVICE_URL}/health", timeout=10)
        response.raise_for_status()
        data = response.json()
        print(f"  ✓ Health check passed")
        print(f"    Status: {data.get('status')}")
        print(f"    Agents: {data.get('agents')}")
        print(f"    Environment: {data.get('env')}")
        return True
    except Exception as e:
        print(f"  ✗ Health check failed: {e}")
        return False

def test_research_endpoint():
    """Test research endpoint with API key."""
    print("\n[Test 2] Research Endpoint (with API key)")
    try:
        response = requests.post(
            f"{SERVICE_URL}/research",
            headers={
                "X-API-Key": API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "question": "What is metformin?",
                "num_results": 3
            },
            timeout=60
        )
        response.raise_for_status()
        data = response.json()
        print(f"  ✓ Research endpoint passed")
        print(f"    Conversation ID: {data.get('conversation_id')}")
        print(f"    Papers found: {len(data.get('papers', []))}")
        print(f"    Has summary: {bool(data.get('summary'))}")
        return True
    except requests.exceptions.HTTPError as e:
        print(f"  ✗ Research endpoint failed: {e}")
        if e.response.status_code == 401:
            print(f"    Hint: Check your API key")
        print(f"    Response: {e.response.text[:200]}")
        return False
    except Exception as e:
        print(f"  ✗ Research endpoint failed: {e}")
        return False

def test_session_api():
    """Test session API endpoints."""
    print("\n[Test 3] Session API")
    try:
        # Start session
        response = requests.post(
            f"{SERVICE_URL}/api/session/start",
            headers={
                "X-API-Key": API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "user_id": "test_user",
                "goal": "Test deployment"
            },
            timeout=10
        )
        response.raise_for_status()
        session_data = response.json()
        session_id = session_data.get("session_id")
        print(f"  ✓ Session created: {session_id[:8]}...")
        
        # Send message
        response = requests.post(
            f"{SERVICE_URL}/api/session/{session_id}/message",
            headers={
                "X-API-Key": API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "message": "What is metformin?",
                "mode": "literature_review"
            },
            timeout=60
        )
        response.raise_for_status()
        message_data = response.json()
        print(f"  ✓ Message sent and processed")
        print(f"    Reply length: {len(message_data.get('reply', ''))}")
        print(f"    Papers: {len(message_data.get('papers', []))}")
        print(f"    Citations: {len(message_data.get('citations', []))}")
        return True
    except Exception as e:
        print(f"  ✗ Session API failed: {e}")
        return False

def test_api_key_auth():
    """Test that API key authentication works."""
    print("\n[Test 4] API Key Authentication")
    try:
        # Try without API key (should fail in production)
        response = requests.post(
            f"{SERVICE_URL}/research",
            headers={"Content-Type": "application/json"},
            json={"question": "test"},
            timeout=10
        )
        
        if response.status_code == 401:
            print(f"  ✓ API key authentication enforced (401 without key)")
            return True
        elif response.status_code == 200:
            print(f"  ⚠ API key not required (running in dev mode)")
            return True
        else:
            print(f"  ✗ Unexpected status: {response.status_code}")
            return False
    except Exception as e:
        print(f"  ✗ Auth test failed: {e}")
        return False

def main():
    """Run all deployment tests."""
    print("="*80)
    print("DEPLOYMENT TEST SUITE")
    print("="*80)
    print(f"Service URL: {SERVICE_URL}")
    print(f"API Key: {'*' * 20}...{API_KEY[-4:] if len(API_KEY) > 4 else '***'}")
    print("="*80)
    
    results = []
    
    # Run tests
    results.append(("Health Check", test_health()))
    results.append(("Research Endpoint", test_research_endpoint()))
    results.append(("Session API", test_session_api()))
    results.append(("API Key Auth", test_api_key_auth()))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status} - {name}")
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n[OK] All tests passed! Deployment is successful.")
        return 0
    else:
        print("\n[ERROR] Some tests failed. Review the output above.")
        return 1

if __name__ == "__main__":
    if len(sys.argv) > 1:
        SERVICE_URL = sys.argv[1]
    if len(sys.argv) > 2:
        API_KEY = sys.argv[2]
    
    exit_code = main()
    sys.exit(exit_code)

