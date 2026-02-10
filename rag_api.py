"""
Vector-Less RAG API

FastAPI endpoint for the LLM-as-Retriever RAG system.

Processing:
- Questions processed SEQUENTIALLY, one at a time
- LLM returns ALL relevant nodes (ordered by importance)
- Only top_k nodes sent for generation (configurable)
"""

import asyncio
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from rag import RAGPipeline

# Initialize FastAPI app
app = FastAPI(
    title="Vector-Less RAG API",
    description=(
        "LLM-as-Retriever RAG with PageIndex. "
        "Sequential processing. top_k nodes sent for generation."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configuration
INDEX_PATH = "results/test2_structure.json"
PDF_PATH = "test2.pdf"
MODEL = "qwen3-vl"
DEFAULT_TOP_K = 4  # Default number of nodes for generation

# Initialize default pipeline
pipeline = RAGPipeline(INDEX_PATH, PDF_PATH, MODEL, top_k=DEFAULT_TOP_K)


# =============================================================================
# Request/Response Models
# =============================================================================

class QueryRequest(BaseModel):
    """
    Request model for the /query endpoint.
    
    Attributes:
        questions: List of questions to answer.
        top_k: Number of nodes to send for generation (default: 4).
    """
    questions: List[str]
    top_k: Optional[int] = DEFAULT_TOP_K
    
    class Config:
        json_schema_extra = {
            "example": {
                "questions": [
                    "What was the inflation rate in 2022-23?",
                    "Which region had the highest inflation?"
                ],
                "top_k": 4
            }
        }


class QueryResultItem(BaseModel):
    """Individual result item."""
    question: str
    answer: str
    context: List[str]


class QueryResponse(BaseModel):
    """Response with list of results."""
    results: List[QueryResultItem]


# =============================================================================
# Endpoints
# =============================================================================

@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse, tags=["Query"])
async def query_documents(request: QueryRequest) -> QueryResponse:
    """
    Process questions sequentially.
    
    Each question:
    1. LLM retrieves ALL relevant nodes (ordered by importance)
    2. Only top_k nodes sent for generation
    3. Generate answer
    
    Args:
        request: Questions and top_k value.
    
    Returns:
        Answers with context (top_k nodes).
    """
    try:
        # Create pipeline with requested top_k
        if request.top_k and request.top_k != DEFAULT_TOP_K:
            temp_pipeline = RAGPipeline(
                INDEX_PATH, 
                PDF_PATH, 
                MODEL, 
                top_k=request.top_k
            )
            results = await temp_pipeline.batch_query(request.questions)
        else:
            results = await pipeline.batch_query(request.questions)
        
        return QueryResponse(
            results=[
                QueryResultItem(
                    question=r.question,
                    answer=r.answer,
                    context=r.context
                )
                for r in results
            ]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG pipeline error: {str(e)}")


@app.get("/", tags=["Info"])
async def root() -> dict:
    """Root endpoint with API info."""
    return {
        "name": "Vector-Less RAG API",
        "version": "1.0.0",
        "description": f"Sequential processing, top_k nodes for generation (default: {DEFAULT_TOP_K})",
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("rag_api:app", host="0.0.0.0", port=8000, reload=True)
