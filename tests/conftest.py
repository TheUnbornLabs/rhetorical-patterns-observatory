"""Shared pytest fixtures. All tests run against synthetic fixtures only —
no live API is ever called.
"""

import sys
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from analysis import storage, features, fixtures, demo_data, annotate  # noqa: E402


@pytest.fixture
def empty_db(tmp_path):
    """A migrated but empty database."""
    return storage.init_db(tmp_path / "empty.db")


@pytest.fixture(scope="module")
def demo_db(tmp_path_factory):
    """A fully-built demo database (golden + generated corpus, features,
    offline annotations). Module-scoped for speed.
    """
    db = tmp_path_factory.mktemp("demo") / "demo.db"
    conn = storage.init_db(db)
    rubric = annotate.load_rubric()
    labeled = fixtures.insert_items(conn, fixtures.load_golden())
    labeled += fixtures.insert_items(conn, demo_data.generate())
    features.run(conn)
    annotate.offline_annotate(conn, labeled, rubric_version=rubric["version"])
    return conn


@pytest.fixture(scope="module")
def rubric():
    return annotate.load_rubric()
