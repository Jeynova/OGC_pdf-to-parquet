#!/usr/bin/env python3
"""
Parquet to JSON converter for the HTML viewer
Converts parquet files to JSON format that can be loaded in the HTML viewer
"""

import argparse
import json
import base64
from pathlib import Path
import pandas as pd
from datasets import Dataset
import io
from PIL import Image


def convert_image_to_base64(image_data):
    """Convert image data to base64 string for HTML display"""
    if image_data is None:
        return None
    
    try:
        # If it's a PIL image
        if hasattr(image_data, 'save'):
            buffer = io.BytesIO()
            image_data.save(buffer, format='JPEG')
            image_bytes = buffer.getvalue()
            return base64.b64encode(image_bytes).decode('utf-8')
        
        # If it's already bytes
        elif isinstance(image_data, bytes):
            return base64.b64encode(image_data).decode('utf-8')
        
        # If it's a dict with bytes
        elif isinstance(image_data, dict) and 'bytes' in image_data:
            if image_data['bytes']:
                return base64.b64encode(image_data['bytes']).decode('utf-8')
    except Exception as e:
        print(f"Error converting image: {e}")
        return None
    
    return None


def parquet_to_json(parquet_path, output_path=None, max_items=None):
    """
    Convert parquet file to JSON for HTML viewer
    
    Args:
        parquet_path: Path to the parquet file
        output_path: Output JSON file path (optional)
        max_items: Maximum number of items to convert (optional)
    """
    
    parquet_path = Path(parquet_path)
    if not parquet_path.exists():
        print(f"Error: Parquet file '{parquet_path}' not found")
        return None
    
    print(f"Loading parquet file: {parquet_path}")
    
    try:
        # Load using datasets library (preserves image data better)
        dataset = Dataset.from_parquet(str(parquet_path))
        print(f"Loaded {len(dataset)} items from parquet file")
        
        # Convert to list of dictionaries
        data_list = []
        
        # Limit items if specified
        items_to_process = min(len(dataset), max_items) if max_items else len(dataset)
        
        for i in range(items_to_process):
            item = dataset[i]
            
            # Convert image to base64 if present
            image_data = None
            if 'image' in item and item['image']:
                base64_image = convert_image_to_base64(item['image'])
                if base64_image:
                    image_data = {'bytes': base64_image}
                else:
                    image_data = {}
            else:
                image_data = {}
            
            converted_item = {
                'id': item.get('id', f'item_{i}'),
                'query': item.get('query', ''),
                'language': item.get('language', ''),
                'image': image_data
            }
            
            data_list.append(converted_item)
            
            if (i + 1) % 10 == 0:
                print(f"Processed {i + 1}/{items_to_process} items")
        
        # Determine output path
        if output_path is None:
            output_path = parquet_path.with_suffix('.json')
        else:
            output_path = Path(output_path)
        
        # Save to JSON
        print(f"Saving to JSON: {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data_list, f, indent=2, ensure_ascii=False)
        
        print(f"Successfully converted {len(data_list)} items to {output_path}")
        print(f"\nTo view the data:")
        print(f"1. Open parquet_viewer.html in your web browser")
        print(f"2. Click 'Choose File' and select: {output_path}")
        
        return str(output_path)
        
    except Exception as e:
        print(f"Error processing parquet file: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(description='Convert parquet file to JSON for HTML viewer')
    parser.add_argument('parquet_file', help='Path to the parquet file')
    parser.add_argument('-o', '--output', help='Output JSON file path')
    parser.add_argument('-n', '--max-items', type=int, help='Maximum number of items to convert')
    
    args = parser.parse_args()
    
    result = parquet_to_json(args.parquet_file, args.output, args.max_items)
    
    if result:
        print(f"\n✅ Conversion completed successfully!")
        print(f"📁 JSON file: {result}")
        print(f"🌐 HTML viewer: parquet_viewer.html")
    else:
        print("\n❌ Conversion failed!")


if __name__ == "__main__":
    main()
