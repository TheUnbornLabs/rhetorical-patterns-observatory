"""Site build + the experimental-module publication firewall."""

import sys
from pathlib import Path

from analysis import aggregate, fixtures
from analysis.experimental import clustering

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "site"))
import build_site  # noqa: E402


def test_build_produces_four_pages_with_injected_data(demo_db):
    # Generate the findings bridge, then build.
    aggregate.run(demo_db, out_dir=_REPO / "site" / "data",
                  rubric_version="0.2.0", now=fixtures.REFERENCE_TS)
    res = build_site.build()
    dist = Path(res["dist"])
    for page in ("index.html", "methodology.html", "rubric.html", "about.html"):
        html = (dist / page).read_text(encoding="utf-8")
        assert "window.FINDINGS" in html
        assert "window.RUBRIC" in html
        # honesty line travels on every page
        assert "Measures rhetorical patterns, not honesty or intent." in html
    # data downloads present
    assert (dist / "data" / "findings.json").exists()
    assert (dist / "data" / "findings.csv").exists()


def test_home_lists_downloads_and_captions(demo_db):
    aggregate.run(demo_db, out_dir=_REPO / "site" / "data",
                  rubric_version="0.2.0", now=fixtures.REFERENCE_TS)
    build_site.build()
    home = (_REPO / "site" / "dist" / "index.html").read_text(encoding="utf-8")
    assert "findings.csv" in home
    assert "What this shows" in home and "What this does not show" in home


def test_experimental_clustering_is_not_publishable(demo_db):
    assert clustering.PUBLISHABLE is False
    res = clustering.run(demo_db)
    assert res["publishable"] is False
    assert "UNPUBLISHED" in res["caveat"]


def test_findings_never_reference_experimental():
    findings_path = _REPO / "site" / "data" / "findings.json"
    if findings_path.exists():
        text = findings_path.read_text(encoding="utf-8").lower()
        assert "cluster" not in text
        assert "coordination" not in text
