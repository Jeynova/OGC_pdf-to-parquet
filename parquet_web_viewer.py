#!/usr/bin/env python3
"""
Parquet Viewer Web Server
Serves parquet data with images directly via a web interface
"""

from flask import Flask, render_template, jsonify, send_file, request
from datasets import Dataset
import io
import base64
from PIL import Image
import argparse
import webbrowser
import threading
import time
from pathlib import Path

app = Flask(__name__)

# Global variable to store the dataset
dataset = None
dataset_info = {}

def load_parquet_file(parquet_path):
    """Load parquet file into memory"""
    global dataset, dataset_info
    
    print(f"Loading parquet file: {parquet_path}")
    dataset = Dataset.from_parquet(parquet_path)
    
    # Calculate some stats
    total_items = len(dataset)
    with_images = 0
    languages = set()
    
    # Sample first 100 items to get stats (to avoid loading all images)
    sample_size = min(100, total_items)
    for i in range(sample_size):
        item = dataset[i]
        if item.get('image') and hasattr(item['image'], 'save'):
            with_images += 1
        if item.get('language'):
            languages.add(item['language'])
    
    # Estimate total with images based on sample
    estimated_with_images = int((with_images / sample_size) * total_items) if sample_size > 0 else 0
    
    dataset_info = {
        'total_items': total_items,
        'estimated_with_images': estimated_with_images,
        'languages': list(languages),
        'sample_size': sample_size
    }
    
    print(f"Loaded {total_items} items from parquet file")
    return True

