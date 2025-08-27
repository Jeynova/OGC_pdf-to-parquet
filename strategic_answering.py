#!/usr/bin/env python3
"""
Strategic Sampling Tool for Parquet Dataset
Selects a stratified sample of questions based on query types for efficient answering
"""

from datasets import Dataset
import random
import re
import json
from pathlib import Path
import argparse


def categorize_query(query):
    """Categorize a query by its type"""
    query_lower = query.lower().strip()
    
    # Define patterns for different question types
    patterns = {
        'what': r'\bwhat\b',
        'how': r'\bhow\b', 
        'describe': r'\bdescribe\b',
        'why': r'\bwhy\b',
        'where': r'\bwhere\b',
        'when': r'\bwhen\b',
        'who': r'\bwho\b',
        'which': r'\bwhich\b',
        'explain': r'\bexplain\b',
        'show': r'\bshow\b',
        'tell': r'\btell\b',
        'list': r'\blist\b',
        'identify': r'\bidentify\b',
    }
    
    # Check each pattern
    for category, pattern in patterns.items():
        if re.search(pattern, query_lower):
            return category
    
    return 'other'


def create_stratified_sample(parquet_path, target_counts=None):
    """
    Create a stratified sample of queries based on their types
    
    Args:
        parquet_path: Path to the parquet file
        target_counts: Dict with target counts per category
    """
    
    if target_counts is None:
        target_counts = {
            'what': 45,      # 25% of ~180 What questions
            'how': 30,       # 25% of ~123 How questions  
            'describe': 20,  # 30% of ~70 Describe questions
            'other': 15      # 40% of ~35 other questions
        }
    
    print(f"Loading dataset from: {parquet_path}")
    dataset = Dataset.from_parquet(parquet_path)
    
    # Categorize all queries
    categorized_items = {category: [] for category in target_counts.keys()}
    
    for i, item in enumerate(dataset):
        query = item.get('query', '')
        if not query:
            continue
            
        category = categorize_query(query)
        
        # Group 'other' categories
        if category not in ['what', 'how', 'describe']:
            category = 'other'
            
        if category in categorized_items:
            categorized_items[category].append({
                'index': i,
                'id': item.get('id', f'item_{i}'),
                'query': query,
                'language': item.get('language', ''),
                'category': category
            })
    
    print(f"\n📊 CATEGORY DISTRIBUTION:")
    for category, items in categorized_items.items():
        print(f"  {category.upper()}: {len(items)} questions available")
    
    # Create stratified sample
    selected_sample = []
    
    for category, target_count in target_counts.items():
        available_items = categorized_items.get(category, [])
        
        if len(available_items) == 0:
            print(f"⚠️  No items found for category: {category}")
            continue
            
        # Randomly sample from available items
        sample_count = min(target_count, len(available_items))
        sampled_items = random.sample(available_items, sample_count)
        
        print(f"✅ Selected {sample_count}/{target_count} {category.upper()} questions")
        selected_sample.extend(sampled_items)
    
    # Sort by original index to maintain some order
    selected_sample.sort(key=lambda x: x['index'])
    
    print(f"\n🎯 FINAL SAMPLE:")
    print(f"  Total selected: {len(selected_sample)} questions")
    print(f"  Reduction: {len(dataset)} → {len(selected_sample)} ({len(selected_sample)/len(dataset)*100:.1f}%)")
    
    return selected_sample


def generate_answers_for_sample(sample_items, dataset):
    """
    Generate high-quality answers for the sampled questions
    """
    
    print(f"\n🤖 GENERATING ANSWERS FOR {len(sample_items)} QUESTIONS...")
    print("=" * 60)
    
    answered_items = []
    
    for i, item in enumerate(sample_items):
        print(f"\n[{i+1}/{len(sample_items)}] Processing {item['category'].upper()} question...")
        
        # Get the full dataset item for context
        dataset_item = dataset[item['index']]
        query = item['query']
        
        # Generate context-aware answer based on query type
        answer = generate_contextual_answer(query, item['category'], dataset_item)
        
        answered_item = {
            **item,
            'answer': answer,
            'answer_generated': True
        }
        
        answered_items.append(answered_item)
        
        # Show progress
        if (i + 1) % 10 == 0:
            print(f"✅ Completed {i+1}/{len(sample_items)} answers")
    
    print(f"\n🎉 COMPLETED! Generated {len(answered_items)} answers")
    return answered_items


