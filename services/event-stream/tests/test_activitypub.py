"""Unit tests for ActivityPub and WebFinger generation."""

from src.activitypub import (
    build_actor,
    build_nodeinfo,
    build_outbox,
    build_webfinger,
    format_activity_object,
)
from src.models import ActivityItem


def test_build_webfinger() -> None:
    """Validate RFC 7033 WebFinger structure and URIs."""
    jrd = build_webfinger("example.com", "dan")
    assert jrd.subject == "acct:dan@example.com"
    assert "https://example.com/users/dan" in jrd.aliases
    links = {link.rel: link.href for link in jrd.links}
    assert links.get("self") == "https://example.com/users/dan"
    assert links.get("http://webfinger.net/rel/profile-page") == "https://example.com/"


def test_build_actor() -> None:
    """Validate ActivityPub Person representation."""
    actor = build_actor("example.com", "dan", "Dan Petty", "Personal stream")
    assert actor["id"] == "https://example.com/users/dan"
    assert actor["type"] == "Person"
    assert actor["preferredUsername"] == "dan"
    assert actor["name"] == "Dan Petty"
    assert actor["outbox"] == "https://example.com/users/dan/outbox"


def test_build_actor_does_not_advertise_follow() -> None:
    """The actor cannot be followed, so it shows no follow links (issue #8)."""
    actor = build_actor("example.com", "dan", "Dan Petty", "Personal stream")
    for key in ("inbox", "followers", "following", "manuallyApprovesFollowers"):
        assert key not in actor
    # No publicKey exists, so the security context has no term to define.
    assert actor["@context"] == "https://www.w3.org/ns/activitystreams"


def test_build_outbox() -> None:
    """Validate ActivityStreams 2.0 OrderedCollection outbox formatting."""
    items = [
        ActivityItem(
            id="test-1",
            source="github",
            source_id="123",
            title="Pushed commit",
            content="Fixed bug",
            url="https://example.com/commit/123",
            published_at="2026-09-14T12:00:00Z",
            tags=["code"],
        )
    ]
    outbox = build_outbox("example.com", "dan", items, 1)
    assert outbox["type"] == "OrderedCollection"
    assert outbox["totalItems"] == 1
    assert len(outbox["orderedItems"]) == 1

    activity = outbox["orderedItems"][0]
    assert activity["type"] == "Create"
    assert activity["actor"] == "https://example.com/users/dan"
    assert activity["object"]["name"] == "Pushed commit"


def test_build_nodeinfo() -> None:
    """Validate NodeInfo 2.0 structure."""
    nodeinfo = build_nodeinfo("example.com")
    assert nodeinfo["version"] == "2.0"
    assert "activitypub" in nodeinfo["protocols"]
    assert nodeinfo["openRegistrations"] is False


def test_format_activity_object_escapes_html() -> None:
    """Escape <, >, & and quotes in the title, content and URL of the Note HTML."""
    item = ActivityItem(
        id="note-1",
        source="note",
        source_id="note-1",
        title='<img src=x onerror="alert(1)">',
        content="Tom & Jerry's <b>show</b>",
        url='https://example.com/?a=1&b="2"',
        published_at="2026-09-14T12:00:00Z",
    )
    content = format_activity_object("example.com", "dan", item)["content"]

    assert "<img" not in content
    assert "<b>" not in content
    assert "<p>&lt;img src=x onerror=&quot;alert(1)&quot;&gt;</p>" in content
    assert "<p>Tom &amp; Jerry&#x27;s &lt;b&gt;show&lt;/b&gt;</p>" in content
    escaped_url = "https://example.com/?a=1&amp;b=&quot;2&quot;"
    assert f'<a href="{escaped_url}">{escaped_url}</a>' in content
