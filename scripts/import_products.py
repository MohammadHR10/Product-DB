#!/usr/bin/env python3
import json
import mysql.connector
import os

def main():
    print("Importing products into database...")
    
    # Connect to the database
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="product_db"
        )
        cursor = conn.cursor()
        print("Connected to database")
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        return
    
    # Load products from the catalog preview
    catalog_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'catalog_preview.jsonl')
    print(f"Loading products from {catalog_path}")
    
    products = []
    with open(catalog_path, 'r') as f:
        for line in f:
            try:
                product = json.loads(line)
                # Skip invalid products
                if product['sku'] == 'nan' or not product['sku']:
                    continue
                # Convert None or NaN values to appropriate defaults
                if not product.get('unit_price') or str(product.get('unit_price')).lower() == 'nan':
                    product['unit_price'] = 0.0
                products.append(product)
            except json.JSONDecodeError:
                continue
    
    print(f"Loaded {len(products)} valid products")
    
    # Import products into database
    insert_query = """
    INSERT INTO products (
        sku, name, brand, category, material, measure_mm, 
        measure_inch_str, thread_gender, angle_deg, unit_price, searchable_text, attrs
    ) VALUES (
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
    ) ON DUPLICATE KEY UPDATE
        name = VALUES(name),
        brand = VALUES(brand),
        category = VALUES(category),
        material = VALUES(material),
        measure_mm = VALUES(measure_mm),
        measure_inch_str = VALUES(measure_inch_str),
        thread_gender = VALUES(thread_gender),
        angle_deg = VALUES(angle_deg),
        unit_price = VALUES(unit_price),
        searchable_text = VALUES(searchable_text),
        attrs = VALUES(attrs)
    """
    
    count = 0
    for product in products:
        try:
            cursor.execute(insert_query, (
                product['sku'],
                product['name'],
                product['brand'],
                product['category'],
                product['material'],
                product['measure_mm'],
                product['measure_inch_str'],
                product['thread_gender'],
                product['angle_deg'],
                product['unit_price'],
                product['searchable_text'],
                json.dumps(product['attrs'])
            ))
            count += 1
            if count % 1000 == 0:
                print(f"Imported {count} products")
                conn.commit()
        except mysql.connector.Error as err:
            print(f"Error importing product {product['sku']}: {err}")
    
    # Commit remaining changes
    conn.commit()
    print(f"Successfully imported {count} products into the database")
    
    # Close the connection
    cursor.close()
    conn.close()

if __name__ == "__main__":
    main()