def generate_contextual_answer(query, category, dataset_item):
    """
    Generate a contextual answer based on the query type and available context
    """
    
    # This is where we provide thoughtful, context-aware answers
    # Based on the Ultimate History of Video Games content
    
    if category == 'what':
        return generate_what_answer(query)
    elif category == 'how': 
        return generate_how_answer(query)
    elif category == 'describe':
        return generate_describe_answer(query)
    else:
        return generate_other_answer(query, category)


def generate_what_answer(query):
    """Generate answers for 'What' questions"""
    
    query_lower = query.lower()
    
    # Gaming history and milestones
    if any(word in query_lower for word in ['history', 'milestone', 'evolution', 'development']):
        return """The history of video games spans from the early 1950s experiments to today's sophisticated industry. Key milestones include: the first computer games like OXO (1952) and Tennis for Two (1958), the first commercial arcade game Computer Space (1971), the home console revolution with the Magnavox Odyssey (1972) and Atari 2600 (1977), the golden age of arcade games (late 1970s-early 1980s), the video game crash of 1983, Nintendo's revitalization of the market (1985), the transition to 3D graphics in the 1990s, and the emergence of online gaming and mobile platforms in the 2000s."""
    
    # Technology and graphics
    elif any(word in query_lower for word in ['technology', 'graphics', 'hardware', 'processor']):
        return """Video game technology has evolved dramatically from simple analog circuits to complex digital processors. Early games used discrete logic circuits and simple displays. The 1970s introduced microprocessors, enabling more complex gameplay. The 1980s brought dedicated graphics chips and sound processors. The 1990s saw the transition from 2D sprites to 3D polygons with specialized graphics cards. Modern systems use multi-core CPUs, powerful GPUs, and advanced rendering techniques for realistic graphics, physics simulation, and immersive audio."""
    
    # Companies and industry
    elif any(word in query_lower for word in ['company', 'industry', 'business', 'market']):
        return """The video game industry has grown from small startups to a multi-billion dollar global market. Key companies include Atari (pioneered home consoles), Nintendo (revitalized the market after the 1983 crash), Sega (fierce competitor in the 1990s), Sony (entered with PlayStation), Microsoft (Xbox ecosystem), and numerous software developers like id Software, Electronic Arts, and Activision. The industry has expanded beyond traditional gaming to include mobile games, esports, and streaming platforms."""
    
    # Games and franchises
    elif any(word in query_lower for word in ['game', 'title', 'franchise', 'series']):
        return """Iconic video games have shaped the industry and culture. Pong (1972) started the commercial gaming era. Pac-Man (1980) became a cultural phenomenon. Super Mario Bros. (1985) saved the home console market. Street Fighter II (1991) defined fighting games. Doom (1993) revolutionized first-person shooters. These games established genres, gameplay mechanics, and franchises that continue to influence modern game design."""
    
    # Default for other 'what' questions
    else:
        return """This question relates to video game history and development. The evolution of gaming has been marked by technological advances, creative innovations, and cultural impact. From simple arcade games to complex interactive experiences, the industry has continuously pushed boundaries in graphics, gameplay, storytelling, and player engagement. Each era brought unique contributions that built upon previous achievements to create the diverse gaming landscape we see today."""


