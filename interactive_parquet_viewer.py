#!/usr/bin/env python3
"""
Interactive Parquet Viewer with Answer Editor
Allows you to view parquet data, answer queries, and save responses back to the dataset
"""

from flask import Flask, render_template, jsonify, send_file, request
from datasets import Dataset, Features, Value, Image
import io
import json
import argparse
import webbrowser
import threading
import time
from pathlib import Path
import uuid

app = Flask(__name__)

# Global variables
dataset = None
dataset_info = {}
answers = {}  # Store answers by item index
original_parquet_path = None

def load_parquet_file(parquet_path):
    """Load parquet file into memory"""
    global dataset, dataset_info, original_parquet_path, answers
    
    original_parquet_path = parquet_path
    print(f"Loading parquet file: {parquet_path}")
    dataset = Dataset.from_parquet(parquet_path)
    
    # Pre-load existing answers if they exist in the dataset
    if 'answer' in dataset.column_names:
        for i, item in enumerate(dataset):
            answer = item.get('answer', '')
            if answer and answer.strip():
                answers[i] = answer
        print(f"Pre-loaded {len(answers)} existing answers from dataset")
    
    # Calculate some stats
    total_items = len(dataset)
    with_images = 0
    languages = set()
    
    # Sample first 100 items to get stats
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
    """Serve the main HTML page with answer editing capability"""
    return '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Interactive Parquet Viewer & Answer Editor</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1400px;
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
        .save-controls {
            margin-bottom: 20px;
            padding: 15px;
            background: #d4edda;
            border: 1px solid #c3e6cb;
            border-radius: 5px;
            display: flex;
            align-items: center;
            gap: 15px;
        }
        .save-controls button {
            padding: 8px 16px;
            border: 1px solid #28a745;
            background: #28a745;
            color: white;
            border-radius: 3px;
            cursor: pointer;
            font-weight: bold;
        }
        .save-controls button:hover {
            background: #218838;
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
            margin-bottom: 30px;
            padding: 20px;
            border-radius: 5px;
            background: #fafafa;
        }
        .item.answered {
            border-left: 4px solid #28a745;
            background: #f8fff9;
        }
        .item-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #eee;
        }
        .item-id {
            font-family: monospace;
            font-size: 12px;
            color: #666;
        }
        .item-status {
            display: flex;
            gap: 10px;
            align-items: center;
        }
        .item-language {
            background: #007bff;
            color: white;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 12px;
        }
        .status-badge {
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 12px;
            font-weight: bold;
        }
        .status-answered {
            background: #28a745;
            color: white;
        }
        .status-unanswered {
            background: #dc3545;
            color: white;
        }
        .query {
            margin: 15px 0;
            padding: 15px;
            background: white;
            border-left: 4px solid #007bff;
            line-height: 1.6;
            font-size: 16px;
        }
        .answer-section {
            margin: 20px 0;
            padding: 15px;
            background: #fff;
            border: 1px solid #ddd;
            border-radius: 5px;
        }
        .answer-section h4 {
            margin: 0 0 10px 0;
            color: #333;
        }
        .answer-textarea {
            width: 100%;
            min-height: 120px;
            padding: 12px;
            border: 1px solid #ccc;
            border-radius: 3px;
            resize: vertical;
            font-family: inherit;
            line-height: 1.5;
        }
        .answer-textarea:focus {
            outline: none;
            border-color: #007bff;
            box-shadow: 0 0 5px rgba(0,123,255,0.3);
        }
        .answer-controls {
            margin-top: 10px;
            display: flex;
            gap: 10px;
        }
        .answer-controls button {
            padding: 6px 12px;
            border: 1px solid #ccc;
            border-radius: 3px;
            cursor: pointer;
        }
        .btn-save {
            background: #28a745;
            color: white;
            border-color: #28a745;
        }
        .btn-save:hover {
            background: #218838;
        }
        .btn-clear {
            background: #dc3545;
            color: white;
            border-color: #dc3545;
        }
        .btn-clear:hover {
            background: #c82333;
        }
        .image-container {
            text-align: center;
            margin-top: 20px;
        }
        .image-container img {
            max-width: 100%;
            max-height: 500px;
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
        .success {
            color: green;
            text-align: center;
            padding: 15px;
            background: #d4edda;
            border-radius: 5px;
            margin-bottom: 20px;
        }
        .progress-bar {
            width: 100%;
            height: 20px;
            background: #e9ecef;
            border-radius: 10px;
            overflow: hidden;
            margin: 10px 0;
        }
        .progress-fill {
            height: 100%;
            background: #28a745;
            transition: width 0.3s ease;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Interactive Parquet Viewer & Answer Editor</h1>
            <p>View queries, provide answers, and save your progress</p>
        </div>

        <div class="stats" id="stats">
            <div class="stat-item">
                <div class="stat-number" id="totalItems">-</div>
                <div class="stat-label">Total Items</div>
            </div>
            <div class="stat-item">
                <div class="stat-number" id="answeredItems">0</div>
                <div class="stat-label">Answered</div>
            </div>
            <div class="stat-item">
                <div class="stat-number" id="progressPercent">0%</div>
                <div class="stat-label">Progress</div>
            </div>
        </div>

        <div class="progress-bar">
            <div class="progress-fill" id="progressFill" style="width: 0%"></div>
        </div>

        <div class="save-controls">
            <span><strong>Save Progress:</strong></span>
            <button onclick="saveAllAnswers()">💾 Save All Answers to Dataset</button>
            <button onclick="exportAnswers()">📁 Export Answers as JSON</button>
            <span id="saveStatus" style="margin-left: 10px;"></span>
        </div>

        <div class="controls">
            <label>Search: <input type="text" id="searchInput" placeholder="Search queries..." /></label>
            <label>Items per page: 
                <select id="itemsPerPage">
                    <option value="5" selected>5</option>
                    <option value="10">10</option>
                    <option value="20">20</option>
                </select>
            </label>
            <label>Filter: 
                <select id="filterType">
                    <option value="all">All Items</option>
                    <option value="answered">Answered Only</option>
                    <option value="unanswered">Unanswered Only</option>
                </select>
            </label>
            <button onclick="applyFilters()">Apply</button>
            <button onclick="clearFilters()">Clear</button>
        </div>

        <div class="pagination" id="pagination"></div>
        
        <div id="message"></div>
        <div id="content" class="loading">Loading data...</div>

        <div class="pagination" id="pagination-bottom"></div>
    </div>

    <script>
        let currentPage = 1;
        let totalPages = 1;
        let currentSearch = '';
        let filterType = 'all';
        let itemsPerPage = 5;
        let answers = {};
        let totalAnswered = 0;
        let totalItems = 0;

        function showMessage(message, type = 'success') {
            const messageDiv = document.getElementById('message');
            messageDiv.className = type;
            messageDiv.textContent = message;
            messageDiv.style.display = 'block';
            setTimeout(() => {
                messageDiv.style.display = 'none';
            }, 3000);
        }

        async function loadStats() {
            try {
                const response = await fetch('/api/stats');
                const stats = await response.json();
                
                totalItems = stats.total_items;
                document.getElementById('totalItems').textContent = totalItems;
                updateProgressDisplay();
            } catch (error) {
                console.error('Error loading stats:', error);
            }
        }

        function updateProgressDisplay() {
            document.getElementById('answeredItems').textContent = totalAnswered;
            const progressPercent = totalItems > 0 ? Math.round((totalAnswered / totalItems) * 100) : 0;
            document.getElementById('progressPercent').textContent = progressPercent + '%';
            document.getElementById('progressFill').style.width = progressPercent + '%';
        }

        async function loadData(page = 1, search = '', filter = 'all', items_per_page = 5) {
            try {
                const params = new URLSearchParams({
                    page: page,
                    search: search,
                    filter: filter,
                    items_per_page: items_per_page
                });
                
                const response = await fetch(`/api/data?${params}`);
                const data = await response.json();
                
                if (data.error) {
                    document.getElementById('content').innerHTML = 
                        `<div class="error">${data.error}</div>`;
                    return;
                }
                
                // Load existing answers for the current page
                for (const item of data.items) {
                    if (item.has_answer && !answers[item.index]) {
                        // Fetch the existing answer from server
                        try {
                            const answerResponse = await fetch(`/api/get_answer/${item.index}`);
                            const answerData = await answerResponse.json();
                            if (answerData.success && answerData.answer) {
                                answers[item.index] = answerData.answer;
                            }
                        } catch (e) {
                            console.error('Error loading existing answer:', e);
                        }
                    }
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
                const hasAnswer = answers[item.index] && answers[item.index].trim() !== '';
                const answerText = answers[item.index] || '';
                
                html += `
                    <div class="item ${hasAnswer ? 'answered' : ''}">
                        <div class="item-header">
                            <div class="item-id">ID: ${item.id} | Index: ${item.index}</div>
                            <div class="item-status">
                                ${item.language ? `<div class="item-language">${item.language}</div>` : ''}
                                <div class="status-badge ${hasAnswer ? 'status-answered' : 'status-unanswered'}">
                                    ${hasAnswer ? 'ANSWERED' : 'UNANSWERED'}
                                </div>
                            </div>
                        </div>
                        <div class="query">
                            <strong>Query:</strong> ${item.query || 'No query available'}
                        </div>
                        <div class="answer-section">
                            <h4>Your Answer:</h4>
                            <textarea 
                                class="answer-textarea" 
                                id="answer_${item.index}"
                                placeholder="Type your answer here..."
                            >${answerText}</textarea>
                            <div class="answer-controls">
                                <button class="btn-save" onclick="saveAnswer(${item.index})">💾 Save Answer</button>
                                <button class="btn-clear" onclick="clearAnswer(${item.index})">🗑️ Clear</button>
                            </div>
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

        async function saveAnswer(index) {
            const textarea = document.getElementById(`answer_${index}`);
            const answer = textarea.value.trim();
            
            try {
                const response = await fetch('/api/save_answer', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        index: index,
                        answer: answer
                    })
                });
                
                const result = await response.json();
                
                if (result.success) {
                    answers[index] = answer;
                    
                    // Update answered count
                    const wasAnswered = Object.values(answers).filter(a => a && a.trim() !== '').length > totalAnswered;
                    if (answer && !answers[index]) {
                        totalAnswered++;
                    } else if (!answer && answers[index]) {
                        totalAnswered--;
                    }
                    
                    // Recalculate total answered
                    totalAnswered = Object.values(answers).filter(a => a && a.trim() !== '').length;
                    updateProgressDisplay();
                    
                    // Update item appearance
                    const item = textarea.closest('.item');
                    if (answer) {
                        item.classList.add('answered');
                        item.querySelector('.status-badge').textContent = 'ANSWERED';
                        item.querySelector('.status-badge').className = 'status-badge status-answered';
                    } else {
                        item.classList.remove('answered');
                        item.querySelector('.status-badge').textContent = 'UNANSWERED';
                        item.querySelector('.status-badge').className = 'status-badge status-unanswered';
                    }
                    
                    showMessage(answer ? 'Answer saved!' : 'Answer cleared!', 'success');
                } else {
                    showMessage('Error saving answer: ' + result.error, 'error');
                }
            } catch (error) {
                console.error('Error saving answer:', error);
                showMessage('Error saving answer', 'error');
            }
        }

        function clearAnswer(index) {
            const textarea = document.getElementById(`answer_${index}`);
            textarea.value = '';
            saveAnswer(index);
        }

        async function saveAllAnswers() {
            try {
                const response = await fetch('/api/save_dataset', {
                    method: 'POST'
                });
                
                const result = await response.json();
                
                if (result.success) {
                    showMessage(`Dataset saved! ${result.saved_path}`, 'success');
                } else {
                    showMessage('Error saving dataset: ' + result.error, 'error');
                }
            } catch (error) {
                console.error('Error saving dataset:', error);
                showMessage('Error saving dataset', 'error');
            }
        }

        async function exportAnswers() {
            try {
                const response = await fetch('/api/export_answers');
                const blob = await response.blob();
                
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'answers.json';
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                
                showMessage('Answers exported!', 'success');
            } catch (error) {
                console.error('Error exporting answers:', error);
                showMessage('Error exporting answers', 'error');
            }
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
            
            html += `<button onclick="changePage(${current - 1})" ${current <= 1 ? 'disabled' : ''}>&lt; Prev</button>`;
            
            for (let i = Math.max(1, current - 2); i <= Math.min(total, current + 2); i++) {
                html += `<button onclick="changePage(${i})" ${i === current ? 'class="active"' : ''}>${i}</button>`;
            }
            
            if (current + 2 < total) {
                html += '<span>...</span>';
                html += `<button onclick="changePage(${total})">${total}</button>`;
            }
            
            html += `<button onclick="changePage(${current + 1})" ${current >= total ? 'disabled' : ''}>Next &gt;</button>`;
            
            return html;
        }

        function changePage(page) {
            if (page < 1 || page > totalPages) return;
            loadData(page, currentSearch, filterType, itemsPerPage);
        }

        function applyFilters() {
            currentSearch = document.getElementById('searchInput').value;
            filterType = document.getElementById('filterType').value;
            itemsPerPage = parseInt(document.getElementById('itemsPerPage').value);
            loadData(1, currentSearch, filterType, itemsPerPage);
        }

        function clearFilters() {
            document.getElementById('searchInput').value = '';
            document.getElementById('filterType').value = 'all';
            document.getElementById('itemsPerPage').value = '5';
            currentSearch = '';
            filterType = 'all';
            itemsPerPage = 5;
            loadData(1, currentSearch, filterType, itemsPerPage);
        }

        // Enter key support for search
        document.getElementById('searchInput').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                applyFilters();
            }
        });

        // Auto-save functionality
        let autoSaveTimeout;
        function setupAutoSave(index) {
            clearTimeout(autoSaveTimeout);
            autoSaveTimeout = setTimeout(() => {
                saveAnswer(index);
            }, 2000); // Auto-save after 2 seconds of inactivity
        }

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
    global dataset_info, answers
    
    # Add answer statistics
    answered_count = len([a for a in answers.values() if a and a.strip()])
    dataset_info['answered_items'] = answered_count
    
    return jsonify(dataset_info)

@app.route('/api/data')
def get_data():
    """Return paginated data with answer filtering"""
    global dataset, answers
    
    if dataset is None:
        return jsonify({'error': 'No dataset loaded'})
    
    page = int(request.args.get('page', 1))
    search = request.args.get('search', '').lower()
    filter_type = request.args.get('filter', 'all')
    items_per_page = int(request.args.get('items_per_page', 5))
    
    # Get all matching items
    matching_items = []
    for i in range(len(dataset)):
        item = dataset[i]
        
        # Apply search filter
        query_text = (item.get('query', '') or '').lower()
        if search and search not in query_text:
            continue
        
        # Apply answer filter
        has_answer = i in answers and answers[i] and answers[i].strip()
        if filter_type == 'answered' and not has_answer:
            continue
        elif filter_type == 'unanswered' and has_answer:
            continue
        
        # Check if item has image
        has_image = item.get('image') is not None and hasattr(item.get('image'), 'save')
        
        matching_items.append({
            'index': i,  # Original index for image serving and answer storage
            'id': item.get('id', f'item_{i}'),
            'query': item.get('query', ''),
            'language': item.get('language', ''),
            'has_image': has_image,
            'has_answer': has_answer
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

@app.route('/api/get_answer/<int:index>')
def get_answer(index):
    """Get existing answer for an item"""
    global answers
    
    try:
        answer = answers.get(index, '')
        return jsonify({'success': True, 'answer': answer})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/save_answer', methods=['POST'])
def save_answer():
    """Save an answer for a specific item"""
    global answers
    
    try:
        data = request.get_json()
        index = data.get('index')
        answer = data.get('answer', '')
        
        if index is None:
            return jsonify({'success': False, 'error': 'No index provided'})
        
        answers[index] = answer
        
        return jsonify({'success': True})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/save_dataset', methods=['POST'])
def save_dataset():
    """Save the dataset with answers included"""
    global dataset, answers, original_parquet_path
    
    try:
        if dataset is None:
            return jsonify({'success': False, 'error': 'No dataset loaded'})
        
        # Create new dataset with answers
        new_data = []
        for i in range(len(dataset)):
            item = dict(dataset[i])  # Convert to regular dict
            item['answer'] = answers.get(i, '')  # Add answer field
            new_data.append(item)
        
        # Create new features schema including answer
        original_features = dataset.features
        new_features = Features({
            **original_features,
            'answer': Value('string')
        })
        
        # Create new dataset
        new_dataset = Dataset.from_list(new_data, features=new_features)
        
        # Save with timestamp
        original_path = Path(original_parquet_path)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        new_filename = f"{original_path.stem}_with_answers_{timestamp}.parquet"
        save_path = original_path.parent / new_filename
        
        new_dataset.to_parquet(str(save_path))
        
        answered_count = len([a for a in answers.values() if a and a.strip()])
        
        return jsonify({
            'success': True, 
            'saved_path': str(save_path),
            'total_items': len(new_data),
            'answered_items': answered_count
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/export_answers')
def export_answers():
    """Export only the answers as JSON"""
    global answers, dataset
    
    try:
        # Create export data with more context
        export_data = []
        for index, answer in answers.items():
            if answer and answer.strip():  # Only export non-empty answers
                item = dataset[index] if dataset and index < len(dataset) else {}
                export_data.append({
                    'index': index,
                    'id': item.get('id', f'item_{index}'),
                    'query': item.get('query', ''),
                    'answer': answer,
                    'language': item.get('language', '')
                })
        
        # Sort by index
        export_data.sort(key=lambda x: x['index'])
        
        # Create JSON response
        json_data = json.dumps(export_data, indent=2, ensure_ascii=False)
        
        # Return as file download
        return app.response_class(
            json_data,
            mimetype='application/json',
            headers={'Content-Disposition': 'attachment; filename=answers.json'}
        )
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

def main():
    parser = argparse.ArgumentParser(description='Interactive parquet viewer with answer editing')
    parser.add_argument('parquet_file', help='Path to the parquet file')
    parser.add_argument('-p', '--port', type=int, default=5000, help='Port to serve on')
    parser.add_argument('--no-browser', action='store_true', help='Don\'t open browser automatically')
    
    args = parser.parse_args()
    
    # Load the parquet file
    if not load_parquet_file(args.parquet_file):
        print("Failed to load parquet file")
        return
    
    print(f"\n🚀 Starting Interactive Parquet Viewer...")
    print(f"📁 Dataset: {args.parquet_file}")
    print(f"🌐 Server: http://localhost:{args.port}")
    print(f"📊 Items: {dataset_info['total_items']}")
    print(f"✏️  Features: View, Answer, and Save!")
    print("\nPress Ctrl+C to stop the server")
    
    # Open browser in background thread
    if not args.no_browser:
        def open_browser():
            time.sleep(1.5)
            webbrowser.open(f'http://localhost:{args.port}')
        
        browser_thread = threading.Thread(target=open_browser)
        browser_thread.daemon = True
        browser_thread.start()
    
    # Start the Flask server
    app.run(host='localhost', port=args.port, debug=False)

if __name__ == "__main__":
    main()
