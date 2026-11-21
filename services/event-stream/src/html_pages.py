"""HTML pages that the service shows to readers."""

from html import escape

from src.activitypub import build_note
from src.models import ActivityItem


def build_note_page(domain: str, actor: str, item: ActivityItem) -> str:
    """Render the HTML page of a note, which is the `url` of its Note object.

    The `id` of the Note gives the ActivityStreams form at /objects/<id>. The
    `url` is the link for readers, so this page is HTML. The alternate link
    lets a Fediverse server that loads this page find the Note object.
    All item text is escaped. The page has no inline script or style.
    """
    note_id = escape(build_note(domain, actor, item)["id"])
    title = escape(item.title)
    content = escape(item.content)
    published = escape(item.published_at)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="alternate" type="application/activity+json" href="{note_id}">
<link rel="stylesheet" href="/static/style.css">
</head>
<body>
<main>
<article>
<h1>{title}</h1>
<p>{content}</p>
<p><time datetime="{published}">{published}</time></p>
</article>
<p><a href="/">Back to the timeline</a></p>
</main>
</body>
</html>
"""
