"""ActivityPub and ActivityStreams 2.0 generation logic."""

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
    """Generate W3C ActivityPub Person actor representation."""
    actor_uri = f"https://{domain}/users/{actor}"
    return {
        "@context": [
            "https://www.w3.org/ns/activitystreams",
            "https://w3id.org/security/v1",
        ],
        "id": actor_uri,
        "type": "Person",
        "preferredUsername": actor,
        "name": display_name,
        "summary": summary,
        "url": f"https://{domain}/",
        "inbox": f"{actor_uri}/inbox",
        "outbox": f"{actor_uri}/outbox",
        "followers": f"{actor_uri}/followers",
        "following": f"{actor_uri}/following",
        "manuallyApprovesFollowers": False,
        "discoverable": True,
    }


def format_activity_object(domain: str, actor: str, item: ActivityItem) -> dict[str, Any]:
    """Convert an ActivityItem into an ActivityStreams Note object."""
    obj_id = f"https://{domain}/objects/{item.id}"
    actor_uri = f"https://{domain}/users/{actor}"
    return {
        "id": obj_id,
        "type": "Note",
        "attributedTo": actor_uri,
        "published": item.published_at,
        "to": ["https://www.w3.org/ns/activitystreams#Public"],
        "name": item.title,
        "content": f"<p>{item.title}</p><p>{item.content}</p><p><a href=\"{item.url}\">{item.url}</a></p>",
        "url": item.url,
        "tag": [{"type": "Hashtag", "name": f"#{tag}"} for tag in item.tags],
    }


def build_outbox(
    domain: str, actor: str, items: list[ActivityItem], total_count: int
) -> dict[str, Any]:
    """Generate an ActivityStreams 2.0 OrderedCollection for the outbox."""
    actor_uri = f"https://{domain}/users/{actor}"
    ordered_items = []
    for item in items:
        note_obj = format_activity_object(domain, actor, item)
        activity = {
            "@context": "https://www.w3.org/ns/activitystreams",
            "id": f"https://{domain}/activities/{item.id}",
            "type": "Create",
            "actor": actor_uri,
            "published": item.published_at,
            "to": ["https://www.w3.org/ns/activitystreams#Public"],
            "object": note_obj,
        }
        ordered_items.append(activity)

    return {
        "@context": "https://www.w3.org/ns/activitystreams",
        "id": f"{actor_uri}/outbox",
        "type": "OrderedCollection",
        "totalItems": total_count,
        "orderedItems": ordered_items,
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
