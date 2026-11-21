"""ActivityPub and ActivityStreams 2.0 generation logic."""

import html
from typing import Any

from src.models import ActivityItem, WebFingerLink, WebFingerResponse


def build_webfinger(domain: str, actor: str) -> WebFingerResponse:
    """Construct RFC 7033 WebFinger JRD response for the actor."""
    actor_uri = f"https://{domain}/users/{actor}"
    return WebFingerResponse(
        subject=f"acct:{actor}@{domain}",
        aliases=[actor_uri, f"https://{domain}/"],
        links=[
            WebFingerLink(
                rel="self",
                type="application/activity+json",
                href=actor_uri,
            ),
            WebFingerLink(
                rel="http://webfinger.net/rel/profile-page",
                type="text/html",
                href=f"https://{domain}/",
            ),
        ],
    )


def build_actor(domain: str, actor: str, display_name: str, summary: str) -> dict[str, Any]:
    """Generate W3C ActivityStreams Person actor representation.

    The actor cannot be followed: there is no inbox, no followers collection and
    no signing key. Thus it shows no inbox, followers or following link, and
    remote servers can only read its outbox.
    """
    actor_uri = f"https://{domain}/users/{actor}"
    return {
        "@context": "https://www.w3.org/ns/activitystreams",
        "id": actor_uri,
        "type": "Person",
        "preferredUsername": actor,
        "name": display_name,
        "summary": summary,
        "url": f"https://{domain}/",
        "outbox": f"{actor_uri}/outbox",
        "discoverable": True,
    }


def format_activity_object(domain: str, actor: str, item: ActivityItem) -> dict[str, Any]:
    """Convert an ActivityItem into an ActivityStreams Note object."""
    obj_id = f"https://{domain}/objects/{item.id}"
    actor_uri = f"https://{domain}/users/{actor}"
    # The Note content is HTML. Escape the outside text so that readers show it as text.
    title = html.escape(item.title)
    content = html.escape(item.content)
    url = html.escape(item.url)
    return {
        "id": obj_id,
        "type": "Note",
        "attributedTo": actor_uri,
        "published": item.published_at,
        "to": ["https://www.w3.org/ns/activitystreams#Public"],
        "name": item.title,
        "content": f'<p>{title}</p><p>{content}</p><p><a href="{url}">{url}</a></p>',
        "url": item.url,
        "tag": [{"type": "Hashtag", "name": f"#{tag}"} for tag in item.tags],
    }


def build_outbox(
    domain: str, actor: str, items: list[ActivityItem], total_count: int
) -> dict[str, Any]:
    """Generate an ActivityStreams 2.0 OrderedCollection for the outbox."""
    actor_uri = f"https://{domain}/users/{actor}"
    return {
        "@context": "https://www.w3.org/ns/activitystreams",
        "id": f"{actor_uri}/outbox",
        "type": "OrderedCollection",
        "totalItems": total_count,
        "orderedItems": [build_create_activity(domain, actor, item) for item in items],
    }


def build_create_activity(domain: str, actor: str, item: ActivityItem) -> dict[str, Any]:
    """Generate the Create activity of an item, served at its /activities/<id> id."""
    return {
        "@context": "https://www.w3.org/ns/activitystreams",
        "id": f"https://{domain}/activities/{item.id}",
        "type": "Create",
        "actor": f"https://{domain}/users/{actor}",
        "published": item.published_at,
        "to": ["https://www.w3.org/ns/activitystreams#Public"],
        "object": format_activity_object(domain, actor, item),
    }


def build_note(domain: str, actor: str, item: ActivityItem) -> dict[str, Any]:
    """Generate the standalone Note of an item, served at its /objects/<id> id."""
    return {
        "@context": "https://www.w3.org/ns/activitystreams",
        **format_activity_object(domain, actor, item),
    }


def build_nodeinfo(domain: str, software_version: str = "0.1.0") -> dict[str, Any]:
    """Generate NodeInfo 2.0 protocol descriptor."""
    return {
        "version": "2.0",
        "software": {
            "name": "danielpetty-eventstream",
            "version": software_version,
        },
        "protocols": ["activitypub"],
        "services": {"inbound": [], "outbound": ["atom1.0", "rss2.0"]},
        "openRegistrations": False,
        "usage": {"users": {"total": 1, "activeHalfyear": 1, "activeMonth": 1}},
        "metadata": {
            "nodeName": f"{domain} Personal Fediverse Node",
            "nodeDescription": "Personal public internet activity stream and Pixelfed integration",
        },
    }
