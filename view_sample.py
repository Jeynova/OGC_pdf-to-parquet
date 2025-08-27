#!/usr/bin/env python3
"""
Simple Parquet Viewer for Stratified Sample
Shows the questions and generated answers directly from the parquet file
"""

from datasets import Dataset
import argparse
from pathlib import Path


def display_sample_content(parquet_path, max_items=10):
    """Display the content of the stratified sample parquet file"""
    
    print(f"Loading dataset from: {parquet_path}")
    dataset = Dataset.from_parquet(parquet_path)
    
    print(f"\n📊 DATASET INFO:")
    print(f"Total items: {len(dataset)}")
    print(f"Columns: {dataset.column_names}")
    
    print(f"\n📝 SAMPLE CONTENT (first {max_items} items):")
    print("=" * 80)
    
    for i in range(min(max_items, len(dataset))):
        item = dataset[i]
        
        print(f"\n[{i+1}/{len(dataset)}] Item #{item.get('original_index', i)}")
        print(f"Category: {item.get('category', 'N/A').upper()}")
        print(f"ID: {item.get('id', 'N/A')}")
        
        print(f"\n🔍 QUERY:")
        print(f"   {item.get('query', 'No query')}")
        
        answer = item.get('answer', '')
        if answer:
            print(f"\n✅ ANSWER:")
            # Truncate long answers for display
            if len(answer) > 200:
                print(f"   {answer[:200]}...")
                print(f"   [Answer truncated - full length: {len(answer)} characters]")
            else:
                print(f"   {answer}")
        else:
            print(f"\n❌ NO ANSWER")
        
        print("-" * 80)
    
    # Summary statistics
    answered_count = sum(1 for item in dataset if item.get('answer', '').strip())
    
    print(f"\n📈 SUMMARY:")
    print(f"Items with answers: {answered_count}/{len(dataset)} ({answered_count/len(dataset)*100:.1f}%)")
    
    # Category breakdown
    categories = {}
    for item in dataset:
        cat = item.get('category', 'unknown')
        if cat not in categories:
            categories[cat] = {'total': 0, 'answered': 0}
        categories[cat]['total'] += 1
        if item.get('answer', '').strip():
            categories[cat]['answered'] += 1
    
    print(f"\n📊 BY CATEGORY:")
    for cat, stats in categories.items():
        print(f"  {cat.upper()}: {stats['answered']}/{stats['total']} answered")
    
    return dataset


def interactive_browser(dataset):
    """Simple interactive browser for the dataset"""
    
    print(f"\n🔍 INTERACTIVE BROWSER")
    print("Commands: 'n' (next), 'p' (previous), 'q' (quit), number (go to item)")
    
    current_index = 0
    
    while True:
        if 0 <= current_index < len(dataset):
            item = dataset[current_index]
            
            print(f"\n{'='*60}")
            print(f"Item {current_index + 1}/{len(dataset)} - Original Index: {item.get('original_index', 'N/A')}")
            print(f"Category: {item.get('category', 'N/A').upper()}")
            print(f"{'='*60}")
            
            print(f"\n🔍 QUERY:")
            print(f"{item.get('query', 'No query')}")
            
            answer = item.get('answer', '')
            if answer:
                print(f"\n✅ ANSWER:")
                print(f"{answer}")
            else:
                print(f"\n❌ NO ANSWER AVAILABLE")
        
        print(f"\n[{current_index + 1}/{len(dataset)}] Command: ", end="")
        try:
            command = input().strip().lower()
            
            if command == 'q':
                break
            elif command == 'n':
                current_index = min(current_index + 1, len(dataset) - 1)
            elif command == 'p':
                current_index = max(current_index - 1, 0)
            elif command.isdigit():
                new_index = int(command) - 1
                if 0 <= new_index < len(dataset):
                    current_index = new_index
                else:
                    print(f"Invalid item number. Range: 1-{len(dataset)}")
            else:
                print("Commands: 'n' (next), 'p' (previous), 'q' (quit), or item number")
                
        except KeyboardInterrupt:
            break
    
    print("\nBye!")


def main():
    parser = argparse.ArgumentParser(description='View stratified sample parquet content')
    parser.add_argument('parquet_file', help='Path to the stratified sample parquet file')
    parser.add_argument('--max-display', type=int, default=10, help='Max items to display initially')
    parser.add_argument('--interactive', action='store_true', help='Launch interactive browser')
    
    args = parser.parse_args()
    
    if not Path(args.parquet_file).exists():
        print(f"Error: File '{args.parquet_file}' not found")
        return
    
    # Display sample content
    dataset = display_sample_content(args.parquet_file, args.max_display)
    
    # Interactive mode
    if args.interactive:
        interactive_browser(dataset)
    else:
        print(f"\nTip: Use --interactive flag to browse all items interactively")


if __name__ == "__main__":
    main()
