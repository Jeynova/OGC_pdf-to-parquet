#!/usr/bin/env python3
"""
Query Analysis Tool
Analyze the types of queries in your parquet dataset to help decide answering strategy
"""

from datasets import Dataset
from collections import Counter
import re
import argparse
from pathlib import Path


def analyze_queries(parquet_path, sample_size=None):
    """
    Analyze the queries in the parquet dataset
    """
    print(f"Loading dataset from: {parquet_path}")
    dataset = Dataset.from_parquet(parquet_path)
    
    total_items = len(dataset)
    print(f"Total items in dataset: {total_items}")
    
    # Sample if requested
    if sample_size and sample_size < total_items:
        print(f"Analyzing sample of {sample_size} items...")
        items_to_analyze = sample_size
    else:
        items_to_analyze = total_items
        print("Analyzing all items...")
    
    queries = []
    query_lengths = []
    languages = []
    
    # Extract all queries
    for i in range(items_to_analyze):
        item = dataset[i]
        query = item.get('query', '')
        language = item.get('language', '')
        
        if query:
            queries.append(query.strip())
            query_lengths.append(len(query.split()))
        
        if language:
            languages.append(language)
    
    print(f"\n📊 QUERY ANALYSIS RESULTS")
    print("=" * 50)
    
    # Basic stats
    print(f"Total queries: {len(queries)}")
    print(f"Empty queries: {total_items - len(queries)}")
    print(f"Average query length: {sum(query_lengths) / len(query_lengths):.1f} words" if query_lengths else "N/A")
    print(f"Max query length: {max(query_lengths)} words" if query_lengths else "N/A")
    print(f"Min query length: {min(query_lengths)} words" if query_lengths else "N/A")
    
    # Language distribution
    if languages:
        lang_counter = Counter(languages)
        print(f"\n🌍 LANGUAGES:")
        for lang, count in lang_counter.most_common():
            print(f"  {lang}: {count} ({count/len(languages)*100:.1f}%)")
    
    # Query type analysis
    print(f"\n❓ QUERY TYPES:")
    question_patterns = {
        'What': r'\bwhat\b',
        'How': r'\bhow\b',
        'Why': r'\bwhy\b',
        'Where': r'\bwhere\b',
        'When': r'\bwhen\b',
        'Who': r'\bwho\b',
        'Which': r'\bwhich\b',
        'Describe': r'\bdescribe\b',
        'Explain': r'\bexplain\b',
        'Show': r'\bshow\b',
        'Tell': r'\btell\b',
        'List': r'\blist\b',
        'Identify': r'\bidentify\b',
    }
    
    query_types = Counter()
    for query in queries:
        query_lower = query.lower()
        for qtype, pattern in question_patterns.items():
            if re.search(pattern, query_lower):
                query_types[qtype] += 1
    
    for qtype, count in query_types.most_common():
        percentage = count / len(queries) * 100
        print(f"  {qtype}: {count} ({percentage:.1f}%)")
    
    # Find unique vs similar queries
    print(f"\n🔍 QUERY DIVERSITY:")
    unique_queries = set(queries)
    print(f"Unique queries: {len(unique_queries)} ({len(unique_queries)/len(queries)*100:.1f}%)")
    print(f"Duplicated queries: {len(queries) - len(unique_queries)}")
    
    # Most common queries
    if len(queries) != len(unique_queries):
        print(f"\n🔄 MOST COMMON QUERIES:")
        query_counter = Counter(queries)
        for query, count in query_counter.most_common(10):
            if count > 1:
                print(f"  [{count}x] {query[:80]}{'...' if len(query) > 80 else ''}")
    
    # Sample of different query types
    print(f"\n📝 SAMPLE QUERIES BY TYPE:")
    samples_shown = set()
    for qtype, pattern in question_patterns.items():
        if qtype in query_types:
            for query in queries[:50]:  # Check first 50 queries
                if re.search(pattern, query.lower()) and query not in samples_shown:
                    print(f"  {qtype}: {query[:100]}{'...' if len(query) > 100 else ''}")
                    samples_shown.add(query)
                    break
    
    return {
        'total_items': total_items,
        'total_queries': len(queries),
        'unique_queries': len(unique_queries),
        'duplicate_queries': len(queries) - len(unique_queries),
        'query_types': dict(query_types),
        'languages': dict(Counter(languages)) if languages else {},
        'avg_query_length': sum(query_lengths) / len(query_lengths) if query_lengths else 0
    }


def suggest_strategy(analysis_results):
    """
    Suggest an answering strategy based on the analysis
    """
    print(f"\n🎯 RECOMMENDED STRATEGY")
    print("=" * 50)
    
    total_queries = analysis_results['total_queries']
    unique_queries = analysis_results['unique_queries']
    duplicate_queries = analysis_results['duplicate_queries']
    
    if duplicate_queries > total_queries * 0.3:  # More than 30% duplicates
        print("✅ HIGH EFFICIENCY APPROACH:")
        print("   - You have many duplicate queries!")
        print(f"   - Answer only {unique_queries} unique queries instead of {total_queries}")
        print(f"   - This saves you {duplicate_queries} answers ({duplicate_queries/total_queries*100:.1f}%)")
        print("   - Use the web viewer to identify and group duplicates")
    
    if unique_queries > 200:
        print("⚡ SAMPLING APPROACH:")
        print("   - You have many unique queries")
        print("   - Consider answering a representative sample (e.g., 100-200 queries)")
        print("   - Focus on the most common query types")
        print("   - Use stratified sampling to cover all question types")
    
    # Query type recommendations
    query_types = analysis_results['query_types']
    if query_types:
        most_common_type = max(query_types, key=query_types.get)
        print(f"\n📊 PRIORITIZATION:")
        print(f"   - Most common query type: '{most_common_type}' ({query_types[most_common_type]} queries)")
        print("   - Start with the most frequent query types")
        print("   - This gives you the biggest impact for your effort")
    
    print(f"\n🛠️ PRACTICAL STEPS:")
    print("   1. Use the web viewer to browse queries")
    print("   2. Group similar queries together")
    print("   3. Create templates for common question types")
    print("   4. Answer unique queries first")
    print("   5. Apply templates to similar queries")


def main():
    parser = argparse.ArgumentParser(description='Analyze queries in parquet dataset')
    parser.add_argument('parquet_file', help='Path to the parquet file')
    parser.add_argument('-s', '--sample', type=int, help='Sample size for analysis (default: analyze all)')
    
    args = parser.parse_args()
    
    if not Path(args.parquet_file).exists():
        print(f"Error: File '{args.parquet_file}' not found")
        return
    
    analysis_results = analyze_queries(args.parquet_file, args.sample)
    suggest_strategy(analysis_results)
    
    print(f"\n💡 TIP: Use the web viewer (http://localhost:5000) to explore your data visually!")


if __name__ == "__main__":
    main()
