"""Chat endpoint: POST /api/chat (Agentic RAG + Gemini with citations)."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth import get_current_user
from ingestion.pipeline import read_status
from models import User
from rag import TOP_K, answer_query

router = APIRouter(
    prefix="/api",
    tags=["Chat"],
)


class ChatRequest(BaseModel):
    repo_id: str = Field(min_length=1, max_length=64)
    prompt: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=TOP_K, ge=1, le=20)


@router.post("/chat")
def chat_with_repository(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    """Answer a question about an ingested repository with metadata citations."""
    status = read_status(data.repo_id)
    if status.get("state") != "ready":
        raise HTTPException(
            status_code=404,
            detail=f"Repository '{data.repo_id}' is not ready for chat (state: {status.get('state')})",
        )

    try:
        return answer_query(
            repo_id=data.repo_id,
            prompt=data.prompt,
            top_k=data.top_k,
        )
    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Chat failed: {error}")
