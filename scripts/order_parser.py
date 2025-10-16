#!/usr/bin/env python3
"""
Order Parser for CASA ROM Product Database
This module provides functionality to parse free-text orders into structured data.
"""

import re
import json
import os
from typing import Dict, Any, List, Optional, Tuple

class OrderParser:
    """Parser for free-text product orders"""
    
    def __init__(self):
        """Initialize the parser"""
        self.patterns = {
            'quantity': r'(\d+)\s*(?:x|unid(?:\.|ades)?)?',
            'measure': r'(\d+(?:\.\d+)?)\s*(?:mm|"|\s?pulg(?:\.|adas)?)',
            'product_types': [
                'tubo', 'codo', 'tee', 'valvula', 'llave', 
                'canilla', 'grifo', 'abrazadera', 'tapon'
            ]
        }
    
    def parse_order(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse a free-text order into structured items
        
        Args:
            text: The free-text order
            
        Returns:
            A list of parsed order items
        """
        if not text:
            return []
        
        # Normalize text
        text = text.lower().strip()
        
        # Split into lines
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        results = []
        
        for line in lines:
            item = self._parse_line(line)
            if item:
                results.append(item)
                
        return results
    
    def _parse_line(self, line: str) -> Optional[Dict[str, Any]]:
        """Parse a single line of text into an order item"""
        if not line:
            return None
            
        # Basic item structure
        item = {
            'raw_text': line,
            'quantity': 1,
            'product_type': None,
            'measure_mm': None,
            'material': None,
            'query': line  # Default search query is the whole line
        }
        
        # Extract quantity
        qty_match = re.search(self.patterns['quantity'], line)
        if qty_match:
            item['quantity'] = int(qty_match.group(1))
            
        # Extract measure
        measure_match = re.search(self.patterns['measure'], line)
        if measure_match:
            try:
                item['measure_mm'] = int(float(measure_match.group(1)))
            except ValueError:
                pass
                
        # Extract product type
        for product_type in self.patterns['product_types']:
            if product_type in line:
                item['product_type'] = product_type
                break
                
        return item
