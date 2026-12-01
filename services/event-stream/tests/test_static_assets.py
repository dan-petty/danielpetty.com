"""Tests for the static assets that the service serves."""

from pathlib import Path

STYLESHEET = Path(__file__).resolve().parents[1] / "src" / "static" / "style.css"


def test_stylesheet_has_no_trailing_whitespace() -> None:
    """No line of the stylesheet ends with a space or a tab."""
    lines = STYLESHEET.read_text(encoding="utf-8").splitlines()
    offenders = [
        f"line {number}: {line!r}"
        for number, line in enumerate(lines, start=1)
        if line != line.rstrip()
    ]

    assert offenders == []
