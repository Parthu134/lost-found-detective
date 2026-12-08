from typing import Optional
from pydantic import BaseModel, Field


class InvestigatorLoginRequest(BaseModel):
    passcode: str = Field(..., min_length=1, max_length=200)


class InvestigatorLoginResponse(BaseModel):
    access_token: str
    token_type: str
    role: str
    expires_in: int


class InvestigatorSessionResponse(BaseModel):
    authenticated: bool
    role: str


class StudentSessionRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: Optional[str] = Field(default=None, max_length=160)
    phone_whatsapp: Optional[str] = Field(default=None, max_length=32)
    preferred_channel: str = Field(default="email")
    contact_consent: bool = True


class StudentSessionResponse(BaseModel):
    access_token: str
    token_type: str
    role: str
    student_key: str
    full_name: str
    expires_in: int
