"""SQLite persistence layer for normalized activity events."""

import json
import sqlite3
from pathlib import Path

import aiosqlite

from src.models import ActivityItem

SCHEMA = """
CREATE TABLE IF NOT EXISTS activities (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    url TEXT NOT NULL,
    published_at TEXT NOT NULL,
    tags_json TEXT NOT NULL,
    media_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, source_id)
);
CREATE INDEX IF NOT EXISTS idx_activities_published ON activities (published_at DESC);
CREATE INDEX IF NOT EXISTS idx_activities_source ON activities (source);
"""


def _to_item(row: sqlite3.Row) -> ActivityItem:
    """Return the item of a row with the columns id to media_json, in table order."""
    return ActivityItem(
        id=row[0],
        source=row[1],
        source_id=row[2],
        title=row[3],
        content=row[4],
        url=row[5],
        published_at=row[6],
        tags=json.loads(row[7]),
        media_urls=json.loads(row[8]),
    )


class ActivityStore:
    """Async SQLite-backed storage for activity feed entries."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    async def initialize(self) -> None:
        """Create database directory and table schema if not present.

        WAL journal mode lets SSE readers poll while the harvester writes.
        The mode is persistent in the database file, so one PRAGMA here
        applies to every later connection.
        """
        path = Path(self.db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("PRAGMA journal_mode=WAL")
            await db.executescript(SCHEMA)
            await db.commit()

    async def save_activity(self, item: ActivityItem, *, keep_text: bool = False) -> bool:
        """Store an activity entry idempotently. Returns True if inserted, False if duplicate.

        With ``keep_text``, an entry that is in the store keeps its title and its content.
        """
        query = """
        INSERT INTO activities (
            id, source, source_id, title, content, url, published_at, tags_json, media_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(source, source_id) DO UPDATE SET
            title=CASE WHEN ? THEN title ELSE excluded.title END,
            content=CASE WHEN ? THEN content ELSE excluded.content END,
            url=excluded.url,
            tags_json=excluded.tags_json
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                query,
                (
                    item.id,
                    item.source,
                    item.source_id,
                    item.title,
                    item.content,
                    item.url,
                    item.published_at,
                    json.dumps(item.tags),
                    json.dumps(item.media_urls),
                    keep_text,
                    keep_text,
                ),
            )
            await db.commit()
            return cursor.rowcount > 0

    async def get_recent(self, limit: int = 50, offset: int = 0) -> list[ActivityItem]:
        """Fetch chronologically ordered activities descending from most recent."""
        query = """
        SELECT id, source, source_id, title, content, url, published_at, tags_json, media_json
        FROM activities
        ORDER BY published_at DESC
        LIMIT ? OFFSET ?
        """
        async with (
            aiosqlite.connect(self.db_path) as db,
            db.execute(query, (limit, offset)) as cursor,
        ):
            return [_to_item(row) for row in await cursor.fetchall()]

    async def get_github_work(
        self, types: tuple[str, ...], since: str, limit: int
    ) -> list[ActivityItem]:
        """Fetch the newest GitHub items that have one of the type tags, published at since or later.

        This is an allow list: an item of another source or of another type never matches.
        since is ISO 8601 UTC in the format of published_at, so the text comparison sorts by date.
        """
        query = """
        SELECT id, source, source_id, title, content, url, published_at, tags_json, media_json
        FROM activities
        WHERE source = 'github'
          AND published_at >= ?
          AND EXISTS (
              SELECT 1 FROM json_each(tags_json)
              WHERE value IN (SELECT value FROM json_each(?))
          )
        ORDER BY published_at DESC
        LIMIT ?
        """
        async with (
            aiosqlite.connect(self.db_path) as db,
            db.execute(query, (since, json.dumps(types), limit)) as cursor,
        ):
            return [_to_item(row) for row in await cursor.fetchall()]

    async def latest_rowid(self) -> int:
        """Return the rowid of the newest stored item, or 0 when the store is empty.

        SQLite gives each new row a rowid one higher than the highest rowid,
        so the rowid gives the store order. The upsert of save_activity keeps
        the rowid of an item that it updates.
        """
        async with (
            aiosqlite.connect(self.db_path) as db,
            db.execute("SELECT COALESCE(MAX(rowid), 0) FROM activities") as cursor,
        ):
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def get_after(self, rowid: int, limit: int = 100) -> list[tuple[int, ActivityItem]]:
        """Fetch the items stored after rowid, oldest first, each with its rowid."""
        query = """
        SELECT rowid, id, source, source_id, title, content, url, published_at, tags_json, media_json
        FROM activities
        WHERE rowid > ?
        ORDER BY rowid
        LIMIT ?
        """
        async with (
            aiosqlite.connect(self.db_path) as db,
            db.execute(query, (rowid, limit)) as cursor,
        ):
            return [(row[0], _to_item(row[1:])) for row in await cursor.fetchall()]

    async def check(self, timeout: float) -> None:
        """Run one short query. Raise sqlite3.Error when the store cannot answer.

        timeout is the time in seconds that SQLite waits for a lock.
        """
        async with aiosqlite.connect(self.db_path, timeout=timeout) as db:
            await db.execute("SELECT 1 FROM activities LIMIT 1")

    async def count(self) -> int:
        """Count total stored activities."""
        async with (
            aiosqlite.connect(self.db_path) as db,
            db.execute("SELECT COUNT(*) FROM activities") as cursor,
        ):
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def get_by_id(self, item_id: str) -> ActivityItem | None:
        """Fetch an activity item by its unique ID."""
        query = """
        SELECT id, source, source_id, title, content, url, published_at, tags_json, media_json
        FROM activities
        WHERE id = ?
        """
        async with (
            aiosqlite.connect(self.db_path) as db,
            db.execute(query, (item_id,)) as cursor,
        ):
            row = await cursor.fetchone()
            return _to_item(row) if row else None
