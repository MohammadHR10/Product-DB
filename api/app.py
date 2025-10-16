#!/usr/bin/env python3
"""
API for CASA ROM Product Database
This module provides a REST API for the product database.
"""

import os
import sys
import json
import uuid
import time
from typing import Dict, Any, List, Optional, Tuple
import mysql.connector
from mysql.connector.cursor import MySQLCursor
import numpy as np
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from flask_cors import CORS

# Add scripts directory to path
import sys
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR / "scripts"))

# Import local modules
from order_parser import OrderParser

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Database configuration
def get_db_config() -> Dict[str, Any]:
    """Get database configuration"""
    # In production, load this from env vars or config file
    return {
        "host": "localhost",
        "user": "root",
        "password": "",
        "database": "product_db",
    }

class DatabaseConnection:
    """Database connection context manager"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.conn = None
    
    def __enter__(self):
        self.conn = mysql.connector.connect(**self.config)
        return self.conn
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.conn:
            self.conn.close()

def execute_procedure(procedure_name: str, args: tuple = None, as_dict: bool = True) -> List[Dict[str, Any]]:
    """Execute a stored procedure and return results"""
    db_config = get_db_config()
    with DatabaseConnection(db_config) as conn:
        cursor = conn.cursor(dictionary=as_dict)
        
        if args:
            cursor.callproc(procedure_name, args)
        else:
            cursor.callproc(procedure_name)
        
        # Get all result sets
        results = []
        for result in cursor.stored_results():
            results.extend(result.fetchall())
        
        cursor.close()
        return results

def vector_similarity(vec1: List[float], vec2: List[float]) -> float:
    """Calculate cosine similarity between two vectors"""
    if not vec1 or not vec2 or len(vec1) != len(vec2):
        return 0.0
    
    # Convert to numpy arrays
    v1 = np.array(vec1)
    v2 = np.array(vec2)
    
    # Calculate cosine similarity
    dot_product = np.dot(v1, v2)
    norm_v1 = np.linalg.norm(v1)
    norm_v2 = np.linalg.norm(v2)
    
    if norm_v1 == 0 or norm_v2 == 0:
        return 0.0
    
    return dot_product / (norm_v1 * norm_v2)

def get_embedding_from_db(sku: str, model: str = 'paraphrase-multilingual-MiniLM-L12-v2') -> Optional[List[float]]:
    """Get embedding vector for a product from database"""
    db_config = get_db_config()
    with DatabaseConnection(db_config) as conn:
        cursor = conn.cursor(dictionary=True)
        
        query = """
        SELECT vec FROM embeddings
        WHERE sku = %s AND model = %s
        """
        
        cursor.execute(query, (sku, model))
        result = cursor.fetchone()
        
        cursor.close()
        
        if result and 'vec' in result:
            # Decode binary vector to numpy array
            vec_binary = result['vec']
            vec_np = np.frombuffer(vec_binary, dtype=np.float32)
            return vec_np.tolist()
        
        return None

def load_all_embeddings(model: str = 'paraphrase-multilingual-MiniLM-L12-v2') -> Dict[str, List[float]]:
    """Load all embeddings for a model from database"""
    db_config = get_db_config()
    with DatabaseConnection(db_config) as conn:
        cursor = conn.cursor(dictionary=True)
        
        query = """
        SELECT sku, vec FROM embeddings
        WHERE model = %s
        """
        
        cursor.execute(query, (model,))
        results = cursor.fetchall()
        
        cursor.close()
        
        embeddings = {}
        for result in results:
            if 'sku' in result and 'vec' in result:
                # Decode binary vector to numpy array
                vec_binary = result['vec']
                vec_np = np.frombuffer(vec_binary, dtype=np.float32)
                embeddings[result['sku']] = vec_np.tolist()
        
        return embeddings

@app.route('/api/catalog/search', methods=['POST'])
def catalog_search():
    """Search the product catalog"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON data provided"}), 400
    
    query_text = data.get('query_text', '')
    filters = data.get('filters', {})
    k = data.get('k', 20)  # Number of results
    page = data.get('page', 1)
    page_size = data.get('page_size', 20)
    
    # Build filter arguments for stored procedure
    category_filter = filters.get('category')
    material_filter = filters.get('material')
    brand_filter = filters.get('brand')
    
    # Call the stored procedure for fulltext search
    fulltext_results = execute_procedure('sp_catalog_search', (
        query_text, category_filter, material_filter, brand_filter, k
    ))
    
    if not fulltext_results:
        return jsonify({"results": [], "count": 0, "page": page, "page_size": page_size})
    
    # Format results for API response
    results = []
    for row in fulltext_results:
        result = dict(row)
        
        # Convert Decimal values to float for JSON serialization
        for key, value in result.items():
            if hasattr(value, '__class__') and 'Decimal' in str(value.__class__):
                result[key] = float(value)
        
        # Add hybrid score (for now, just use search score)
        result['hybrid_score'] = result.get('search_score', 0)
        result['vector_score'] = 0  # Placeholder for vector search
        results.append(result)
    
    return jsonify({
        "results": results,
        "count": len(results),
        "page": page,
        "page_size": page_size
    })

