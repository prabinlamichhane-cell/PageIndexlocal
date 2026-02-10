import json
from typing import List, Dict, Any


def create_samples_payload(rag_path: str, generationquery_path: str) -> List[Dict[str, Any]]:
    """
    Create a samples payload by merging data from rag.json and generationquery.json.
    
    Args:
        rag_path: Path to rag.json containing user_input, response, retrieved_contexts
        generationquery_path: Path to generationquery.json containing question, reference, reference_contexts
        
    Returns:
        List of sample dictionaries with combined fields
    """
    # Load rag.json
    with open(rag_path, 'r', encoding='utf-8') as f:
        rag_data = json.load(f)
    
    # Load generationquery.json
    with open(generationquery_path, 'r', encoding='utf-8') as f:
        gen_data = json.load(f)
    
    # Extract results from rag.json and synthetic_data from generationquery.json
    rag_results = rag_data.get('results', [])
    gen_synthetic = gen_data.get('synthetic_data', [])
    
    samples = []
    
    # Assume both lists are in the same order
    for rag_item, gen_item in zip(rag_results, gen_synthetic):
        sample = {
            "user_input": rag_item.get('user_input', ''),
            "response": rag_item.get('response', ''),
            "retrieved_contexts": rag_item.get('retrieved_contexts', []),
            "reference": gen_item.get('reference', ''),
            "reference_contexts": gen_item.get('reference_contexts', [])
        }
        samples.append(sample)
    
    return samples


def save_samples_payload(samples: List[Dict[str, Any]], output_path: str) -> None:
    """
    Save the samples payload to a JSON file.
    
    Args:
        samples: List of sample dictionaries
        output_path: Path to save the output JSON file
    """
    payload = {"samples": samples}
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

def extract_questions():
    with open('generationquery.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    questions = []
    # iterate over 'synthetic_data' list instead of root dictionary keys
    for item in data.get('synthetic_data', []):
        questions.append(item['question'])
    return questions

def save_questions(questions: List[str], output_path: str) -> None:
    """
    Save the list of questions to a JSON file.
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(questions, f, indent=2, ensure_ascii=False)
        
if __name__ == "__main__":
    samples = create_samples_payload('rag.json', 'generationquery.json')
    save_samples_payload(samples, 'samples_payload.json')
    print(f"Created {len(samples)} samples")
    
    # Print first sample as preview
    if samples:
        print("\nFirst sample preview:")
        print(json.dumps(samples[0], indent=2, ensure_ascii=False)[:500] + "...")
    # questions = extract_questions()
    # save_questions(questions, 'questions.json')
    # print(f"Extracted {len(questions)} questions")
    
    # # Print first question as preview
    # if questions:
    #     print("\nFirst question preview:")
    #     print(questions[0])
