#!/usr/bin/env python3
"""
Test script to verify the chat bubble functionality
"""

import requests
import json

def test_api_connection():
    """Test if the API is responding"""
    try:
        response = requests.get('http://localhost:5001/api/health')
        if response.status_code == 200:
            print("✅ API Health Check: OK")
            return True
        else:
            print(f"❌ API Health Check: Failed with status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ API Health Check: Connection refused")
        return False

def test_product_search():
    """Test product search functionality"""
    try:
        response = requests.post('http://localhost:5001/api/catalog/search', 
                               json={'query_text': 'tubo pvc', 'k': 5})
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Product Search: Found {data['count']} products")
            if data['results']:
                print(f"   Sample result: {data['results'][0]['name']}")
            return True
        else:
            print(f"❌ Product Search: Failed with status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Product Search: Connection refused")
        return False
    except Exception as e:
        print(f"❌ Product Search: Error {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing CASA ROM Chat Bubble API Integration")
    print("=" * 50)
    
    # Test API connection
    api_ok = test_api_connection()
    
    # Test product search
    search_ok = test_product_search()
    
    print("\n" + "=" * 50)
    if api_ok and search_ok:
        print("🎉 All tests passed! Chat bubble should work correctly.")
        print("\n📱 Access the chat application at: http://localhost:3000")
        print("🔍 Try searching for: 'tubo pvc', 'valvula esferica', 'codo 90'")
    else:
        print("❌ Some tests failed. Check the API server.")

if __name__ == "__main__":
    main()