@app.route('/api/catalog/ingest', methods=['POST'])
def catalog_ingest():
    """Ingest catalog data"""
    data = request.json
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    batch_id = data.get('batch_id', str(uuid.uuid4()))
    rows = data.get('rows', [])
    
    if not rows:
        return jsonify({"error": "No rows provided"}), 400
    
    # Call stored procedure
    result = execute_procedure('sp_catalog_ingest_snapshot', (batch_id, json.dumps(rows)))
    
    return jsonify(result[0] if result else {"error": "No result"})

@app.route('/api/orders/parse', methods=['POST'])
def parse_order():
    """Parse order text into structured lines"""
    data = request.json
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    order_text = data.get('order_text', '')
    if not order_text:
        return jsonify({"error": "No order text provided"}), 400
    
    # Initialize parser
    parser = OrderParser()
    
    # Parse order text
    lines = parser.parse_order(order_text)
    
    return jsonify({"lines": lines, "count": len(lines)})

@app.route('/api/quotes', methods=['POST'])
def create_quote():
    """Create a new quote"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON data provided"}), 400
    
    # Generate quote ID
    quote_id = str(uuid.uuid4())
    
    # Extract customer data
    customer_name = data.get('customer_name')
    customer_contact = data.get('customer_contact')
    notes = data.get('notes', '')
    
    # Create quote using stored procedure
    result = execute_procedure('sp_quote_create', (
        customer_name, customer_contact, notes, quote_id
    ))
    
    if result:
        return jsonify(result[0]), 201
    else:
        return jsonify({"error": "Failed to create quote"}), 500

@app.route('/api/quotes/<quote_id>', methods=['GET'])
def get_quote(quote_id):
    """Get a quote by ID"""
    result = execute_procedure('sp_quote_get', (quote_id,))
    if not result:
        return jsonify({"error": "Quote not found"}), 404
    
    return jsonify(result[0])

@app.route('/api/quotes/<quote_id>/status', methods=['PUT'])
def set_quote_status(quote_id):
    """Set quote status"""
    data = request.json
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    new_status = data.get('status')
    if not new_status:
        return jsonify({"error": "No status provided"}), 400
    
    # Validate status
    valid_statuses = ['ACTIVE', 'EXPIRED', 'CONFIRMED', 'CANCELLED']
    if new_status not in valid_statuses:
        return jsonify({"error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"}), 400
    
    # Call stored procedure
    result = execute_procedure('sp_quote_set_status', (quote_id, new_status))
    
    if not result:
        return jsonify({"error": "Quote not found"}), 404
    
    return jsonify(result[0])

@app.route('/api/quotes', methods=['GET'])
def get_quotes():
    """Get all quotes"""
    with DatabaseConnection(get_db_config()) as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM quotes ORDER BY created_at DESC")
        quotes = cursor.fetchall()
        return jsonify(quotes)

@app.route('/api/quotes/<quote_id>', methods=['PUT'])
def update_quote(quote_id):
    """Update a quote"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON data provided"}), 400
    
    with DatabaseConnection(get_db_config()) as conn:
        cursor = conn.cursor(dictionary=True)
        
        # Build update query dynamically
        updates = []
        params = []
        
        if 'customer_name' in data:
            updates.append("customer_name = %s")
            params.append(data['customer_name'])
        if 'customer_contact' in data:
            updates.append("customer_contact = %s")
            params.append(data['customer_contact'])
        if 'notes' in data:
            updates.append("notes = %s")
            params.append(data['notes'])
        
        if updates:
            params.append(quote_id)
            query = f"UPDATE quotes SET {', '.join(updates)} WHERE quote_id = %s"
            cursor.execute(query, params)
            conn.commit()
        
        # Return updated quote
        cursor.execute("SELECT * FROM quotes WHERE quote_id = %s", (quote_id,))
        result = cursor.fetchone()
        
        if result:
            return jsonify(result)
        else:
            return jsonify({"error": "Quote not found"}), 404

