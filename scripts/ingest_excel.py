#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Ingest Excel catalog and generate JSON preview
"""

# Auto-install required packages
import importlib.util
import subprocess
import sys

def install_package(package):
    try:
        importlib.import_module(package)
    except ImportError:
        print(f"Installing required package: {package}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

# Install required packages
install_package('pandas')
install_package('openpyxl')

import pandas as pd
import json
import re
import uuid
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import pandas as pd
import json
import re
import uuid
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

# Configure paths
BASE_DIR = Path("/Users/mohammad/Downloads/Product DB")
INPUT_FILE = BASE_DIR / "data" / "ListadoProductos (10).xlsx"
OUTPUT_PREVIEW = BASE_DIR / "catalog_preview.jsonl"

# Regular expressions for attribute extraction
RE_MEASURE = re.compile(r'(\d+)(?:\s*[-\s]+\s*(\d+))?\s*(?:\(([^)]+)\))?')
RE_INCH = re.compile(r'\(\s*([\d\s/]+)(?:"|\s*[\'"]|\'\'|PULG)?\s*\)')
RE_MM_MEASURE = re.compile(r'\b(\d+)\s*(?:MM|mm)\b')
RE_DIAMETER = re.compile(r'\b(?:Ø|DIAM|DIÁM|DIAMETRO|DIÁMETRO)\s*(\d+)\b', re.IGNORECASE)
RE_ANGLE = re.compile(r'\b(\d+)(?:\s*[°º]|(?:\s*GRADOS))\b', re.IGNORECASE)
RE_GENDER = re.compile(r'\b(?:MACHO|HEMBRA|M\/M|H\/H|M\/H|H\/M)\b', re.IGNORECASE)

# Conversion maps
MM_TO_INCH = {
    8: "1/4", 
    10: "3/8", 
    12: "1/2", 
    15: "5/8",
    16: "5/8",  
    20: "3/4", 
    25: "1", 
    32: "1 1/4", 
    40: "1 1/2", 
    50: "2", 
    63: "2 1/2",
    75: "3",
    90: "3 1/2",
    110: "4"
}

CATEGORIES_MAP = {
    "ABRAZADERA": "FIXTURES",
    "OMEGA": "FIXTURES",
    "JET": "SPA_COMPONENTS",
    "ABLANDADOR": "WATER_TREATMENT",
    "ADAPTADOR": "FITTINGS",
    "SPASYSTEM": "SPA_COMPONENTS",
    "CODO": "FITTINGS",
    "TEE": "FITTINGS",
    "CUPLA": "FITTINGS",
    "UNIÓN": "FITTINGS",
    "UNION": "FITTINGS",
    "NIPLE": "FITTINGS",
    "VÁLVULA": "VALVES",
    "VALVULA": "VALVES",
    "LLAVE": "VALVES",
    "CANILLA": "FAUCETS",
    "TUBO": "PIPES",
    "CAÑO": "PIPES"
}

MATERIAL_MAP = {
    "PVC": "PVC",
    "COBRE": "COPPER",
    "TERMOFUSIÓN": "PPR",
    "TERMOFUSION": "PPR",
    "PPR": "PPR",
    "HIERRO": "IRON",
    "GALVANIZADO": "GALVANIZED",
    "GALVANIZADA": "GALVANIZED",
    "INOX": "STAINLESS_STEEL",
    "ACERO": "STEEL",
}

GENDER_MAP = {
    "MACHO": "M",
    "M/M": "M",
    "HEMBRA": "F",
    "H/H": "F",
}

def extract_measures(name: str) -> Tuple[Optional[int], Optional[str], Optional[Dict[str, Any]]]:
    """Extract measure_mm, measure_inch_str, and range/other attributes from product name"""
    measure_mm = None
    measure_inch_str = None
    attrs = {}
    
    # Try to find inch measure in parenthesis
    inch_match = RE_INCH.search(name)
    if inch_match:
        measure_inch_str = inch_match.group(1).strip()
        attrs["inch"] = measure_inch_str
    
    # Try to find measure with range
    measure_match = RE_MEASURE.search(name)
    if measure_match:
        start, end, inch = measure_match.groups()
        if start:
            # Use the largest measure as primary
            measure_mm = int(end) if end else int(start)
            if start and end:
                attrs["range_mm"] = [int(start), int(end)]
            
            # If inch wasn't found earlier but is in this match
            if not measure_inch_str and inch:
                measure_inch_str = inch
                attrs["inch"] = inch
    
    # Try explicit mm measurement
    if not measure_mm:
        mm_match = RE_MM_MEASURE.search(name)
        if mm_match:
            measure_mm = int(mm_match.group(1))
    
    # Try diameter notation
    if not measure_mm:
        diam_match = RE_DIAMETER.search(name)
        if diam_match:
            measure_mm = int(diam_match.group(1))
    
    # If we found mm but not inch, try to map
    if measure_mm and not measure_inch_str:
        measure_inch_str = MM_TO_INCH.get(measure_mm)
    
    return measure_mm, measure_inch_str, attrs

def extract_category(name: str) -> Optional[str]:
    """Extract product category from name"""
    upper_name = name.upper()
    for key, category in CATEGORIES_MAP.items():
        if key in upper_name:
            return category
    return None

def extract_material(name: str) -> Optional[str]:
    """Extract material from product name"""
    upper_name = name.upper()
    for key, material in MATERIAL_MAP.items():
        if key in upper_name:
            return material
    return None

def extract_thread_gender(name: str) -> Optional[str]:
    """Extract thread gender (M/F) from product name"""
    gender_match = RE_GENDER.search(name)
    if gender_match:
        gender = gender_match.group(0).upper()
        for key, value in GENDER_MAP.items():
            if key in gender:
                return value
    return None

def extract_angle(name: str) -> Optional[int]:
    """Extract angle in degrees from product name"""
    angle_match = RE_ANGLE.search(name)
    if angle_match:
        return int(angle_match.group(1))
    
    # Check for common angles in the name
    if "45" in name and ("CODO" in name.upper() or "ELBOW" in name.upper()):
        return 45
    if "90" in name and ("CODO" in name.upper() or "ELBOW" in name.upper()):
        return 90
    
    return None

def normalize_product(row: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize product data from Excel row"""
    name = str(row.get("Nombre del Producto", "")).strip()
    sku = str(row.get("Código SKU", "")).strip()
    
    # Extract attributes from name
    measure_mm, measure_inch_str, attrs = extract_measures(name)
    category = extract_category(name)
    material = extract_material(name)
    thread_gender = extract_thread_gender(name)
    angle_deg = extract_angle(name)
    
    # Create normalized product object
    product = {
        "sku": sku,
        "name": name,
        "brand": str(row.get("Proveedor", "")).strip(),
        "category": category,
        "material": material,
        "measure_mm": measure_mm,
        "measure_inch_str": measure_inch_str,
        "thread_gender": thread_gender,
        "angle_deg": angle_deg,
        "unit_price": float(row.get("Precio Final Mayorista") or 0),
        "searchable_text": name,  # Will be used for FULLTEXT search
        "attrs": attrs
    }
    
    return product

