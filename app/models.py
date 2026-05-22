import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text, TypeDecorator, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class StringUUID(TypeDecorator):
    impl = String(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            return str(value)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            return str(value)
        return value


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(StringUUID, default=lambda: str(uuid.uuid4()), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    api_key_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    api_key_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    polls: Mapped[list["Poll"]] = relationship(back_populates="user")


class Poll(Base):
    __tablename__ = "polls"
    __table_args__ = (
        Index("ix_polls_status", "status"),
        Index("ix_polls_closes_at", "closes_at"),
    )

    id: Mapped[str] = mapped_column(StringUUID, default=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(
        StringUUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    options: Mapped[list] = mapped_column(JSON, nullable=False)
    closes_in_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    preview_token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    preview_token_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closes_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    force_close_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    results_delivery: Mapped[str] = mapped_column(String(20), nullable=False, default="email")
    voting_delivery: Mapped[str] = mapped_column(String(20), nullable=False, default="email")
    debug_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    results_delivered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    results_delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User | None] = relationship(back_populates="polls")
    participants: Mapped[list["Participant"]] = relationship(
        back_populates="poll", cascade="all, delete-orphan"
    )


class Participant(Base):
    __tablename__ = "participants"
    __table_args__ = (
        UniqueConstraint("poll_id", "email", name="uq_participant_poll_email"),
        Index("ix_participants_vote_token_hash", "vote_token_hash"),
    )

    id: Mapped[str] = mapped_column(StringUUID, default=lambda: str(uuid.uuid4()), primary_key=True)
    poll_id: Mapped[str] = mapped_column(
        StringUUID, ForeignKey("polls.id", ondelete="CASCADE"), nullable=False
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    vote_token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    voted_option: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    voted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    email_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    poll: Mapped[Poll] = relationship(back_populates="participants")


class MagicToken(Base):
    __tablename__ = "magic_tokens"

    id: Mapped[str] = mapped_column(StringUUID, default=lambda: str(uuid.uuid4()), primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(20), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class EmailRateLimit(Base):
    __tablename__ = "email_rate_limits"

    id: Mapped[str] = mapped_column(StringUUID, default=lambda: str(uuid.uuid4()), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
