from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=4000)
    document_ids: list[str] = Field(default_factory=list, max_length=10)
    assessment_context: str | None = Field(default=None, max_length=6000)
    consent_to_ai_processing: bool

class ChatSource(BaseModel):
    document_id: str
    filename: str
    chunk_number: int
    excerpt: str

class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource] = Field(default_factory=list)

class DocumentSummary(BaseModel):
    id: str
    filename: str
    created_at: str | None = None
    chunk_count: int | None = None
