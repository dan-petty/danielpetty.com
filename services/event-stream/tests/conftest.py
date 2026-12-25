"""Shared test setup: a known environment for the service settings."""

import importlib
import os
from collections.abc import Callable, Iterator
from types import ModuleType

import pytest

# The service reads these variables when src.main is imported. Remove the
# values of the shell, so that each test starts from the same environment.
SETTING_NAMES = (
    "APP_DOMAIN",
    "ACTOR_NAME",
    "DISPLAY_NAME",
    "SUMMARY",
    "GITHUB_USERNAME",
    "GITHUB_TOKEN",
    "NOTE_API_KEY",
    "BLOG_RSS_URLS",
    "HARVEST_INTERVAL_SECONDS",
    "EVENT_DB_PATH",
    "PIXELFED_URL",
    "METRICS_PORT",
    "SITE_URL",
    "FEED_URL",
)
BASE_ENV = {"APP_DOMAIN": "example.com", "ACTOR_NAME": "dan"}

for _name in SETTING_NAMES:
    os.environ.pop(_name, None)
os.environ.update(BASE_ENV)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Run the browser tests last.

    Playwright keeps its event loop open in this thread until the session ends, and an asyncio
    test cannot start another loop there.
    """
    items.sort(key=lambda item: "playwright" in getattr(item, "fixturenames", ()))


@pytest.fixture
def main_with_env() -> Iterator[Callable[..., ModuleType]]:
    """Return a function that imports src.main again with more settings in the environment.

    After the test, the fixture restores the environment and imports src.main
    again, so the next test gets the module of the base environment.
    """
    from src import main

    with pytest.MonkeyPatch.context() as patch:

        def load(**env: str) -> ModuleType:
            for name, value in env.items():
                patch.setenv(name, value)
            return importlib.reload(main)

        yield load
    importlib.reload(main)
