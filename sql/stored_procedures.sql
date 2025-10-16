-- Stored Procedures for Product DB
-- MySQL Stored Procedures for CASA ROM Product Database

-- Drop procedures if they exist
DROP PROCEDURE IF EXISTS sp_catalog_upsert_product;
DROP PROCEDURE IF EXISTS sp_catalog_ingest_snapshot;
DROP PROCEDURE IF EXISTS sp_synonym_normalize;
DROP PROCEDURE IF EXISTS sp_unit_mm_to_inch;
DROP PROCEDURE IF EXISTS sp_unit_inch_to_mm;
DROP PROCEDURE IF EXISTS sp_catalog_search;
DROP PROCEDURE IF EXISTS sp_quote_create;
DROP PROCEDURE IF EXISTS sp_quote_get;
DROP PROCEDURE IF EXISTS sp_quote_set_status;

-- -----------------------------------------------------
-- Procedure sp_catalog_upsert_product
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_catalog_upsert_product(IN p JSON)
BEGIN
    -- Extract values from JSON
    DECLARE v_sku VARCHAR(64);
    DECLARE v_name TEXT;
    DECLARE v_brand VARCHAR(128);
    DECLARE v_category VARCHAR(128);
    DECLARE v_material VARCHAR(64);
    DECLARE v_measure_mm INT;
    DECLARE v_measure_inch_str VARCHAR(16);
    DECLARE v_thread_gender VARCHAR(2);
    DECLARE v_angle_deg INT;
    DECLARE v_unit_price DECIMAL(12,2);
    DECLARE v_searchable_text TEXT;
    DECLARE v_attrs JSON;
    
    -- Extract values from JSON
    SET v_sku = JSON_UNQUOTE(JSON_EXTRACT(p, '$.sku'));
    SET v_name = JSON_UNQUOTE(JSON_EXTRACT(p, '$.name'));
    SET v_brand = JSON_UNQUOTE(JSON_EXTRACT(p, '$.brand'));
    SET v_category = JSON_UNQUOTE(JSON_EXTRACT(p, '$.category'));
    SET v_material = JSON_UNQUOTE(JSON_EXTRACT(p, '$.material'));
    SET v_measure_mm = JSON_EXTRACT(p, '$.measure_mm');
    SET v_measure_inch_str = JSON_UNQUOTE(JSON_EXTRACT(p, '$.measure_inch_str'));
    SET v_thread_gender = JSON_UNQUOTE(JSON_EXTRACT(p, '$.thread_gender'));
    SET v_angle_deg = JSON_EXTRACT(p, '$.angle_deg');
    SET v_unit_price = JSON_EXTRACT(p, '$.unit_price');
    SET v_searchable_text = JSON_UNQUOTE(JSON_EXTRACT(p, '$.searchable_text'));
    SET v_attrs = JSON_EXTRACT(p, '$.attrs');
    
    -- Handle NULL values (convert JSON null to SQL NULL)
    IF v_category = 'null' THEN SET v_category = NULL; END IF;
    IF v_material = 'null' THEN SET v_material = NULL; END IF;
    IF v_measure_mm = 'null' THEN SET v_measure_mm = NULL; END IF;
    IF v_measure_inch_str = 'null' THEN SET v_measure_inch_str = NULL; END IF;
    IF v_thread_gender = 'null' THEN SET v_thread_gender = NULL; END IF;
    IF v_angle_deg = 'null' THEN SET v_angle_deg = NULL; END IF;
    IF v_attrs = 'null' THEN SET v_attrs = NULL; END IF;
    
    -- Insert or update product
    INSERT INTO products (
        sku, name, brand, category, material, measure_mm, 
        measure_inch_str, thread_gender, angle_deg, unit_price, searchable_text, attrs
    ) VALUES (
        v_sku, v_name, v_brand, v_category, v_material, v_measure_mm,
        v_measure_inch_str, v_thread_gender, v_angle_deg, v_unit_price, v_searchable_text, v_attrs
    )
    ON DUPLICATE KEY UPDATE
        name = v_name,
        brand = v_brand,
        category = v_category,
        material = v_material,
        measure_mm = v_measure_mm,
        measure_inch_str = v_measure_inch_str,
        thread_gender = v_thread_gender,
        angle_deg = v_angle_deg,
        unit_price = v_unit_price,
        searchable_text = v_searchable_text,
        attrs = v_attrs;
