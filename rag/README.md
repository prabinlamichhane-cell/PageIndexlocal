# Vector-Less RAG Implementation Documentation

## Overview

This is a **LLM-as-Retriever** RAG (Retrieval-Augmented Generation) system that uses an LLM to search a hierarchical document structure instead of vector similarity search. The system retrieves relevant document sections based on page ranges from a structured index.

## Architecture

```
User Request (list of questions)
        ↓
   FastAPI /query endpoint
        ↓
   For each question:
   ├── 1. LLM Retriever (selects relevant node_ids from tree)
   ├── 2. Context Fetcher (extracts PDF text from page ranges)
   └── 3. Generator (produces answer from context)
        ↓
   Response: [{question, answer, context}, ...]
```

## Key Differences from Traditional RAG

| Aspect | Traditional RAG | Vector-Less RAG (This Implementation) |
|--------|----------------|--------------------------------------|
| **Retrieval Method** | Vector similarity (embeddings) | LLM-based tree search |
| **Index Structure** | Flat vector database | Hierarchical TOC with page ranges |
| **Context** | Chunked text segments | Full page ranges with section headers |
| **Strengths** | Semantic similarity, scalability | Precise page references, no embedding overhead |

## Components

### 1. LLMRetriever ([`rag/retriever.py`](rag/retriever.py))

**Purpose:** Uses an LLM to intelligently select relevant document sections from the hierarchical tree structure.

**How it works:**
1. Loads the JSON index structure (hierarchical TOC with titles, summaries, page ranges)
2. Flattens the tree into a `node_id -> node` mapping for quick lookups
3. Formats the tree structure for the LLM prompt (titles + truncated summaries)
4. Sends a structured prompt asking the LLM to find all nodes likely to contain the answer
5. Parses the JSON response to extract node IDs and reasoning
6. Validates that the returned node IDs exist in the index

**Key Features:**
- Async OpenAI client for concurrent requests
- Markdown code block handling for JSON parsing
- Node ID validation to prevent invalid lookups

### 2. ContextFetcher ([`rag/context_fetcher.py`](rag/context_fetcher.py))

**Purpose:** Extracts raw text from the PDF based on node page ranges.

**How it works:**
1. Loads the same JSON index as the retriever
2. Builds a node map for quick lookups
3. For each requested node ID:
   - Retrieves the page range (start_index, end_index)
   - Extracts text from each page in the range using PyPDF2
   - Formats the output with section headers and page markers

**Key Features:**
- 1-indexed page numbers (user-friendly)
- Handles missing or invalid page ranges gracefully
- Includes page markers in extracted text for citation

### 3. Generator ([`rag/generator.py`](rag/generator.py))

**Purpose:** Generates answers based on the retrieved context.

**How it works:**
1. Receives the question and extracted context
2. Constructs a prompt that instructs the LLM to:
   - Answer based ONLY on the provided context
   - Say if information is insufficient
   - Cite sections/pages when possible
3. Returns the generated answer

**Key Features:**
- Simple, focused prompt for answer generation
- Async OpenAI client
- Graceful handling of empty context

### 4. RAGPipeline ([`rag/pipeline.py`](rag/pipeline.py))

**Purpose:** Orchestrates the end-to-end RAG flow.

**How it works:**
1. Initializes all three components (Retriever, ContextFetcher, Generator)
2. For each question:
   - Step 1: Retrieve relevant node IDs
   - Step 2: Fetch context from PDF
   - Step 3: Generate answer
3. Returns a structured `RAGResult` with question, answer, context, retrieved nodes, and reasoning

**Key Features:**
- Dataclass for structured results
- Batch query support for multiple questions
- Includes metadata (retrieved nodes, reasoning) for debugging

### 5. FastAPI Endpoint ([`rag_api.py`](rag_api.py))

**Purpose:** Exposes the RAG pipeline as a REST API.

**Endpoints:**
- `GET /health` - Health check
- `POST /query` - Process questions through RAG pipeline

**Request Format:**
```json
{
  "questions": [
    "What was the inflation rate in 2022-23?",
    "Which region had the highest inflation?"
  ]
}
```

**Response Format:**
```json
{
  "results": [
    {
      "question": "What was the inflation rate in 2022-23?",
      "answer": "The annual average inflation rate in 2022-23 was 7.74%...",
      "context": "## Section: Developments in Inflation in 2022-23 (Pages 12-14)\n--- Page 12 ---\n..."
    }
  ]
}
```

## Configuration

The following paths are configured in [`rag_api.py`](rag_api.py):

```python
INDEX_PATH = "results/test2_structure.json"  # Hierarchical TOC index
PDF_PATH = "test2.pdf"                       # Source PDF
MODEL = "qwen3-vl"                           # LLM model
```

**Environment Variables** (from `.env`):
- `API_KEY` - API key for the LLM endpoint
- `BASE_URL` - Base URL for the LLM endpoint (default: `https://gpu-router.server247.info/v1/`)

## Index Structure

The system expects a JSON index with the following structure:

```json
{
  "structure": [
    {
      "node_id": "section_1",
      "title": "Section Title",
      "start_index": 1,
      "end_index": 10,
      "summary": "Brief summary of section content...",
      "nodes": [
        {
          "node_id": "subsection_1_1",
          "title": "Subsection Title",
          "start_index": 2,
          "end_index": 5,
          "summary": "..."
        }
      ]
    }
  ]
}
```

**Fields:**
- `node_id`: Unique identifier for the section
- `title`: Section title
- `start_index`: Starting page number (1-indexed)
- `end_index`: Ending page number (inclusive)
- `summary`: Brief description of section content
- `nodes`: Nested subsections (recursive)

## Usage

### Running the API

```bash
uvicorn rag_api:app --reload --port 8000
```

### Testing the API

```bash
# Health check
curl http://localhost:8000/health

# Query endpoint
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"questions": ["What was the inflation rate in 2022-23?"]}'
```

## Dependencies

```
fastapi>=0.100.0
uvicorn>=0.23.0
pydantic>=2.0.0
python-dotenv>=1.0.0
openai>=1.0.0
PyPDF2>=3.0.0
```

## Advantages of This Approach

1. **No Embedding Overhead**: Eliminates the need to generate and store embeddings
2. **Precise Page References**: Always knows the exact page range for citations
3. **Hierarchical Understanding**: Leverages document structure for better retrieval
4. **Transparent Reasoning**: LLM provides reasoning for why nodes were selected
5. **No Vector Database Required**: Simpler infrastructure

## Limitations

1. **LLM Cost**: Each retrieval involves an LLM call (higher latency/cost)
2. **Index Quality**: Depends on the quality of the hierarchical index
3. **Page Range Granularity**: Cannot retrieve arbitrary text chunks, only page ranges
4. **Sequential Processing**: Questions are processed sequentially (no parallelization)

## Future Improvements

1. Add parallel processing for batch questions using `asyncio.gather`
2. Implement caching for frequently asked questions
3. Add support for hybrid retrieval (vector + tree search)
4. Implement result ranking based on node depth/page coverage
5. Add streaming support for real-time answer generation