@app.route('/')
def index():
    """Serve the main HTML page"""
    return '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Parquet Data Viewer</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            padding-bottom: 20px;
            border-bottom: 2px solid #eee;
        }
        .stats {
            display: flex;
            justify-content: space-around;
            margin-bottom: 30px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 5px;
        }
        .stat-item {
            text-align: center;
        }
        .stat-number {
            font-size: 24px;
            font-weight: bold;
            color: #007bff;
        }
        .stat-label {
            color: #666;
            margin-top: 5px;
        }
        .controls {
            margin-bottom: 20px;
            padding: 15px;
            background: #e9ecef;
            border-radius: 5px;
            display: flex;
            align-items: center;
            gap: 15px;
            flex-wrap: wrap;
        }
        .controls input, .controls select, .controls button {
            padding: 8px 12px;
            border: 1px solid #ccc;
            border-radius: 3px;
        }
        .controls button {
            background: #007bff;
            color: white;
            cursor: pointer;
        }
        .controls button:hover {
            background: #0056b3;
        }
        .pagination {
            text-align: center;
            margin: 20px 0;
        }
        .pagination button {
            margin: 0 5px;
            padding: 8px 12px;
            border: 1px solid #ccc;
            background: white;
            cursor: pointer;
            border-radius: 3px;
        }
        .pagination button:hover {
            background: #f0f0f0;
        }
        .pagination button.active {
            background: #007bff;
            color: white;
        }
        .pagination button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .item {
            border: 1px solid #ddd;
            margin-bottom: 20px;
            padding: 15px;
            border-radius: 5px;
            background: #fafafa;
        }
        .item-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            padding-bottom: 10px;
            border-bottom: 1px solid #eee;
        }
        .item-id {
            font-family: monospace;
            font-size: 12px;
            color: #666;
        }
        .item-language {
            background: #007bff;
            color: white;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 12px;
        }
        .query {
            margin: 10px 0;
            padding: 10px;
            background: white;
            border-left: 4px solid #007bff;
            line-height: 1.5;
        }
        .image-container {
            text-align: center;
            margin-top: 15px;
        }
        .image-container img {
            max-width: 100%;
            max-height: 400px;
            border: 1px solid #ddd;
            border-radius: 5px;
            cursor: pointer;
        }
        .no-image {
            color: #999;
            font-style: italic;
            padding: 20px;
            text-align: center;
            border: 1px dashed #ccc;
            border-radius: 5px;
        }
        .loading {
            text-align: center;
            padding: 20px;
            color: #666;
        }
        .error {
            color: red;
            text-align: center;
            padding: 20px;
            background: #ffe6e6;
            border-radius: 5px;
            margin-bottom: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Parquet Data Viewer</h1>
            <p>View query-image pairs from your parquet files</p>
        </div>

        <div class="stats" id="stats">
            <div class="stat-item">
                <div class="stat-number" id="totalItems">-</div>
                <div class="stat-label">Total Items</div>
            </div>
            <div class="stat-item">
                <div class="stat-number" id="withImages">-</div>
                <div class="stat-label">Est. With Images</div>
            </div>
            <div class="stat-item">
                <div class="stat-number" id="languages">-</div>
                <div class="stat-label">Languages</div>
            </div>
        </div>

        <div class="controls">
            <label>Search: <input type="text" id="searchInput" placeholder="Search queries..." /></label>
            <label>Items per page: 
                <select id="itemsPerPage">
                    <option value="5">5</option>
                    <option value="10" selected>10</option>
                    <option value="20">20</option>
                    <option value="50">50</option>
                </select>
            </label>
            <button onclick="applyFilters()">Apply</button>
            <button onclick="clearFilters()">Clear</button>
        </div>

        <div class="pagination" id="pagination"></div>
        
        <div id="content" class="loading">Loading data...</div>

        <div class="pagination" id="pagination-bottom"></div>
    </div>

    <script>
        let currentPage = 1;
        let totalPages = 1;
        let currentSearch = '';
        let itemsPerPage = 10;

        async function loadStats() {
            try {
                const response = await fetch('/api/stats');
                const stats = await response.json();
                
                document.getElementById('totalItems').textContent = stats.total_items;
                document.getElementById('withImages').textContent = stats.estimated_with_images;
                document.getElementById('languages').textContent = stats.languages.length;
            } catch (error) {
                console.error('Error loading stats:', error);
            }
        }

        async function loadData(page = 1, search = '', items_per_page = 10) {
            try {
                const params = new URLSearchParams({
                    page: page,
                    search: search,
                    items_per_page: items_per_page
                });
                
                const response = await fetch(`/api/data?${params}`);
                const data = await response.json();
                
                if (data.error) {
                    document.getElementById('content').innerHTML = 
                        `<div class="error">${data.error}</div>`;
                    return;
                }
                
                renderData(data.items);
                updatePagination(data.current_page, data.total_pages);
                
            } catch (error) {
                console.error('Error loading data:', error);
                document.getElementById('content').innerHTML = 
                    '<div class="error">Error loading data</div>';
            }
        }

        function renderData(items) {
            const content = document.getElementById('content');
            
            if (items.length === 0) {
                content.innerHTML = '<p style="text-align: center; color: #999; padding: 40px;">No items found.</p>';
                return;
            }

            let html = '';
            items.forEach((item, index) => {
                html += `
                    <div class="item">
                        <div class="item-header">
                            <div class="item-id">ID: ${item.id}</div>
                            ${item.language ? `<div class="item-language">${item.language}</div>` : ''}
                        </div>
                        <div class="query">
                            <strong>Query:</strong> ${item.query || 'No query available'}
                        </div>
                        <div class="image-container">
                            ${item.has_image ? 
                                `<img src="/api/image/${item.index}" alt="Query image" onclick="window.open('/api/image/${item.index}', '_blank')" />` : 
                                '<div class="no-image">No image available</div>'
                            }
                        </div>
                    </div>
                `;
            });
            content.innerHTML = html;
        }

        function updatePagination(current, total) {
            currentPage = current;
            totalPages = total;
            
            const paginationHTML = createPaginationHTML(current, total);
            document.getElementById('pagination').innerHTML = paginationHTML;
            document.getElementById('pagination-bottom').innerHTML = paginationHTML;
        }

        function createPaginationHTML(current, total) {
            if (total <= 1) return '';
            
            let html = '';
            
            // Previous button
            html += `<button onclick="changePage(${current - 1})" ${current <= 1 ? 'disabled' : ''}>&lt; Prev</button>`;
            
            // Page numbers
            for (let i = Math.max(1, current - 2); i <= Math.min(total, current + 2); i++) {
                html += `<button onclick="changePage(${i})" ${i === current ? 'class="active"' : ''}>${i}</button>`;
            }
            
            if (current + 2 < total) {
                html += '<span>...</span>';
                html += `<button onclick="changePage(${total})">${total}</button>`;
            }
            
            // Next button
            html += `<button onclick="changePage(${current + 1})" ${current >= total ? 'disabled' : ''}>Next &gt;</button>`;
            
            return html;
        }

        function changePage(page) {
            if (page < 1 || page > totalPages) return;
            loadData(page, currentSearch, itemsPerPage);
        }

        function applyFilters() {
            currentSearch = document.getElementById('searchInput').value;
            itemsPerPage = parseInt(document.getElementById('itemsPerPage').value);
            loadData(1, currentSearch, itemsPerPage);
        }

        function clearFilters() {
            document.getElementById('searchInput').value = '';
            document.getElementById('itemsPerPage').value = '10';
            currentSearch = '';
            itemsPerPage = 10;
            loadData(1, currentSearch, itemsPerPage);
        }

        // Enter key support for search
        document.getElementById('searchInput').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                applyFilters();
            }
        });

        // Initialize
        loadStats();
        loadData();
    </script>