END$$
DELIMITER ;

-- -----------------------------------------------------
-- Procedure sp_catalog_ingest_snapshot
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_catalog_ingest_snapshot(
    IN batch_id VARCHAR(36),
    IN rows JSON
)
BEGIN
    -- Declare variables
    DECLARE i INT DEFAULT 0;
    DECLARE n INT DEFAULT JSON_LENGTH(rows);
    DECLARE current_row JSON;
    
    -- Start transaction
    START TRANSACTION;
    
    -- Process each row
    WHILE i < n DO
        -- Get current row
        SET current_row = JSON_EXTRACT(rows, CONCAT('$[', i, ']'));
        
        -- Insert or update product
        CALL sp_catalog_upsert_product(current_row);
        
        -- Increment counter
        SET i = i + 1;
    END WHILE;
    
    -- Commit transaction
    COMMIT;
    
    -- Return success
    SELECT batch_id AS 'batch_id', n AS 'processed_count';
END$$
DELIMITER ;

-- -----------------------------------------------------
-- Procedure sp_synonym_normalize
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_synonym_normalize(
    IN term VARCHAR(128), 
    OUT normalized VARCHAR(128)
)
BEGIN
    DECLARE v_canonical VARCHAR(128);
    
    -- Try to find canonical form
    SELECT canonical INTO v_canonical
    FROM product_synonyms
    WHERE UPPER(term) = UPPER(term)
    LIMIT 1;
    
    -- If found, use canonical form, otherwise use original term
    IF v_canonical IS NOT NULL THEN
        SET normalized = v_canonical;
    ELSE
        SET normalized = term;
    END IF;
END$$
DELIMITER ;

-- -----------------------------------------------------
-- Procedure sp_unit_mm_to_inch
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_unit_mm_to_inch(
    IN mm INT, 
    OUT inch_str VARCHAR(16)
)
BEGIN
    -- Look up inch equivalent in unit_map
    SELECT um.inch_str INTO inch_str
    FROM unit_map um
    WHERE um.mm = mm;
    
    -- If not found, return NULL
    IF inch_str IS NULL THEN
        SET inch_str = NULL;
    END IF;
END$$
DELIMITER ;

-- -----------------------------------------------------
-- Procedure sp_unit_inch_to_mm
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_unit_inch_to_mm(
    IN p_inch_str VARCHAR(16), 
    OUT p_mm INT
)
BEGIN
    -- Look up mm equivalent in unit_map
    SELECT um.mm INTO p_mm
    FROM unit_map um
    WHERE um.inch_str = p_inch_str;
    
    -- If not found, return NULL
    IF p_mm IS NULL THEN
        SET p_mm = NULL;
    END IF;
END$$
DELIMITER ;

