"""Evaluation endpoints: GET /api/evaluation/results and POST /api/evaluation/run."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import get_current_user
from evaluation import load_results, run_evaluation
from models import User

router = APIRouter(
    prefix="/api/evaluation",
    tags=["Evaluation"],
)


class RunEvalRequest(BaseModel):
    repo_id: str | None = None


@router.get("/results")
def get_evaluation_results(current_user: User = Depends(get_current_user)):
    """Return the latest recorded benchmark evaluation results."""
    data = load_results()
    if not data:
        return {"available": False}
    return {"available": True, **data}


@router.post("/run")
def trigger_evaluation(
    data: RunEvalRequest | None = None,
    current_user: User = Depends(get_current_user),
):
    """Run the 16-question benchmark evaluation suite and save updated results."""
    try:
        repo_id = data.repo_id if data else None
        payload = run_evaluation(repo_id=repo_id)
        return {"available": True, **payload}
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {error}")
