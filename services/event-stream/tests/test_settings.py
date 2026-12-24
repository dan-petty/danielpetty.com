"""Tests for the settings that the service reads from the environment (issue #27)."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from src.settings import Settings

SERVICE_DIR = Path(__file__).resolve().parent.parent
README = SERVICE_DIR / "README.md"


def _start(**changes: str | None) -> subprocess.CompletedProcess[str]:
    """Import src.main in a new interpreter, as uvicorn does at start.

    A value of None removes the variable from the environment.
    """
    env = dict(os.environ)
    for name, value in changes.items():
        if value is None:
            env.pop(name, None)
        else:
            env[name] = value
    return subprocess.run(
        [sys.executable, "-c", "import src.main"],
        cwd=SERVICE_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def test_start_succeeds_with_app_domain() -> None:
    """With APP_DOMAIN set, src.main imports with no error."""
    result = _start(APP_DOMAIN="example.com")

    assert result.returncode == 0, result.stderr


def test_start_fails_without_app_domain() -> None:
    """Without APP_DOMAIN the service stops at start, and the error names the setting."""
    result = _start(APP_DOMAIN=None, NOTE_API_KEY="note-key-in-env")

    assert result.returncode != 0
    assert "validation error for Settings" in result.stderr
    assert re.search(r"^APP_DOMAIN\n\s+Field required", result.stderr, re.MULTILINE)
    # The error shows no input value, so a token cannot get into the log.
    assert "note-key-in-env" not in result.stderr


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("HARVEST_INTERVAL_SECONDS", "0"),
        ("HARVEST_INTERVAL_SECONDS", "59"),
        ("BLOG_RSS_URLS", "http://example.com/feed.xml"),
        ("BLOG_RSS_URLS", "https://example.com/feed.xml,ftp://example.com/feed.xml"),
        ("PIXELFED_URL", "javascript:alert(1)"),
        ("SITE_URL", "example.com"),
        ("FEED_URL", "javascript:alert(1)"),
        ("METRICS_PORT", "0"),
        ("METRICS_PORT", "65536"),
    ],
)
def test_start_fails_with_value_that_is_not_valid(name: str, value: str) -> None:
    """A value that is not valid stops the start, and the error names the setting."""
    result = _start(**{name: value})

    assert result.returncode != 0
    assert "validation error for Settings" in result.stderr
    assert re.search(rf"^{name}(\.\d+)?\n", result.stderr, re.MULTILINE)


def test_blog_rss_urls_is_a_comma_separated_list(monkeypatch: pytest.MonkeyPatch) -> None:
    """BLOG_RSS_URLS splits on commas and ignores empty items."""
    monkeypatch.setenv(
        "BLOG_RSS_URLS", " https://a.example.com/feed.xml, ,https://b.example.com/atom.xml,"
    )

    settings = Settings()

    assert [str(url) for url in settings.BLOG_RSS_URLS] == [
        "https://a.example.com/feed.xml",
        "https://b.example.com/atom.xml",
    ]


def test_empty_values_use_the_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Compose passes ${NAME:-} as an empty value. An empty value counts as unset."""
    for name in Settings.model_fields:
        if name != "APP_DOMAIN":
            monkeypatch.setenv(name, "")

    settings = Settings()

    assert settings.ACTOR_NAME == "dan"
    assert settings.HARVEST_INTERVAL_SECONDS == 300
    assert settings.METRICS_PORT == 9090
    assert settings.BLOG_RSS_URLS == []
    assert settings.PIXELFED_URL is None
    assert settings.SITE_URL is None
    assert settings.FEED_URL is None
    assert settings.GITHUB_TOKEN.get_secret_value() == ""
    assert settings.NOTE_API_KEY.get_secret_value() == ""


def test_empty_app_domain_stops_the_start(monkeypatch: pytest.MonkeyPatch) -> None:
    """An empty APP_DOMAIN counts as unset, so it does not pass as a host."""
    monkeypatch.setenv("APP_DOMAIN", "")

    with pytest.raises(ValueError, match="APP_DOMAIN"):
        Settings()


def test_tokens_are_hidden(monkeypatch: pytest.MonkeyPatch) -> None:
    """The settings hold the two tokens as SecretStr, so a repr does not show them."""
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_secret")
    monkeypatch.setenv("NOTE_API_KEY", "note-secret")

    settings = Settings()

    assert "**********" in repr(settings)
    for text in (repr(settings), str(settings)):
        assert "ghp_secret" not in text
        assert "note-secret" not in text
    assert settings.GITHUB_TOKEN.get_secret_value() == "ghp_secret"


def test_readme_settings_table_lists_each_setting() -> None:
    """The README table has one row for each setting, and marks only the required ones."""
    text = README.read_text(encoding="utf-8")
    section = text.split("\n## Settings\n", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("| `") and len(cells) >= 4:
            rows[cells[0].strip("`")] = cells

    assert set(rows) == set(Settings.model_fields)
    for name, field in Settings.model_fields.items():
        assert rows[name][3] == ("yes" if field.is_required() else "no"), name
