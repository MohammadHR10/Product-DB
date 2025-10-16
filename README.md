# CASA ROM Product Database

This project implements a catalog management and sales flow system for CASA ROM. It includes catalog ingestion, vector search, order parsing, and quote management up to the confirmation phase.

## Project Structure

```
Product DB/
├── api/              # API wrapper for stored procedures
│   └── app.py        # Flask API application
├── scripts/          # Scripts for data processing
│   ├── ingest_excel.py        # Convert Excel catalog to normalized data
│   ├── generate_embeddings.py # Generate vector embeddings for products
│   ├── load_embeddings.py     # Load embeddings into database
│   └── order_parser.py        # Parse free-form orders into structured lines
└── sql/              # SQL schema and stored procedures
    ├── schema.sql             # Database schema
    └── stored_procedures.sql  # Stored procedures
```

## Features

1. **Catalog Management**
   - Ingest Excel catalog into a normalized database schema
   - Build hybrid search index (MySQL FULLTEXT + vector embeddings)
   - Parse and normalize product attributes (measure, material, etc.)

2. **Order Processing**
   - Parse free-form order text into structured lines
   - Disambiguate missing attributes with up to 2 closed questions
   - Search catalog for matching products (return top 2 if multiple matches)

3. **Quote Management**
   - Create quotes with line items and totals
   - Calculate list price, bank transfer price (with discount), and installments price (with markup)
   - 24-hour validity period and stock confirmation notice
   - Support for confirmation/modification/cancellation

## Installation

### Prerequisites

- Python 3.8+
- MySQL 8.0+
- pip packages (see requirements.txt)

### Setup

1. Install required Python packages:

```bash
pip install -r requirements.txt
```

2. Create database and schema:

```bash
mysql -u root -p < sql/schema.sql
```

3. Load stored procedures:

```bash
mysql -u root -p product_db < sql/stored_procedures.sql
```

## Usage

### Data Ingestion

1. Process Excel catalog:

```bash
python scripts/ingest_excel.py
```

2. Generate embeddings:

```bash
python scripts/generate_embeddings.py
```

3. Load embeddings into database:

```bash
python scripts/load_embeddings.py
```

### Start API Server

```bash
python api/app.py
```

## API Endpoints

### Catalog

- `POST /api/catalog/ingest`: Ingest catalog data
- `POST /api/catalog/search`: Search catalog (hybrid search)

### Orders

- `POST /api/orders/parse`: Parse order text into structured lines

### Quotes

- `POST /api/quotes`: Create a new quote
- `GET /api/quotes/{id}`: Get quote by ID
- `POST /api/quotes/{id}/status`: Update quote status

## Example Requests

### Search Catalog

```json
POST /api/catalog/search
{
  "query_text": "abrazadera pvc 1/2",
  "filters": {
    "category": "FIXTURES",
    "material": "PVC"
  },
  "k": 5
}
```

### Parse Order

```json
POST /api/orders/parse
{
  "order_text": "5 tubos PVC 3/4 pulgada\nCodo de 90 grados 1 pulgada termofusion"
}
```

### Create Quote

```json
POST /api/quotes
{
  "customer_ref": "cliente-123",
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
```

### Update Quote Status

```json
POST /api/quotes/12345-uuid-67890/status
{
  "status": "CONFIRMED"
}
```