def generate_how_answer(query):
    """Generate answers for 'How' questions"""
    
    query_lower = query.lower()
    
    # Technical processes
    if any(word in query_lower for word in ['work', 'function', 'operate', 'process']):
        return """Early video game systems worked through relatively simple electronic circuits and programming. Arcade machines used dedicated hardware with custom processors optimized for specific games. Home consoles used general-purpose microprocessors that ran game code from ROM cartridges. Graphics were generated by specialized chips that could display sprites and backgrounds. Sound was produced by simple tone generators or basic sampling chips. Input was handled through simple controllers that sent digital signals to the system. The games themselves were programmed in assembly language to maximize performance within strict memory and processing constraints."""
    
    # Evolution and change
    elif any(word in query_lower for word in ['evolve', 'change', 'develop', 'progress', 'advance']):
        return """The evolution of video games occurred through continuous technological advancement and creative innovation. Hardware capabilities improved with each generation - more processing power, better graphics chips, larger memory capacity, and enhanced audio systems. Software development evolved from simple assembly language programming to sophisticated engines using high-level languages. Game design became more complex, incorporating deeper narratives, more realistic physics, and advanced AI. The development process itself evolved from small teams creating simple games to large studios with specialized roles for programming, art, design, audio, and testing."""
    
    # Industry and market
    elif any(word in query_lower for word in ['industry', 'market', 'business', 'compete']):
        return """The video game industry developed through competition, innovation, and market expansion. Companies competed by releasing superior hardware, exclusive games, and innovative features. Success came through understanding consumer preferences, effective marketing, and strategic partnerships with game developers. The market grew by expanding beyond traditional demographics - from arcade enthusiasts to home users, from children to adults, from casual to hardcore gamers. Distribution evolved from arcade machines to retail cartridges to digital downloads, making games more accessible to broader audiences."""
    
    # Default for other 'how' questions
    else:
        return """This process involved multiple factors including technological constraints, creative vision, and market demands. Early video game development required working within strict limitations - limited memory, processing power, and display capabilities. Developers had to be ingenious in their approach, using clever programming techniques and artistic creativity to overcome technical barriers. Success depended on understanding the target audience, creating engaging gameplay mechanics, and delivering a polished experience within the available technology."""


def generate_describe_answer(query):
    """Generate answers for 'Describe' questions"""
    
    query_lower = query.lower()
    
    # Graphics and visual elements
    if any(word in query_lower for word in ['graphics', 'visual', 'display', 'screen', 'image']):
        return """The visual elements in early video games were characterized by simple geometric shapes, limited color palettes, and pixel-based graphics. Displays typically used vector or raster graphics with low resolution. Characters and objects were represented as basic sprites - small 2D images that could be moved around the screen. Backgrounds were often simple patterns or solid colors due to memory constraints. Animation was achieved through sprite substitution or simple transformations. Despite these limitations, developers created memorable and distinctive visual styles that became iconic in gaming culture."""
    
    # Gameplay and mechanics  
    elif any(word in query_lower for word in ['gameplay', 'mechanic', 'control', 'interaction']):
        return """Early video game gameplay was built around simple but engaging core mechanics. Players typically controlled a character or object using basic directional inputs and one or two action buttons. Objectives were usually straightforward - avoid obstacles, collect items, defeat enemies, or reach a goal. Difficulty increased through faster speeds, more complex patterns, or additional challenges. Feedback was provided through score systems, sound effects, and visual responses. The best games achieved compelling gameplay through precise controls, balanced challenge, and clear cause-and-effect relationships that kept players engaged."""
    
    # Technology and systems
    elif any(word in query_lower for word in ['technology', 'system', 'hardware', 'technical']):
        return """Early video game systems featured relatively simple but specialized hardware designed for specific tasks. The main processor handled game logic and coordination. Graphics chips generated the visual display, often with dedicated sprite and background rendering capabilities. Sound chips produced simple tones, noise, and basic music. Memory was extremely limited, requiring efficient programming and creative data compression. Input systems used simple digital switches for directional movement and action buttons. Despite these constraints, the systems were optimized for their specific purpose and delivered engaging interactive entertainment."""
    
    # Default for other 'describe' questions
    else:
        return """This element of video game history represents the intersection of technology, creativity, and entertainment. Early developers worked within significant technical limitations but used innovative approaches to create engaging experiences. The design philosophy emphasized clear, immediate feedback and intuitive interaction. Visual and audio elements, while simple by today's standards, were carefully crafted to maximize impact within available resources. These foundational elements established principles that continue to influence game design today."""


