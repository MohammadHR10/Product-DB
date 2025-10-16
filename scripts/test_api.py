#!/usr/bin/env python3
"""
Test script for CASA ROM Product Database API
This script tests the main functionality of the API.
"""

import json
import requests
import sys
from pathlib import Path
import time
import uuid

# Base URL for API
API_URL = "http://localhost:5001/api"

def test_catalog_ingest():
    """Test catalog ingestion endpoint"""
    print("\n=== Testing catalog ingestion ===")
    
    # Load sample data from catalog_preview.jsonl
    base_dir = Path("/Users/mohammad/Downloads/Product DB")
    sample_path = base_dir / "catalog_preview.jsonl"
    
    if not sample_path.exists():
        print(f"Error: Sample catalog file not found at {sample_path}")
        print("Run ingest_excel.py first to generate the preview file.")
        return False
    
    # Load first 5 products
    rows = []
    with sample_path.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i >= 5:  # Just use first 5 products for testing
                break
            rows.append(json.loads(line))
    
    # Create request data
    data = {
        "batch_id": str(uuid.uuid4()),
        "rows": rows
    }
    
    # Send request
    try:
        response = requests.post(f"{API_URL}/catalog/ingest", json=data)
        response.raise_for_status()
        result = response.json()
        print(f"Success! Ingested {result['processed_count']} products with batch ID: {result['batch_id']}")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_catalog_search():
    """Test catalog search endpoint"""
    print("\n=== Testing catalog search ===")
    
    # Create search request
    data = {
        "query_text": "abrazadera pvc",
        "filters": {
            "category": "FIXTURES"
        },
        "k": 5
    }
    
    # Send request
    try:
        response = requests.post(f"{API_URL}/catalog/search", json=data)
        response.raise_for_status()
        result = response.json()
        print(f"Found {result['count']} results")
        for i, product in enumerate(result['results']):
            print(f"{i+1}. {product['sku']}: {product['name']} (Score: {product.get('hybrid_score', product.get('score', 0)):.4f})")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_order_parsing():
    """Test order parsing endpoint"""
    print("\n=== Testing order parsing ===")
    
    # Create order text
    order_text = """
    5 tubos PVC 3/4 pulgada
    Codo de 90 grados 1 pulgada termofusion
    2 tee PVC 1/2 pulgada
    Válvula macho 3/4 bronce
    10 abrazaderas para caño 1 pulgada
    """
    
    # Create request data
    data = {
        "order_text": order_text
    }
    
    # Send request
    try:
        response = requests.post(f"{API_URL}/orders/parse", json=data)
        response.raise_for_status()
        result = response.json()
        print(f"Parsed {result['count']} lines")
        for i, line in enumerate(result['lines']):
            print(f"\nLine {i+1}: {line['original_text']}")
            print(f"  Product: {line['product']}")
            print(f"  Measure: {line['measure_mm']}mm / {line['measure_inch_str']}")
            print(f"  Material: {line['material']}")
            print(f"  Thread gender: {line['thread_gender']}")
            print(f"  Angle: {line['angle_deg']}")
            print(f"  Quantity: {line['quantity']}")
            
            if 'disambiguation_questions' in line:
                print("\n  Missing attributes - disambiguation questions:")
                for q in line['disambiguation_questions']:
                    print(f"    - {q['question']}")
                    print(f"      Options: {', '.join(q['options'])}")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_quote_creation():
    """Test quote creation endpoint"""
    print("\n=== Testing quote creation ===")
    
    # Create request data
    data = {
        "customer_ref": "test-customer-123",
        "lines": [
            {
                "sku": "AB1",
                "qty": 5
            },
            {
                "sku": "MO2",
                "qty": 10
            }
        ]
    }
    
    # Send request
    try:
        response = requests.post(f"{API_URL}/quotes", json=data)
        response.raise_for_status()
        result = response.json()
        print(f"Created quote with ID: {result['quote_id']}")
        print(f"Customer: {result['customer_ref']}")
        print(f"List total: ${result['list_total']}")
        print(f"Bank transfer total: ${result['transfer_total']}")
        print(f"Installments total: ${result['installments_total']}")
        print(f"Valid until: {result['valid_until']}")
        print("\nLines:")
        for line in json.loads(result['lines']):
            print(f"  - {line['qty']} x {line['name']} (${line['unit_price']} each) = ${line['line_total']}")
        
        # Store quote_id for status test
        quote_id = result['quote_id']
        return quote_id
    except Exception as e:
        print(f"Error: {e}")
        return None

def test_quote_status_update(quote_id):
    """Test quote status update endpoint"""
    if not quote_id:
        print("\n=== Skipping quote status test (no quote_id) ===")
        return False
    
    print(f"\n=== Testing quote status update for {quote_id} ===")
    
    # Create request data
    data = {
        "status": "CONFIRMED"
    }
    
    # Send request
    try:
        response = requests.post(f"{API_URL}/quotes/{quote_id}/status", json=data)
        response.raise_for_status()
        result = response.json()
        print(f"Updated quote status to: {result['status']}")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    """Run all tests"""
    print("=== CASA ROM API Test ===")
    
    # Check if API is running
    try:
        requests.get(f"{API_URL}/catalog/search")
    except requests.ConnectionError:
        print(f"Error: API not running at {API_URL}")
        print("Start the API server with: python api/app.py")
        return
    
    # Run tests
    ingest_ok = test_catalog_ingest()
    if ingest_ok:
        # Wait a moment for database to update
        time.sleep(1)
        search_ok = test_catalog_search()
    else:
        search_ok = False
    
    parse_ok = test_order_parsing()
    quote_id = test_quote_creation()
    if quote_id:
        status_ok = test_quote_status_update(quote_id)
    else:
        status_ok = False
    
    # Report results
    print("\n=== Test Results ===")
    print(f"Catalog ingestion: {'✅ PASS' if ingest_ok else '❌ FAIL'}")
    print(f"Catalog search: {'✅ PASS' if search_ok else '❌ FAIL'}")
    print(f"Order parsing: {'✅ PASS' if parse_ok else '❌ FAIL'}")
    print(f"Quote creation: {'✅ PASS' if quote_id else '❌ FAIL'}")
    print(f"Quote status update: {'✅ PASS' if status_ok else '❌ FAIL'}")

if __name__ == "__main__":
    main()