def main():
    """Main function to process the Excel file"""
    print(f"Processing {INPUT_FILE}...")
    
    # Check if file exists
    if not INPUT_FILE.exists():
        print(f"Error: Input file {INPUT_FILE} not found.")
        return
    
    # Read Excel file
    try:
        # First try to read normally
        df = pd.read_excel(INPUT_FILE, sheet_name=0, engine="openpyxl", header=0)
        print(f"Initial columns found: {list(df.columns)}")
        
        # If the file has a non-standard format, try reading with different headers
        if 'Listado de Productos' in df.columns:
            print("Detected non-standard Excel format. Trying to fix...")
            
            # Read the file again and try to find the actual header row
            raw_df = pd.read_excel(INPUT_FILE, sheet_name=0, engine="openpyxl", header=None)
            
            # Look for a row that might contain our expected column names
            header_row = None
            for i in range(min(10, len(raw_df))):
                row = raw_df.iloc[i]
                row_values = [str(x).strip().lower() if pd.notna(x) else '' for x in row]
                row_str = ' '.join(row_values)
                
                # Check if this row looks like a header
                if 'código' in row_str or 'sku' in row_str or 'producto' in row_str:
                    header_row = i
                    print(f"Found potential header row at index {header_row}: {row_values}")
                    break
            
            # If we found a header row, read the Excel file again with that header
            if header_row is not None:
                df = pd.read_excel(INPUT_FILE, sheet_name=0, engine="openpyxl", header=header_row)
                print(f"Re-read with header at row {header_row}. New columns: {list(df.columns)}")
            
            # If we couldn't find a header row, try to adapt to what we have
            else:
                print("Couldn't find a standard header row, attempting to map columns by position")
                # Rename columns based on position (assuming standard order)
                if len(df.columns) >= 4:
                    df.columns = ["Código SKU", "Nombre del Producto", "Proveedor", "Precio Final Mayorista"] + list(df.columns[4:])
        
    except Exception as e:
        print(f"Error reading Excel file: {e}")
        return
    
    # Normalize column names
    df = df.rename(columns=lambda c: str(c).strip())
    required_cols = ["Código SKU", "Nombre del Producto", "Proveedor", "Precio Final Mayorista"]
    # Check if any column name contains the required fields (case insensitive)
    actual_cols = []
    for req in required_cols:
        found = False
        for col in df.columns:
            if req.lower() in col.lower() or col.lower() in req.lower():
                actual_cols.append(col)
                found = True
                break
        if not found:
            actual_cols.append(None)
    
    # Report any missing columns
    missing_cols = [req for i, req in enumerate(required_cols) if actual_cols[i] is None]
    if missing_cols:
        print(f"Warning: Missing columns: {', '.join(missing_cols)}")
        # Try positional fallback for common formats
        if len(df.columns) >= 4 and all(ac is None for ac in actual_cols):
            print("Using positional fallback for columns")
            # Map by position
            col_map = {}
            for i, req in enumerate(required_cols[:min(4, len(df.columns))]):
                col_map[df.columns[i]] = req
            df = df.rename(columns=col_map)
            # Update actual_cols
            actual_cols = [df.columns[i] if i < len(df.columns) else None for i in range(4)]
    
    # Select only existing required columns or their mapped equivalents
    try:
        cols_to_use = [c for c in actual_cols if c is not None and c in df.columns]
        if cols_to_use:
            df = df[cols_to_use]
        else:
            print("Warning: Could not identify any required columns")
            # Fall back to first 4 columns if available
            if len(df.columns) >= 4:
                df = df.iloc[:, :4]
                df.columns = required_cols
                print(f"Falling back to first {len(required_cols)} columns with standard names")
    except Exception as e:
        print(f"Error selecting columns: {e}")
        return
        
    # Show the actual column names we're working with
    print(f"Using columns: {list(df.columns)}")
    
    # Process rows and write to output
    processed = []
    with OUTPUT_PREVIEW.open("w", encoding="utf-8") as f:
        for _, row in df.iterrows():
            try:
                product = normalize_product(row)
                f.write(json.dumps(product, ensure_ascii=False) + "\n")
                processed.append(product)
            except Exception as e:
                print(f"Error processing row: {e}")
    
    print(f"Successfully processed {len(processed)} products.")
    print(f"Preview written to {OUTPUT_PREVIEW}")
    
    # Print some stats
    categories = {}
    materials = {}
    measures = {}
    
    for p in processed:
        if p.get("category"):
            categories[p["category"]] = categories.get(p["category"], 0) + 1
        if p.get("material"):
            materials[p["material"]] = materials.get(p["material"], 0) + 1
        if p.get("measure_mm"):
            measures[p["measure_mm"]] = measures.get(p["measure_mm"], 0) + 1
    
    print("\nExtracted categories:", categories)
    print("\nExtracted materials:", materials)
    print("\nTop measures (mm):", sorted(measures.items(), key=lambda x: x[1], reverse=True)[:10])

if __name__ == "__main__":
    main()