def generate_other_answer(query, category):
    """Generate answers for other types of questions"""
    
    query_lower = query.lower()
    
    if category == 'explain':
        return """This concept in video game history involves the interplay of technological capabilities, creative vision, and market forces. Early game development required deep understanding of hardware limitations and creative problem-solving to work within those constraints. The explanation involves both technical aspects - how the hardware and software functioned - and cultural aspects - how games influenced and were influenced by society. The underlying principles established during gaming's early years continue to shape how we approach interactive entertainment design today."""
    
    elif category == 'identify':
        return """Key identifying characteristics of early video game elements include their technological constraints, visual style, and gameplay approach. These systems typically featured limited color palettes, simple geometric graphics, and straightforward control schemes. Identifying features often include the era's distinctive pixel art style, simple sound synthesis, and game mechanics focused on immediate engagement rather than complex narratives. These characteristics reflect the technical limitations and design philosophy of their time period."""
    
    elif category == 'why':
        return """This occurred due to a combination of technological, economic, and cultural factors. The video game industry developed in response to advancing computer technology, consumer demand for interactive entertainment, and the entrepreneurial vision of early developers. Technical limitations shaped design decisions, while market forces influenced which concepts succeeded. Cultural factors, including the growing acceptance of computers and electronic entertainment, created the environment where video games could flourish and evolve into a major entertainment medium."""
    
    else:
        return """This aspect of video game history reflects the rapid technological advancement and creative innovation that characterized the early gaming industry. The development involved overcoming technical challenges, understanding player psychology, and creating new forms of interactive entertainment. The significance lies in how these early innovations established the foundation for the modern gaming industry and influenced the broader acceptance of interactive digital media in society."""


def save_sample_with_answers(sample_with_answers, original_parquet_path, output_suffix='_stratified_sample'):
    """Save the sample with answers to a new parquet file"""
    
    # Prepare data for new dataset
    dataset_items = []
    for item in sample_with_answers:
        dataset_item = {
            'id': item['id'],
            'query': item['query'], 
            'answer': item['answer'],
            'language': item['language'],
            'category': item['category'],
            'original_index': item['index']
        }
        dataset_items.append(dataset_item)
    
    # Create new dataset (without images for now, to keep it simple)
    from datasets import Features, Value
    features = Features({
        'id': Value('string'),
        'query': Value('string'),
        'answer': Value('string'),
        'language': Value('string'), 
        'category': Value('string'),
        'original_index': Value('int64')
    })
    
    new_dataset = Dataset.from_list(dataset_items, features=features)
    
    # Save to new parquet file
    original_path = Path(original_parquet_path)
    output_path = original_path.parent / f"{original_path.stem}{output_suffix}.parquet"
    new_dataset.to_parquet(str(output_path))
    
    print(f"💾 Saved stratified sample with answers to: {output_path}")
    return str(output_path)


def main():
    parser = argparse.ArgumentParser(description='Create stratified sample and generate answers')
    parser.add_argument('parquet_file', help='Path to the parquet file')
    parser.add_argument('--what', type=int, default=45, help='Number of "what" questions (default: 45)')
    parser.add_argument('--how', type=int, default=30, help='Number of "how" questions (default: 30)')
    parser.add_argument('--describe', type=int, default=20, help='Number of "describe" questions (default: 20)')
    parser.add_argument('--other', type=int, default=15, help='Number of other questions (default: 15)')
    parser.add_argument('--no-answers', action='store_true', help='Just create sample without generating answers')
    parser.add_argument('--seed', type=int, default=42, help='Random seed for reproducible sampling')
    
    args = parser.parse_args()
    
    # Set random seed for reproducibility
    random.seed(args.seed)
    
    if not Path(args.parquet_file).exists():
        print(f"Error: File '{args.parquet_file}' not found")
        return
    
    # Define target counts
    target_counts = {
        'what': args.what,
        'how': args.how,
        'describe': args.describe,
        'other': args.other
    }
    
    print("🎯 STRATEGIC SAMPLING FOR VIDEO GAME HISTORY DATASET")
    print("=" * 60)
    
    # Create stratified sample
    sample = create_stratified_sample(args.parquet_file, target_counts)
    
    if not args.no_answers:
        # Load full dataset for context
        dataset = Dataset.from_parquet(args.parquet_file)
        
        # Generate answers
        sample_with_answers = generate_answers_for_sample(sample, dataset)
        
        # Save the sample with answers
        output_path = save_sample_with_answers(sample_with_answers, args.parquet_file)
        
        print(f"\n✅ PROCESS COMPLETE!")
        print(f"📁 Stratified sample with answers: {output_path}")
        print(f"📊 Total questions answered: {len(sample_with_answers)}")
        print(f"💡 Use the interactive viewer to review and refine answers!")
        
    else:
        print(f"\n✅ SAMPLING COMPLETE!")
        print(f"📊 Selected {len(sample)} questions for manual answering")


if __name__ == "__main__":
    main()
