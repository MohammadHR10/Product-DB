-- Schema for Product DB
-- MySQL Schema for CASA ROM Product Database

-- Drop tables if they exist (in reverse dependency order)
DROP TABLE IF EXISTS quote_lines;
DROP TABLE IF EXISTS quotes;
DROP TABLE IF EXISTS embeddings;
DROP TABLE IF EXISTS config_pricing;
DROP TABLE IF EXISTS product_synonyms;
DROP TABLE IF EXISTS unit_map;
DROP TABLE IF EXISTS products;

-- Products Table
CREATE TABLE products (
  sku VARCHAR(64) PRIMARY KEY,
  name TEXT NOT NULL,
  brand VARCHAR(128),
  category VARCHAR(128),
  material VARCHAR(64),
  measure_mm INT,
  measure_inch_str VARCHAR(16),
  thread_gender ENUM('M','F') DEFAULT NULL,
  angle_deg INT,
  unit_price DECIMAL(12,2) NOT NULL,
  searchable_text TEXT NOT NULL,
  attrs JSON,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FULLTEXT KEY ft_search (searchable_text)
) ENGINE=InnoDB;

-- Metric to Imperial conversion map
CREATE TABLE unit_map (
  mm INT PRIMARY KEY,
  inch_str VARCHAR(16) NOT NULL
);

-- Seed common mm to inch conversions
INSERT INTO unit_map (mm, inch_str) VALUES
  (8, '1/4'),
  (10, '3/8'),
  (12, '1/2'),
  (15, '5/8'),
  (16, '5/8'),
  (20, '3/4'),
  (25, '1'),
  (32, '1 1/4'),
  (40, '1 1/2'),
  (50, '2'),
  (63, '2 1/2'),
  (75, '3'),
  (90, '3 1/2'),
  (110, '4');

-- Product Synonyms Table for normalization
CREATE TABLE product_synonyms (
  term VARCHAR(128) PRIMARY KEY,
  canonical VARCHAR(128) NOT NULL,
  kind VARCHAR(64) NOT NULL
);

-- Seed common synonyms
INSERT INTO product_synonyms (term, canonical, kind) VALUES
  -- Product types
  ('CAÑO', 'TUBO', 'product'),
  ('PIPE', 'TUBO', 'product'),
  ('CODO', 'ELBOW', 'product'),
  ('TEE', 'T', 'product'),
  ('T', 'T', 'product'),
  ('VÁLVULA', 'VALVE', 'product'),
  ('VALVULA', 'VALVE', 'product'),
  ('LLAVE', 'VALVE', 'product'),
  ('CANILLA', 'FAUCET', 'product'),
  ('GRIFO', 'FAUCET', 'product'),
  ('ABRAZADERA', 'CLAMP', 'product'),
  -- Thread gender
  ('MACHO', 'M', 'gender'),
  ('HEMBRA', 'F', 'gender'),
  ('M/M', 'M', 'gender'),
  ('H/H', 'F', 'gender'),
  -- Materials
  ('PVC', 'PVC', 'material'),
  ('COBRE', 'COPPER', 'material'),
  ('TERMOFUSIÓN', 'PPR', 'material'),
  ('TERMOFUSION', 'PPR', 'material'),
  ('PPR', 'PPR', 'material');

-- Embeddings Table for Vector Search
CREATE TABLE embeddings (
  sku VARCHAR(64) NOT NULL,
  model VARCHAR(50) NOT NULL,
  vec LONGBLOB NOT NULL,
  dims SMALLINT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (sku, model),
  FOREIGN KEY (sku) REFERENCES products(sku) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Price Configuration Table
CREATE TABLE config_pricing (
  id INT PRIMARY KEY DEFAULT 1,
  transfer_discount DECIMAL(6,4) DEFAULT 0.05,  -- 5% discount for bank transfers
  installments_markup DECIMAL(6,4) DEFAULT 0.10, -- 10% markup for installments
  max_installments INT DEFAULT 6,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Seed default pricing config
INSERT INTO config_pricing (id, transfer_discount, installments_markup, max_installments)
VALUES (1, 0.05, 0.10, 6);

-- Quotes Table
CREATE TABLE quotes (
  quote_id CHAR(36) PRIMARY KEY,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  customer_ref VARCHAR(64),
  list_total DECIMAL(14,2) NOT NULL,
  transfer_total DECIMAL(14,2) NOT NULL,
  installments_total DECIMAL(14,2) NOT NULL,
  status ENUM('ACTIVE','EXPIRED','CONFIRMED','CANCELLED') DEFAULT 'ACTIVE',
  valid_until DATETIME NOT NULL,
  notes JSON,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Quote Lines Table
CREATE TABLE quote_lines (
  id INT AUTO_INCREMENT PRIMARY KEY,
  quote_id CHAR(36) NOT NULL,
  sku VARCHAR(64) NOT NULL,
  name VARCHAR(255) NOT NULL,
  qty INT NOT NULL,
  unit_price DECIMAL(12,2) NOT NULL,
  line_total DECIMAL(14,2) NOT NULL,
  attrs JSON,
  FOREIGN KEY (quote_id) REFERENCES quotes(quote_id) ON DELETE CASCADE,
  FOREIGN KEY (sku) REFERENCES products(sku)
);

-- Create indexes
CREATE INDEX idx_quotes_status ON quotes(status);
CREATE INDEX idx_quotes_valid_until ON quotes(valid_until);
CREATE INDEX idx_products_measure_mm ON products(measure_mm);
CREATE INDEX idx_products_material ON products(material);
CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_angle ON products(angle_deg);
CREATE INDEX idx_products_thread ON products(thread_gender);