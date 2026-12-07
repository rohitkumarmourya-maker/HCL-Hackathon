"""Chat endpoint: POST /api/chat (Agentic RAG + Gemini with citations)."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from ingestion.pipeline import read_status
from models import Project, User
from rag import TOP_K, answer_query

router = APIRouter(
    prefix="/api",
    tags=["Chat"],
)


class ChatRequest(BaseModel):
    repo_id: str = Field(min_length=1, max_length=64)   # the project id
    prompt: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=TOP_K, ge=1, le=20)


@router.post("/chat")
def chat_with_repository(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Answer a question about an ingested repository with metadata citations."""
    # Only the owner of a project may chat with it
    project = db.query(Project).filter(Project.id == data.repo_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    status = read_status(data.repo_id)
    if status.get("state") != "ready":
        detail = {
            "running": "The repository is still being indexed. Try again in a moment.",
            "failed": f"Indexing failed: {status.get('error', 'unknown error')}",
        }.get(status.get("state"), "The repository is not indexed yet.")
        raise HTTPException(status_code=409, detail=detail)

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
