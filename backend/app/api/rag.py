"""Private student document ingestion, listing, deletion and RAG chat."""
from __future__ import annotations
from typing import Any
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from starlette.concurrency import run_in_threadpool
from app.api.auth import require_user
from app.schemas.chat import ChatRequest, ChatResponse, ChatSource
from app.services.embeddings import embed_texts
from app.services.gemini_chat import answer_with_gemini
from app.services.rag_store import rpc
from app.services.resume_parser import extract_resume_text
from app.services.supabase_auth import rest_select
from app.services.text_chunker import chunk_text

router = APIRouter(prefix="/knowledge", tags=["RAG knowledge assistant"])

async def _require_student(user: dict[str, Any]) -> None:
    rows = await rest_select("profiles", "select=role&id=eq." + user["id"], user["_access_token"])
    if not rows or rows[0].get("role") != "student":
        raise HTTPException(status_code=403, detail="The personal knowledge assistant is available to student accounts only.")

@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_knowledge_document(
    file: UploadFile = File(...),
    consent_to_ai_processing: bool = Form(...),
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:
    if not consent_to_ai_processing:
        raise HTTPException(status_code=400, detail="Consent is required before document text is processed by the AI assistant.")
    await _require_student(user)
    filename, text = await extract_resume_text(file)
    chunks = chunk_text(text)
    if not chunks:
        raise HTTPException(status_code=422, detail="No usable text was found in this document.")
    vectors = await run_in_threadpool(embed_texts, chunks)
    payload_chunks = [
        {"chunk_number": index + 1, "content": chunk, "embedding": "[" + ",".join(f"{v:.8f}" for v in vector) + "]"}
        for index, (chunk, vector) in enumerate(zip(chunks, vectors))
    ]
    document_id = await rpc("store_rag_document", {"p_filename": filename, "p_chunks": payload_chunks}, user["_access_token"])
    return {"id": str(document_id), "filename": filename, "chunk_count": len(chunks), "message": "Document processed and added to your private knowledge base."}

@router.get("/documents")
async def list_knowledge_documents(user: dict[str, Any] = Depends(require_user)) -> list[dict[str, Any]]:
    await _require_student(user)
    return await rpc("list_my_rag_documents", {}, user["_access_token"])

@router.delete("/documents/{document_id}", status_code=204)
async def delete_knowledge_document(document_id: UUID, user: dict[str, Any] = Depends(require_user)) -> None:
    await _require_student(user)
    await rpc("delete_my_rag_document", {"p_document_id": str(document_id)}, user["_access_token"])

@router.post("/chat", response_model=ChatResponse)
async def career_chat(payload: ChatRequest, user: dict[str, Any] = Depends(require_user)) -> ChatResponse:
    if not payload.consent_to_ai_processing:
        raise HTTPException(status_code=400, detail="Consent is required before sending your question and retrieved excerpts to Gemini.")
    await _require_student(user)
    if len(payload.document_ids) > 10:
        raise HTTPException(status_code=422, detail="Select no more than 10 documents at a time.")
    for document_id in payload.document_ids:
        try:
            UUID(document_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="A selected document ID is invalid.") from exc

    matches = []
    if payload.document_ids:
        query_vector = (await run_in_threadpool(embed_texts, [payload.message]))[0]
        vector_literal = "[" + ",".join(f"{value:.8f}" for value in query_vector) + "]"
        matches = await rpc("match_my_rag_chunks", {
            "p_query_embedding": vector_literal,
            "p_document_ids": payload.document_ids,
            "p_match_count": 6,
        }, user["_access_token"])
    sources: list[ChatSource] = []
    context_parts: list[str] = []
    for match in matches or []:
        sources.append(ChatSource(
            document_id=str(match["document_id"]),
            filename=match["filename"],
            chunk_number=int(match["chunk_number"]),
            excerpt=match["content"][:420],
        ))
        context_parts.append(f"[Source: {match['filename']}, chunk {match['chunk_number']}]\n{match['content']}")
    answer = await answer_with_gemini(payload.message, context="\n\n".join(context_parts), assessment_context=payload.assessment_context)
    return ChatResponse(answer=answer, sources=sources)