</body>
</html>
    '''

@app.route('/api/stats')
def get_stats():
    """Return dataset statistics"""
    global dataset_info
    return jsonify(dataset_info)

@app.route('/api/data')
def get_data():
    """Return paginated data"""
    global dataset
    
    if dataset is None:
        return jsonify({'error': 'No dataset loaded'})
    
    page = int(request.args.get('page', 1))
    search = request.args.get('search', '').lower()
    items_per_page = int(request.args.get('items_per_page', 10))
    
    # Get all matching items
    matching_items = []
    for i in range(len(dataset)):
        item = dataset[i]
        
        # Apply search filter
        if search and search not in (item.get('query', '') or '').lower():
            continue
        
        # Check if item has image
        has_image = item.get('image') is not None and hasattr(item.get('image'), 'save')
        
        matching_items.append({
            'index': i,  # Original index for image serving
            'id': item.get('id', f'item_{i}'),
            'query': item.get('query', ''),
            'language': item.get('language', ''),
            'has_image': has_image
        })
    
    # Pagination
    total_items = len(matching_items)
    total_pages = max(1, (total_items + items_per_page - 1) // items_per_page)
    
    start_idx = (page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    page_items = matching_items[start_idx:end_idx]
    
    return jsonify({
        'items': page_items,
        'current_page': page,
        'total_pages': total_pages,
        'total_items': total_items
    })

@app.route('/api/image/<int:index>')
def get_image(index):
    """Serve image by index"""
    global dataset
    
    if dataset is None or index >= len(dataset):
        return "Image not found", 404
    
    item = dataset[index]
    image = item.get('image')
    
    if image is None or not hasattr(image, 'save'):
        return "No image", 404
    
    # Convert PIL image to bytes
    img_buffer = io.BytesIO()
    image.save(img_buffer, format='JPEG')
    img_buffer.seek(0)
    
    return send_file(img_buffer, mimetype='image/jpeg')

def open_browser():
    """Open browser after a short delay"""
    time.sleep(1.5)
    webbrowser.open('http://localhost:5000')

def main():
    parser = argparse.ArgumentParser(description='Serve parquet data via web interface')
    parser.add_argument('parquet_file', help='Path to the parquet file')
    parser.add_argument('-p', '--port', type=int, default=5000, help='Port to serve on')
    parser.add_argument('--no-browser', action='store_true', help='Don\'t open browser automatically')
    
    args = parser.parse_args()
    
    # Load the parquet file
    if not load_parquet_file(args.parquet_file):
        print("Failed to load parquet file")
        return
    
    print(f"\n🚀 Starting Parquet Viewer server...")
    print(f"📁 Dataset: {args.parquet_file}")
    print(f"🌐 Server: http://localhost:{args.port}")
    print(f"📊 Items: {dataset_info['total_items']}")
    print("\nPress Ctrl+C to stop the server")
    
    # Open browser in background thread
    if not args.no_browser:
        browser_thread = threading.Thread(target=open_browser)
        browser_thread.daemon = True
        browser_thread.start()
    
    # Start the Flask server
    app.run(host='localhost', port=args.port, debug=False)

if __name__ == "__main__":
    main()
