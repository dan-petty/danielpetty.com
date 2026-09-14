"""Data models for personal event stream and ActivityPub federation."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field


class ActivityItem(BaseModel):
    """Normalized personal internet activity event."""

    id: str = Field(..., description="Unique event identifier")
    source: str = Field(..., description="Source origin (github, blog, pixelfed, note)")
    source_id: str = Field(..., description="Source-native identifier")
    title: str = Field(..., description="Summary headline or title")
    content: str = Field(..., description="Detailed content, diff summary, or description")
    url: str = Field(..., description="Canonical source URL")
    published_at: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat(),
        description="ISO 8601 publication timestamp",
    )
    tags: list[str] = Field(default_factory=list, description="Categorization tags")
    media_urls: list[str] = Field(default_factory=list, description="Associated media links")


class WebFingerLink(BaseModel):
    """Link element within WebFinger JRD response."""

    rel: str
    type: str | None = None
    href: str | None = None
    template: str | None = None


class WebFingerResponse(BaseModel):
    """RFC 7033 WebFinger JSON Resource Descriptor."""

    subject: str
    aliases: list[str] = Field(default_factory=list)
    links: list[WebFingerLink] = Field(default_factory=list)


class NoteCreateRequest(BaseModel):
    """Payload for submitting a personal micro-note to the event stream."""

    title: str | None = None
    content: str = Field(..., min_length=1, max_length=2000)
    tags: list[str] = Field(default_factory=list)
    api_key: str | None = None
