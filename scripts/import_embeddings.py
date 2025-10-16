#!/usr/bin/env python3
import json
import mysql.connector
import numpy as np
import os
import base64

def main():
    print("Importing embeddings into database...")
    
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
    
    # Load embeddings
    embeddings_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'embeddings.jsonl')
    print(f"Loading embeddings from {embeddings_path}")
    
    embeddings = []
    with open(embeddings_path, 'r') as f:
        for line in f:
            try:
                embedding = json.loads(line)
                if embedding['sku'] != 'nan' and embedding.get('vec'):
                    embeddings.append(embedding)
            except json.JSONDecodeError:
                continue
            except KeyError:
                continue
    
    print(f"Loaded {len(embeddings)} valid embeddings")
    
    # Import embeddings into database
    insert_query = """
    INSERT INTO embeddings (
        sku, model, vec, dims
    ) VALUES (
        %s, %s, %s, %s
    ) ON DUPLICATE KEY UPDATE
        vec = VALUES(vec),
        dims = VALUES(dims)
    """
    
    count = 0
    for embedding in embeddings:
        try:
            # Convert embedding vector to binary format
            vector = np.array(embedding['vec'], dtype=np.float32)
            binary_vector = vector.tobytes()
            
            cursor.execute(insert_query, (
                embedding['sku'],
                embedding['model'],
                binary_vector,
                len(embedding['vec'])
            ))
            count += 1
            if count % 1000 == 0:
                print(f"Imported {count} embeddings")
                conn.commit()
        except mysql.connector.Error as err:
            print(f"Error importing embedding for SKU {embedding['sku']}: {err}")
        except KeyError as err:
            print(f"Missing field in embedding data: {err}")
        except Exception as e:
            print(f"Unexpected error processing embedding for SKU {embedding.get('sku', 'unknown')}: {e}")
    
    # Commit remaining changes
    conn.commit()
    print(f"Successfully imported {count} embeddings into the database")
    
    # Close the connection
    cursor.close()
    conn.close()

if __name__ == "__main__":
    main()
