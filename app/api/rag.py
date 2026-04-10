from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.schemas.rag import RAGRetrieveRequest, RAGRetrieveResponse
from app.services.rag import NonVectorRAGService, RAGEngineError, RAGValidationError

router = APIRouter(prefix="/rag", tags=["rag"])
rag_service = NonVectorRAGService()


@router.post("/retrieve", response_model=RAGRetrieveResponse)
async def retrieve(request: RAGRetrieveRequest) -> RAGRetrieveResponse:
    try:
        return await run_in_threadpool(rag_service.retrieve, request)
    except RAGValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RAGEngineError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
