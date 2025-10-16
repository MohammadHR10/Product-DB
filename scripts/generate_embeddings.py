#!/usr/bin/env python3
"""
Generate embeddings for product catalog.
This script reads product data and generates embeddings for vector search.
"""

# Auto-install required packages
import importlib.util
import subprocess
import sys

def install_package(package):
    try:
        importlib.import_module(package)
        print(f"✓ Package '{package}' already installed")
    except ImportError:
        print(f"Installing required package: {package}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✓ Successfully installed '{package}'")

# Install required packages
print("Setting up required packages...")
install_package('numpy')
install_package('torch')
install_package('sentence_transformers')

import json
import numpy as np
import os
import sys
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

# Configure paths
BASE_DIR = Path("/Users/mohammad/Downloads/Product DB")
INPUT_FILE = BASE_DIR / "catalog_preview.jsonl"
OUTPUT_FILE = BASE_DIR / "embeddings.jsonl"

# Import sentence_transformers
from sentence_transformers import SentenceTransformer

def load_products(input_file: Path) -> List[Dict[str, Any]]:
    """Load products from JSONL file."""
    products = []
    with input_file.open('r', encoding='utf-8') as f:
        for line in f:
            products.append(json.loads(line))
    return products

def prepare_text_for_embedding(product: Dict[str, Any]) -> str:
    """Prepare product text for embedding generation."""
    # Start with the product name
    text_parts = [product['name']]
    
    # Add category if available
    if product.get('category'):
        text_parts.append(f"Category: {product['category']}")
    
    # Add material if available
    if product.get('material'):
        text_parts.append(f"Material: {product['material']}")
    
    # Add measure information if available
    if product.get('measure_mm') or product.get('measure_inch_str'):
        measure_parts = []
        if product.get('measure_mm'):
            measure_parts.append(f"{product['measure_mm']}mm")
        if product.get('measure_inch_str'):
            measure_parts.append(f"{product['measure_inch_str']}\"")
        text_parts.append(f"Measure: {' / '.join(measure_parts)}")
    
    # Add thread gender if available
    if product.get('thread_gender'):
        gender_map = {'M': 'Male', 'F': 'Female'}
        gender = gender_map.get(product['thread_gender'], product['thread_gender'])
        text_parts.append(f"Thread: {gender}")
    
    # Add angle if available
    if product.get('angle_deg'):
        text_parts.append(f"Angle: {product['angle_deg']} degrees")
    
    # Add any additional attributes from the attrs field
    attrs = product.get('attrs', {})
    if attrs and isinstance(attrs, dict):
        for key, value in attrs.items():
            text_parts.append(f"{key}: {value}")
    
    # Join all parts
    return " ".join(text_parts)

def generate_embeddings(products: List[Dict[str, Any]], model_name: str = 'paraphrase-multilingual-MiniLM-L12-v2') -> Dict[str, Dict[str, Any]]:
    """Generate embeddings for products using the specified model."""
    # Load model
    print(f"Loading model: {model_name}")
    model = SentenceTransformer(model_name)
    
    # Prepare texts for embedding
    print(f"Preparing text for {len(products)} products")
    texts = []
    for product in products:
        text = prepare_text_for_embedding(product)
        texts.append(text)
    
    # Generate embeddings
    print("Generating embeddings...")
    start_time = time.time()
    embeddings = model.encode(texts, show_progress_bar=True)
    end_time = time.time()
    print(f"Generated {len(embeddings)} embeddings in {end_time - start_time:.2f} seconds")
    
    # Map embeddings to products
    result = {}
    for i, product in enumerate(products):
        sku = product['sku']
        vector = embeddings[i].tolist()
        result[sku] = {
            'sku': sku,
            'model': model_name,
            'vec': vector,
            'dims': len(vector)
        }
    
    return result

def save_embeddings(embeddings: Dict[str, Dict[str, Any]], output_file: Path) -> None:
    """Save embeddings to a JSONL file."""
    with output_file.open('w', encoding='utf-8') as f:
        for embedding in embeddings.values():
            f.write(json.dumps(embedding) + '\n')

def main() -> None:
    """Main function."""
    if not INPUT_FILE.exists():
        print(f"Error: Input file {INPUT_FILE} not found.")
        return
    
    # Load products
    print(f"Loading products from {INPUT_FILE}")
    products = load_products(INPUT_FILE)
    print(f"Loaded {len(products)} products")
    
    # Generate embeddings
    embeddings = generate_embeddings(products)
    
    # Save embeddings
    print(f"Saving embeddings to {OUTPUT_FILE}")
    save_embeddings(embeddings, OUTPUT_FILE)
    print(f"Saved {len(embeddings)} embeddings")
    
    print("\nNext steps:")
    print("1. Import the embeddings to the database")
    print("2. Use the API to query products with vector similarity")

if __name__ == "__main__":
    main()