-- -----------------------------------------------------
-- Procedure sp_catalog_search
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_catalog_search(
    IN filters JSON,
    IN k INT
)
BEGIN
    -- Extract filter values from JSON
    DECLARE v_category VARCHAR(128);
    DECLARE v_material VARCHAR(64);
    DECLARE v_measure_mm INT;
    DECLARE v_measure_inch_str VARCHAR(16);
    DECLARE v_thread_gender VARCHAR(2);
    DECLARE v_angle_deg INT;
    DECLARE v_search_text VARCHAR(255);
    DECLARE v_limit INT;
    
    -- Set defaults
    SET v_limit = IFNULL(k, 10);
    
    -- Extract values from JSON
    SET v_category = JSON_UNQUOTE(JSON_EXTRACT(filters, '$.category'));
    SET v_material = JSON_UNQUOTE(JSON_EXTRACT(filters, '$.material'));
    SET v_measure_mm = JSON_EXTRACT(filters, '$.measure_mm');
    SET v_measure_inch_str = JSON_UNQUOTE(JSON_EXTRACT(filters, '$.measure_inch_str'));
    SET v_thread_gender = JSON_UNQUOTE(JSON_EXTRACT(filters, '$.thread_gender'));
    SET v_angle_deg = JSON_EXTRACT(filters, '$.angle_deg');
    SET v_search_text = JSON_UNQUOTE(JSON_EXTRACT(filters, '$.search_text'));
    
    -- Handle NULL values
    IF v_category = 'null' THEN SET v_category = NULL; END IF;
    IF v_material = 'null' THEN SET v_material = NULL; END IF;
    IF v_measure_mm = 'null' THEN SET v_measure_mm = NULL; END IF;
    IF v_measure_inch_str = 'null' THEN SET v_measure_inch_str = NULL; END IF;
    IF v_thread_gender = 'null' THEN SET v_thread_gender = NULL; END IF;
    IF v_angle_deg = 'null' THEN SET v_angle_deg = NULL; END IF;
    IF v_search_text = 'null' THEN SET v_search_text = NULL; END IF;
    
    -- Build and execute search query
    IF v_search_text IS NOT NULL THEN
        -- Search with FULLTEXT
        SELECT 
            p.*,
            MATCH(p.searchable_text) AGAINST(v_search_text IN NATURAL LANGUAGE MODE) AS score
        FROM 
            products p
        WHERE 
            (v_category IS NULL OR p.category = v_category) AND
            (v_material IS NULL OR p.material = v_material) AND
            (v_measure_mm IS NULL OR p.measure_mm = v_measure_mm) AND
            (v_measure_inch_str IS NULL OR p.measure_inch_str = v_measure_inch_str) AND
            (v_thread_gender IS NULL OR p.thread_gender = v_thread_gender) AND
            (v_angle_deg IS NULL OR p.angle_deg = v_angle_deg) AND
            MATCH(p.searchable_text) AGAINST(v_search_text IN NATURAL LANGUAGE MODE)
        ORDER BY 
            score DESC
        LIMIT v_limit;
    ELSE
        -- Search without FULLTEXT (only filters)
        SELECT 
            p.*,
            1.0 AS score  -- Default score when no search text
        FROM 
            products p
        WHERE 
            (v_category IS NULL OR p.category = v_category) AND
            (v_material IS NULL OR p.material = v_material) AND
            (v_measure_mm IS NULL OR p.measure_mm = v_measure_mm) AND
            (v_measure_inch_str IS NULL OR p.measure_inch_str = v_measure_inch_str) AND
            (v_thread_gender IS NULL OR p.thread_gender = v_thread_gender) AND
            (v_angle_deg IS NULL OR p.angle_deg = v_angle_deg)
        LIMIT v_limit;
    END IF;
END$$
DELIMITER ;

