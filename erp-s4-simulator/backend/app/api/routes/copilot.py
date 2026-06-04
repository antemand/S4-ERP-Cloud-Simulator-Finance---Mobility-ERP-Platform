"""AI Copilot routes - natural language → SQL → insight."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.ai.copilot import CopilotService
from app.ai.intent import IntentClassifier
from app.ai.sql_generator import ALLOWED_TABLES
from app.core.security import CurrentUser, Role, get_current_user, require_roles

router = APIRouter()


class CopilotAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


class CopilotAskResponse(BaseModel):
    intent: str
    question: str
    sql: Optional[str]
    sql_explanation: Optional[str] = None
    guardrails: Dict[str, Any]
    rows: List[Dict[str, Any]]
    row_count: int
    insight: str
    method: Optional[str] = None
    history: Optional[List[Dict[str, Any]]] = None


@router.post("/ask", response_model=CopilotAskResponse, summary="Ask the ERP Copilot")
def ask(
    payload: CopilotAskRequest,
    user: CurrentUser = Depends(get_current_user),
):
    try:
        result = CopilotService().ask(payload.question, actor=user.email)
        return result
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, f"Copilot error: {e}") from e


@router.get("/intents")
def list_intents(_: CurrentUser = Depends(get_current_user)):
    return {"intents": IntentClassifier().all_intents()}


@router.get("/schema")
def schema(_: CurrentUser = Depends(get_current_user)):
    return {"allowed_tables": sorted(ALLOWED_TABLES)}
