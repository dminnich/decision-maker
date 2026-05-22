from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class PollCreateResponse(BaseModel):
    poll_id: str
    status: str
    question: str
    options: list[str]
    participants: list[str]
    closes_in: str
    results_delivery: str
    voting_delivery: str
    preview_url: str
    draft_expires_at: datetime


class PollApproveResponse(BaseModel):
    poll_id: str
    status: str
    approved_at: datetime
    closes_at: datetime
    participants_notified: int
    debug_participant_links: dict[str, str] | None = None


class PollCloseRequest(BaseModel):
    comment: str = Field(..., min_length=1, max_length=2000)


class PollCloseResponse(BaseModel):
    poll_id: str
    status: str
    closed_at: datetime
    force_closed: bool
    comment: str


class SignupRequest(BaseModel):
    email: EmailStr


class SignupResponse(BaseModel):
    message: str


class RotateResponse(BaseModel):
    api_key: str
    expires_at: datetime
    message: str


class AccountDeleteResponse(BaseModel):
    message: str


class AdminDeleteResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    database: str
    version: str


class ErrorResponse(BaseModel):
    detail: str


class VotePollResponse(BaseModel):
    poll_question: str
    pollster: str
    options: list[str]
    closes_at: datetime | None
    already_voted: bool
    voted_for: str | None = None
    comment: str | None = None


class VoteSubmitRequest(BaseModel):
    option: str
    comment: str | None = Field(None, max_length=2000)


class VoteSubmitResponse(BaseModel):
    message: str
    poll_question: str
    voted_for: str
