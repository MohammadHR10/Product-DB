#!/usr/bin/env python3
"""
Simplified API for CASA ROM Product Database
"""

import os
import json
import numpy as np
from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Database configuration
def get_db_config():
    """Get database configuration"""
    # In production, load this from env vars or config file
    return {
        "host": "localhost",
        "user": "root",
        "password": "",
        "database": "product_db",
    }

def run_query(query, params=None, fetch_one=False, as_dict=True):
    """Run a SQL query and return results"""
    config = get_db_config()
    conn = None
    cursor = None
    try:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor(dictionary=as_dict)
        cursor.execute(query, params)
        
        if query.strip().upper().startswith("SELECT"):
            if fetch_one:
                result = cursor.fetchone()
            else:
                result = cursor.fetchall()
        else:
            conn.commit()
            result = {"affected_rows": cursor.rowcount}
        
        return result
    except Exception as e:
        print(f"Database error: {e}")
        return {"error": str(e)}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@app.route('/')
def home():
    """API home page"""
    return jsonify({
        "api": "CASA ROM Product Database API",
        "version": "1.0.0",
        "endpoints": [
            "/api/catalog/products",
            "/api/catalog/product/<sku>",
        ]
    })

@app.route('/api/catalog/products')
def get_products():
    """Get all products"""
    query = """
    SELECT sku, name, category, material, measure_mm, unit_price
    FROM products
    LIMIT 100
    """
    
    results = run_query(query)
    return jsonify({"results": results, "count": len(results)})

@app.route('/api/catalog/product/<sku>')
def get_product(sku):
    """Get a product by SKU"""
    query = """
    SELECT * FROM products WHERE sku = %s
    """
    
    result = run_query(query, (sku,), fetch_one=True)
    if not result:
        return jsonify({"error": "Product not found"}), 404
    
    return jsonify(result)

@app.route('/api/catalog/search', methods=['GET'])
def search_products():
    """Search products by name or category"""
    search_term = request.args.get('q', '')
    
    if not search_term:
        return jsonify({"error": "No search term provided"}), 400
    
    query = """
    SELECT sku, name, category, material, measure_mm, unit_price
    FROM products
    WHERE MATCH(searchable_text) AGAINST(%s IN NATURAL LANGUAGE MODE)
    LIMIT 20
    """
    
    results = run_query(query, (search_term,))
    return jsonify({"results": results, "count": len(results)})

@app.route('/api/system/status')
def system_status():
    """Check system status"""
    # Check database connection
    try:
        conn = mysql.connector.connect(**get_db_config())
        conn.close()
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    # Count products
    product_count = run_query("SELECT COUNT(*) as count FROM products", fetch_one=True)
    
    # Count embeddings
    embedding_count = run_query("SELECT COUNT(*) as count FROM embeddings", fetch_one=True)
    
    return jsonify({
        "status": "ok",
        "database": db_status,
        "product_count": product_count.get("count", 0) if product_count else 0,
        "embedding_count": embedding_count.get("count", 0) if embedding_count else 0,
        "timestamp": os.popen("date").read().strip()
    })

def main():
    # Set host and port
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5001))  # Changed port to 5001
    
    # Run app
    app.run(host=host, port=port, debug=True)

if __name__ == "__main__":
    main()
