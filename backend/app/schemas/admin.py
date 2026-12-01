from pydantic import BaseModel, Field


class CompanyVerificationUpdate(BaseModel):
    verification_status: str = Field(pattern="^(verified|rejected|pending)$")
