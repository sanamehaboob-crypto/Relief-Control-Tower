"""Structured message protocol for communication between Relief Control Tower agents.

This module defines the standalone Pydantic ``AgentMessage`` schema and a small
creation helper for standardized inter-agent messaging in future phases. It does
not connect to or modify any existing backend routes or state.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


MessageType = Literal["event", "command", "request", "response", "alert", "error"]
MessageStatus = Literal["ok", "pending", "warning", "error", "acknowledged"]


def utc_timestamp() -> str:
    """Return the current UTC time formatted as an ISO-8601 string (YYYY-MM-DDTHH:MM:SSZ)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _new_message_id() -> str:
    """Generate a unique identifier for a single agent message."""
    return f"MSG_{uuid4().hex[:12].upper()}"


def _new_correlation_id() -> str:
    """Generate a correlation identifier to link related workflow messages."""
    return f"CORR_{uuid4().hex[:12].upper()}"


class AgentMessage(BaseModel):
    """Standard structured message exchanged between specialist relief agents.

    Fields:
        message_id: Unique identifier for this individual message.
        correlation_id: Shared identifier linking all messages belonging to the
            same operational workflow or incident response.
        from_agent: Name of the sending specialist agent (must be non-empty).
        to_agent: Name of the receiving specialist agent (must be non-empty).
        message_type: Category of communication (``event``, ``command``,
            ``request``, ``response``, ``alert``, or ``error``).
        event: Concise, non-empty event or action name describing the message.
        payload: Structured dictionary containing event-specific data.
        status: Delivery/processing status of the message (``ok``, ``pending``,
            ``warning``, ``error``, or ``acknowledged``).
        timestamp: UTC ISO-8601 timestamp string indicating when the message was created.
    """

    message_id: str = Field(
        default_factory=_new_message_id,
        description="Unique identifier for this message.",
    )
    correlation_id: str = Field(
        default_factory=_new_correlation_id,
        description="Identifier linking messages that belong to the same workflow.",
    )
    from_agent: str = Field(
        ...,
        description="Non-empty identifier of the sending agent.",
    )
    to_agent: str = Field(
        ...,
        description="Non-empty identifier of the receiving agent.",
    )
    message_type: MessageType = Field(
        default="event",
        description="Type of inter-agent communication.",
    )
    event: str = Field(
        ...,
        description="Non-empty name of the event or action being communicated.",
    )
    payload: dict[str, Any] = Field(
        default_factory=dict,
        description="Structured dictionary containing event data.",
    )
    status: MessageStatus = Field(
        default="ok",
        description="Message status indicator.",
    )
    timestamp: str = Field(
        default_factory=utc_timestamp,
        description="UTC timestamp in ISO-8601 format (YYYY-MM-DDTHH:MM:SSZ).",
    )

    @field_validator("from_agent", "to_agent", "event", "message_id", "correlation_id")
    @classmethod
    def _validate_non_empty_text(cls, value: str, info: Any) -> str:
        """Ensure required text identifiers and agent names are non-empty."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(f"{info.field_name} must be a non-empty string.")
        return cleaned

    @field_validator("timestamp")
    @classmethod
    def _validate_utc_timestamp(cls, value: str) -> str:
        """Ensure the timestamp is a valid ISO-8601 UTC string."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("timestamp must be a non-empty UTC ISO-8601 string.")
        normalized = cleaned[:-1] + "+00:00" if cleaned.endswith("Z") else cleaned
        try:
            parsed = datetime.fromisoformat(normalized)
        except ValueError as exc:
            raise ValueError("timestamp must be a valid ISO-8601 datetime string.") from exc
        if parsed.tzinfo is None:
            raise ValueError("timestamp must include UTC timezone information.")
        return parsed.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_agent_message(
    from_agent: str,
    to_agent: str,
    event: str,
    payload: dict[str, Any] | None = None,
    *,
    message_type: MessageType = "event",
    status: MessageStatus = "ok",
    correlation_id: str | None = None,
    message_id: str | None = None,
    timestamp: str | None = None,
) -> AgentMessage:
    """Create and validate an ``AgentMessage`` with consistent defaults.

    Args:
        from_agent: Sending agent name (non-empty).
        to_agent: Receiving agent name (non-empty).
        event: Event or action name (non-empty).
        payload: Optional structured dictionary of event data (defaults to ``{}``).
        message_type: Communication type (defaults to ``"event"``).
        status: Message status (defaults to ``"ok"``).
        correlation_id: Optional workflow correlation ID; auto-generated if omitted.
        message_id: Optional explicit message ID; auto-generated if omitted.
        timestamp: Optional explicit UTC ISO-8601 timestamp; uses current UTC time if omitted.

    Returns:
        A validated ``AgentMessage`` instance.
    """
    kwargs: dict[str, Any] = {
        "from_agent": from_agent,
        "to_agent": to_agent,
        "event": event,
        "payload": dict(payload) if payload is not None else {},
        "message_type": message_type,
        "status": status,
    }
    if correlation_id is not None:
        kwargs["correlation_id"] = correlation_id
    if message_id is not None:
        kwargs["message_id"] = message_id
    if timestamp is not None:
        kwargs["timestamp"] = timestamp
    return AgentMessage(**kwargs)
