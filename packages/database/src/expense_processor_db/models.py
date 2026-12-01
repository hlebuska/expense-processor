"""SQLAlchemy models: the single source of truth for the database schema."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all database models."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    email_verified: Mapped[bool] = mapped_column(Boolean)
    base_currency: Mapped[str] = mapped_column(String(3))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    refresh_tokens: Mapped[list[RefreshToken]] = relationship(back_populates="user")
    uploads: Mapped[list[StatementUpload]] = relationship(back_populates="user")
    accounts: Mapped[list[Account]] = relationship(back_populates="user")
    statements: Mapped[list[Statement]] = relationship(back_populates="user")
    recurring_payments: Mapped[list[RecurringPayment]] = relationship(
        back_populates="user"
    )
    insights: Mapped[list[Insight]] = relationship(back_populates="user")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(255), unique=True)
    family_id: Mapped[UUID] = mapped_column(Uuid, index=True)
    user_agent: Mapped[str | None] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="refresh_tokens")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    bank: Mapped[str] = mapped_column(String(255))
    account_mask: Mapped[str] = mapped_column(String(32))
    currency: Mapped[str] = mapped_column(String(3))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="accounts")
    statements: Mapped[list[Statement]] = relationship(back_populates="account")
    transactions: Mapped[list[Transaction]] = relationship(back_populates="account")


class Statement(Base):
    __tablename__ = "statements"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    upload_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("statement_uploads.id"), unique=True, index=True
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    account_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("accounts.id"), index=True
    )
    bank: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), index=True)
    error: Mapped[str | None] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="statements")
    upload: Mapped[StatementUpload | None] = relationship(back_populates="statement")
    account: Mapped[Account | None] = relationship(back_populates="statements")
    processing_events: Mapped[list[ProcessingEvent]] = relationship(
        back_populates="statement"
    )
    transactions: Mapped[list[Transaction]] = relationship(back_populates="statement")


class ProcessingEvent(Base):
    __tablename__ = "processing_events"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    statement_id: Mapped[UUID] = mapped_column(ForeignKey("statements.id"), index=True)
    stage: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(32))
    attempt: Mapped[int] = mapped_column()
    error: Mapped[str | None] = mapped_column(Text)
    kafka_offset: Mapped[int | None] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    statement: Mapped[Statement] = relationship(back_populates="processing_events")


class StatementUpload(Base):
    __tablename__ = "statement_uploads"
    __table_args__ = (
        UniqueConstraint("user_id", "file_hash", name="uq_statement_uploads_user_hash"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    file_name: Mapped[str] = mapped_column(String(1024))
    file_key: Mapped[str] = mapped_column(String(1024))
    file_hash: Mapped[str] = mapped_column(String(128), index=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped[User | None] = relationship(back_populates="uploads")
    statement: Mapped[Statement | None] = relationship(back_populates="upload")


class OutboxEvent(Base):
    __tablename__ = "outbox_events"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    topic: Mapped[str] = mapped_column(String(255))
    message_key: Mapped[str] = mapped_column(String(255))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(32), index=True, default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    statement_id: Mapped[UUID] = mapped_column(ForeignKey("statements.id"), index=True)
    account_id: Mapped[UUID] = mapped_column(ForeignKey("accounts.id"), index=True)
    booked_at: Mapped[date] = mapped_column(Date, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(19, 4))
    currency: Mapped[str] = mapped_column(String(3))
    amount_base: Mapped[Decimal | None] = mapped_column(Numeric(19, 4))
    description_raw: Mapped[str] = mapped_column(Text)
    merchant_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("merchants.id"), index=True
    )
    category_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id"), index=True
    )
    category_source: Mapped[str | None] = mapped_column(String(32))
    category_confidence: Mapped[float | None] = mapped_column(Float)
    dedup_hash: Mapped[str | None] = mapped_column(String(128), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    statement: Mapped[Statement] = relationship(back_populates="transactions")
    account: Mapped[Account] = relationship(back_populates="transactions")
    merchant: Mapped[Merchant | None] = relationship(back_populates="transactions")
    category: Mapped[Category | None] = relationship(back_populates="transactions")


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), index=True)
    mcc: Mapped[str | None] = mapped_column(String(4))
    default_category_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id"), index=True
    )
    embedding: Mapped[list[float] | None] = mapped_column(Vector())

    default_category: Mapped[Category | None] = relationship(
        back_populates="default_for_merchants"
    )
    transactions: Mapped[list[Transaction]] = relationship(back_populates="merchant")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), index=True)
    parent_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id"), index=True
    )

    parent: Mapped[Category | None] = relationship(
        remote_side="Category.id", back_populates="children"
    )
    children: Mapped[list[Category]] = relationship(back_populates="parent")
    default_for_merchants: Mapped[list[Merchant]] = relationship(
        back_populates="default_category"
    )
    transactions: Mapped[list[Transaction]] = relationship(back_populates="category")


class RecurringPayment(Base):
    __tablename__ = "recurring_payments"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    merchant_id: Mapped[UUID] = mapped_column(ForeignKey("merchants.id"), index=True)
    cadence: Mapped[str] = mapped_column(String(32))
    avg_amount: Mapped[Decimal] = mapped_column(Numeric(19, 4))
    currency: Mapped[str] = mapped_column(String(3))
    last_seen_at: Mapped[date | None] = mapped_column(Date)
    next_expected_at: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(32))

    user: Mapped[User] = relationship(back_populates="recurring_payments")
    merchant: Mapped[Merchant] = relationship()


class Insight(Base):
    __tablename__ = "insights"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    type: Mapped[str] = mapped_column(String(100))
    transaction_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("transactions.id"), index=True
    )
    period_start: Mapped[date | None] = mapped_column(Date)
    period_end: Mapped[date | None] = mapped_column(Date)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="insights")
    transaction: Mapped[Transaction | None] = relationship()
