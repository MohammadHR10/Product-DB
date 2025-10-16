#!/usr/bin/env python3
"""
Load embeddings into database
This script loads embeddings from a JSONL file into the database.
"""

import json
import base64
import sys
import mysql.connector
from pathlib import Path
from typing import List, Dict, Any

# Configure paths
BASE_DIR = Path("/Users/mohammad/Downloads/Product DB")
INPUT_FILE = BASE_DIR / "embeddings.jsonl"

def get_db_config() -> Dict[str, Any]:
    """Get database configuration"""
    # In production, load this from env vars or config file
    return {
        "host": "localhost",
        "user": "root",
        "password": "",
        "database": "product_db",
    }

def load_embeddings(input_file: Path) -> List[Dict[str, Any]]:
    """Load embeddings from JSONL file."""
    embeddings = []
    with input_file.open('r', encoding='utf-8') as f:
        for line in f:
            embeddings.append(json.loads(line))
    return embeddings

def insert_embedding(conn, embedding: Dict[str, Any]) -> None:
    """Insert embedding into database."""
    cursor = conn.cursor()
    
    # Convert vector to binary blob
    vec_json = json.dumps(embedding['vec'])
    vec_binary = vec_json.encode('utf-8')
    
    # Prepare statement
    sql = """
    INSERT INTO embeddings (sku, model, vec, dims)
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
    model = VALUES(model),
    vec = VALUES(vec),
    dims = VALUES(dims)
    """
    
    # Execute statement
    cursor.execute(sql, (
        embedding['sku'],
        embedding['model'],
        vec_binary,
        embedding['dims']
    ))
    
    cursor.close()

def main() -> None:
    """Main function."""
    if not INPUT_FILE.exists():
        print(f"Error: Input file {INPUT_FILE} not found.")
        return
    
    # Load embeddings
    print(f"Loading embeddings from {INPUT_FILE}")
    embeddings = load_embeddings(INPUT_FILE)
    print(f"Loaded {len(embeddings)} embeddings")
    
    # Connect to database
    db_config = get_db_config()
    try:
        conn = mysql.connector.connect(**db_config)
    except mysql.connector.Error as err:
        print(f"Error: Could not connect to database: {err}")
        return
    
    # Insert embeddings
    print("Inserting embeddings into database...")
    try:
        conn.start_transaction()
        for i, embedding in enumerate(embeddings):
            insert_embedding(conn, embedding)
            if i > 0 and i % 100 == 0:
                print(f"Inserted {i} embeddings...")
        conn.commit()
        print(f"Successfully inserted {len(embeddings)} embeddings")
    except Exception as e:
        conn.rollback()
        print(f"Error: Failed to insert embeddings: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()