@app.route('/api/quotes/<quote_id>/lines', methods=['GET'])
def get_quote_lines(quote_id):
    """Get all lines for a quote"""
    with DatabaseConnection(get_db_config()) as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM quote_lines WHERE quote_id = %s ORDER BY line_id", (quote_id,))
        lines = cursor.fetchall()
        return jsonify(lines)

@app.route('/api/quotes/<quote_id>/lines', methods=['POST'])
def add_quote_line(quote_id):
    """Add a line to a quote"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON data provided"}), 400
    
    sku = data.get('sku')
    quantity = data.get('quantity', 1)
    unit_price = data.get('unit_price')
    
    if not sku:
        return jsonify({"error": "SKU is required"}), 400
    
    # If unit_price not provided, get it from products table
    if unit_price is None:
        with DatabaseConnection(get_db_config()) as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT unit_price FROM products WHERE sku = %s", (sku,))
            product = cursor.fetchone()
            if product:
                unit_price = float(product['unit_price'])
            else:
                return jsonify({"error": "Product not found"}), 404
    
    # Add line using stored procedure
    result = execute_procedure('sp_quote_add_line', (quote_id, sku, quantity, unit_price))
    
    if result:
        return jsonify(result[0]), 201
    else:
        return jsonify({"error": "Failed to add line to quote"}), 500

@app.route('/api/quotes/<quote_id>/lines/<int:line_id>', methods=['PUT'])
def update_quote_line(quote_id, line_id):
    """Update a quote line"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON data provided"}), 400
    
    with DatabaseConnection(get_db_config()) as conn:
        cursor = conn.cursor(dictionary=True)
        
        # Build update query
        updates = []
        params = []
        
        if 'quantity' in data:
            updates.append("quantity = %s")
            params.append(data['quantity'])
        if 'discount_pct' in data:
            updates.append("discount_pct = %s")
            params.append(data['discount_pct'])
        
        if updates:
            params.extend([quote_id, line_id])
            query = f"UPDATE quote_lines SET {', '.join(updates)} WHERE quote_id = %s AND line_id = %s"
            cursor.execute(query, params)
            conn.commit()
        
        # Return updated line
        cursor.execute("SELECT * FROM quote_lines WHERE quote_id = %s AND line_id = %s", (quote_id, line_id))
        result = cursor.fetchone()
        
        if result:
            return jsonify(result)
        else:
            return jsonify({"error": "Quote line not found"}), 404

@app.route('/api/quotes/<quote_id>/lines/<int:line_id>', methods=['DELETE'])
def delete_quote_line(quote_id, line_id):
    """Delete a quote line"""
    with DatabaseConnection(get_db_config()) as conn:
        cursor = conn.cursor(dictionary=True)
        
        # Check if line exists
        cursor.execute("SELECT * FROM quote_lines WHERE quote_id = %s AND line_id = %s", (quote_id, line_id))
        if not cursor.fetchone():
            return jsonify({"error": "Quote line not found"}), 404
        
        # Delete line
        cursor.execute("DELETE FROM quote_lines WHERE quote_id = %s AND line_id = %s", (quote_id, line_id))
        conn.commit()
        
        return jsonify({"message": "Quote line deleted successfully"})

@app.route('/', methods=['GET'])
def home():
    """API home page"""
    return jsonify({
        "api": "CASA ROM Product Database API",
        "version": "1.0",
        "status": "running",
        "endpoints": {
            "catalog_search": "/api/catalog/search",
            "catalog_ingest": "/api/catalog/ingest", 
            "orders_parse": "/api/orders/parse",
            "quotes": "/api/quotes"
        }
    })

def main():
    # Set host and port
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5001))  # Changed to 5001 to avoid conflicts
    
    # Run app with debug=False for background operation
    debug_mode = os.environ.get('DEBUG', 'false').lower() == 'true'
    app.run(host=host, port=port, debug=debug_mode)

if __name__ == "__main__":
    main()