-- -----------------------------------------------------
-- Procedure sp_quote_create
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_quote_create(
    IN customer_ref VARCHAR(64),
    IN lines JSON,
    OUT o_quote_id VARCHAR(36)
)
BEGIN
    -- Declare variables
    DECLARE i INT DEFAULT 0;
    DECLARE n INT DEFAULT JSON_LENGTH(lines);
    DECLARE current_line JSON;
    DECLARE v_sku VARCHAR(64);
    DECLARE v_qty INT;
    DECLARE v_name TEXT;
    DECLARE v_unit_price DECIMAL(12,2);
    DECLARE v_line_total DECIMAL(14,2);
    DECLARE v_attrs JSON;
    DECLARE v_list_total DECIMAL(14,2) DEFAULT 0;
    DECLARE v_transfer_discount DECIMAL(6,4);
    DECLARE v_installments_markup DECIMAL(6,4);
    DECLARE v_transfer_total DECIMAL(14,2);
    DECLARE v_installments_total DECIMAL(14,2);
    DECLARE v_valid_until DATETIME;
    DECLARE v_notes JSON;
    
    -- Generate a new UUID for the quote
    SET o_quote_id = UUID();
    
    -- Get pricing configuration
    SELECT 
        transfer_discount, 
        installments_markup 
    INTO 
        v_transfer_discount, 
        v_installments_markup
    FROM 
        config_pricing 
    WHERE 
        id = 1;
    
    -- Set validity (24 hours from now)
    SET v_valid_until = DATE_ADD(NOW(), INTERVAL 24 HOUR);
    
    -- Initialize notes JSON
    SET v_notes = JSON_OBJECT(
        'stock_confirmation', 'Stock will be confirmed upon payment',
        'pricing', JSON_OBJECT(
            'transfer_discount', v_transfer_discount,
            'installments_markup', v_installments_markup
        )
    );
    
    -- Start transaction
    START TRANSACTION;
    
    -- Create quote record
    INSERT INTO quotes (
        quote_id, 
        customer_ref, 
        list_total,
        transfer_total,
        installments_total,
        valid_until,
        notes
    ) VALUES (
        o_quote_id,
        customer_ref,
        0,  -- Will update after processing lines
        0,  -- Will update after processing lines
        0,  -- Will update after processing lines
        v_valid_until,
        v_notes
    );
    
    -- Process each line
    WHILE i < n DO
        -- Get current line
        SET current_line = JSON_EXTRACT(lines, CONCAT('$[', i, ']'));
        
        -- Extract line details
        SET v_sku = JSON_UNQUOTE(JSON_EXTRACT(current_line, '$.sku'));
        SET v_qty = JSON_EXTRACT(current_line, '$.qty');
        SET v_attrs = JSON_EXTRACT(current_line, '$.attrs');
        
        -- If attrs is 'null', set to NULL
        IF v_attrs = 'null' THEN SET v_attrs = NULL; END IF;
        
        -- Get product details from database
        SELECT 
            name, 
            unit_price 
        INTO 
            v_name, 
            v_unit_price
        FROM 
            products 
        WHERE 
            sku = v_sku;
            
        -- Calculate line total
        SET v_line_total = v_unit_price * v_qty;
        
        -- Add to quote total
        SET v_list_total = v_list_total + v_line_total;
        
        -- Insert quote line
        INSERT INTO quote_lines (
            quote_id,
            sku,
            name,
            qty,
            unit_price,
            line_total,
            attrs
        ) VALUES (
            o_quote_id,
            v_sku,
            v_name,
            v_qty,
            v_unit_price,
            v_line_total,
            v_attrs
        );
        
        -- Increment counter
        SET i = i + 1;
    END WHILE;
    
    -- Calculate totals with discounts
    SET v_transfer_total = v_list_total * (1 - v_transfer_discount);
    SET v_installments_total = v_list_total * (1 + v_installments_markup);
    
    -- Update quote with totals
    UPDATE quotes
    SET 
        list_total = v_list_total,
        transfer_total = v_transfer_total,
        installments_total = v_installments_total
    WHERE 
        quote_id = o_quote_id;
    
    -- Commit transaction
    COMMIT;
    
    -- Return quote details
    SELECT 
        q.quote_id,
        q.created_at,
        q.customer_ref,
        q.list_total,
        q.transfer_total,
        q.installments_total,
        q.status,
        q.valid_until,
        q.notes,
        JSON_ARRAYAGG(
            JSON_OBJECT(
                'id', ql.id,
                'sku', ql.sku,
                'name', ql.name,
                'qty', ql.qty,
                'unit_price', ql.unit_price,
                'line_total', ql.line_total,
                'attrs', ql.attrs
            )
        ) AS lines
    FROM 
        quotes q
    JOIN 
        quote_lines ql ON q.quote_id = ql.quote_id
    WHERE 
        q.quote_id = o_quote_id
    GROUP BY
        q.quote_id;
END$$
DELIMITER ;

-- -----------------------------------------------------
-- Procedure sp_quote_get
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_quote_get(
    IN quote_id VARCHAR(36)
)
BEGIN
    -- Return quote with lines
    SELECT 
        q.quote_id,
        q.created_at,
        q.customer_ref,
        q.list_total,
        q.transfer_total,
        q.installments_total,
        q.status,
        q.valid_until,
        q.notes,
        JSON_ARRAYAGG(
            JSON_OBJECT(
                'id', ql.id,
                'sku', ql.sku,
                'name', ql.name,
                'qty', ql.qty,
                'unit_price', ql.unit_price,
                'line_total', ql.line_total,
                'attrs', ql.attrs
            )
        ) AS lines
    FROM 
        quotes q
    JOIN 
        quote_lines ql ON q.quote_id = ql.quote_id
    WHERE 
        q.quote_id = quote_id
    GROUP BY
        q.quote_id;
END$$
DELIMITER ;

-- -----------------------------------------------------
-- Procedure sp_quote_set_status
-- -----------------------------------------------------
DELIMITER $$
CREATE PROCEDURE sp_quote_set_status(
    IN quote_id VARCHAR(36),
    IN new_status ENUM('ACTIVE','EXPIRED','CONFIRMED','CANCELLED')
)
BEGIN
    -- Update quote status
    UPDATE quotes
    SET status = new_status
    WHERE quote_id = quote_id;
    
    -- Return updated quote
    CALL sp_quote_get(quote_id);
END$$
DELIMITER ;