import json
from pathlib import Path

import pytest

from src.publishing import browser


@pytest.fixture(autouse=True)
def cookies_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(browser, "COOKIES_DIR", tmp_path)
    return tmp_path


def _write_cookie(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")


def test_has_cookie_missing() -> None:
    assert not browser.has_cookie("xiaohongshu")


def test_has_cookie_invalid_json() -> None:
    _write_cookie(browser.cookie_path("xiaohongshu"), "not json")
    assert not browser.has_cookie("xiaohongshu")


def test_has_cookie_empty_cookies() -> None:
    _write_cookie(browser.cookie_path("xiaohongshu"), json.dumps({"cookies": []}))
    assert not browser.has_cookie("xiaohongshu")


def test_has_cookie_valid() -> None:
    _write_cookie(
        browser.cookie_path("xiaohongshu"),
        json.dumps({"cookies": [{"name": "a", "value": "b"}]}),
    )
    assert browser.has_cookie("xiaohongshu")
