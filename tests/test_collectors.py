"""Collectors: pure helpers tested against synthetic inputs. No live API calls;
network-dependent paths are only imported, never invoked.
"""

import pytest

from collector import rss_collector, youtube_collector, _common


def test_rss_on_topic_filter():
    assert rss_collector._is_on_topic("Global fertility rate hits record low")
    assert rss_collector._is_on_topic("Childfree adults report high satisfaction")
    assert not rss_collector._is_on_topic("Local football team wins the cup")


def test_language_helper_fallback_without_langdetect(monkeypatch):
    # Simulate langdetect not installed -> 'unknown' (never silently 'en').
    import builtins
    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "langdetect":
            raise ImportError("simulated")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    assert _common.detect_language("hello world") == "unknown"
    assert _common.is_english("hello world") is False


def test_youtube_disabled_by_default():
    with pytest.raises(SystemExit):
        youtube_collector.collect(None, env={})  # not enabled -> refuses to run


def test_youtube_requires_both_flag_and_key():
    assert youtube_collector._enabled({"YOUTUBE_ENABLED": "true", "YOUTUBE_API_KEY": "k"})
    assert not youtube_collector._enabled({"YOUTUBE_ENABLED": "true"})
    assert not youtube_collector._enabled({"YOUTUBE_API_KEY": "k"})


def test_load_env_precedence(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("FOO=fromfile\nBAR=barval\n", encoding="utf-8")
    monkeypatch.setenv("FOO", "fromenv")
    merged = _common.load_env(str(env_file))
    assert merged["FOO"] == "fromenv"   # os.environ wins
    assert merged["BAR"] == "barval"    # file value used when env absent


def test_collectors_import_without_network():
    # Importing the modules must not require praw/feedparser/googleapiclient.
    from collector import praw_collector  # noqa: F401
    assert hasattr(praw_collector, "collect")
