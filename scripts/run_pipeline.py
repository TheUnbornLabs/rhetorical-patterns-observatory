"""Rhetorical Patterns Observatory — pipeline runner.

Flags (composable):
  --collect        Live collection (Reddit + RSS). Needs .env credentials.
  --analyze        Layer-1 features + Layer-2 LLM annotation. Needs API key.
  --aggregate      Compute findings.json + findings.csv into site/data/.
  --build          Build the static site into site/dist/.
  --purge          Delete raw items + hashes older than 180 days (retention).
  --demo           Full synthetic pipeline (fixtures -> features -> offline
                   annotate -> aggregate -> build) with ZERO credentials.

Options:
  --db PATH        SQLite path (default data/observatory.db; demo uses data/demo.db).
  --model NAME     Annotation model id (default from .env ANTHROPIC_MODEL).
  --sample N       Annotate only N pending items (cheap partial pass).

Examples:
  python scripts/run_pipeline.py --demo
  python scripts/run_pipeline.py --collect --analyze --aggregate --build
  python scripts/run_pipeline.py --purge
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from analysis import storage, features, aggregate, annotate  # noqa: E402
from analysis import fixtures as fx  # noqa: E402
from collector._common import load_env  # noqa: E402

SITE_DATA = _REPO / "site" / "data"


def cmd_demo(args) -> None:
    db = args.db or (_REPO / "data" / "demo.db")
    if Path(db).exists():
        Path(db).unlink()  # fresh, reproducible demo
    conn = storage.init_db(db)
    rubric = annotate.load_rubric()
    rv = rubric["version"]

    print("[demo] loading synthetic fixtures (golden + generated corpus)…")
    from analysis import demo_data
    labeled = fx.insert_items(conn, fx.load_golden())
    labeled += fx.insert_items(conn, demo_data.generate())
    n_items = conn.execute("SELECT COUNT(*) c FROM items").fetchone()["c"]
    print(f"[demo] {n_items} synthetic items loaded.")

    print("[demo] Layer-1 features…")
    nf = features.run(conn)
    print(f"[demo] features computed for {nf} items.")

    print("[demo] offline annotation from gold labels…")
    na = annotate.offline_annotate(conn, labeled, rubric_version=rv)
    print(f"[demo] {na} annotations written (English items only).")

    print("[demo] aggregating (Wilson CIs, n<50 suppression)…")
    aggregate.run(conn, out_dir=SITE_DATA, rubric_version=rv,
                  now=fx.REFERENCE_TS)
    print(f"[demo] findings written to {SITE_DATA}.")

    print("[demo] building site…")
    _build()
    print("[demo] done. Open site/dist/index.html")


def cmd_collect(args) -> None:
    env = load_env()
    conn = storage.init_db(args.db or (_REPO / "data" / "observatory.db"))
    from collector import praw_collector, rss_collector
    print("[collect] Reddit (time-windowed, official Data API)…")
    r = praw_collector.collect(conn, env=env)
    print(f"[collect] reddit stored={r['stored']} skipped_lang={r['skipped_lang']}")
    print("[collect] News RSS…")
    rss = rss_collector.collect(conn, env=env)
    print(f"[collect] rss {rss}")


def cmd_analyze(args) -> None:
    env = load_env()
    conn = storage.init_db(args.db or (_REPO / "data" / "observatory.db"))
    print("[analyze] Layer-1 features…")
    nf = features.run(conn)
    print(f"[analyze] features for {nf} items.")
    model = args.model or env.get("ANTHROPIC_MODEL") or "claude-sonnet-5"
    print(f"[analyze] Layer-2 annotation with {model}…")
    res = annotate.llm_annotate(conn, model=model, sample=args.sample)
    print(f"[analyze] {res}")


def cmd_aggregate(args) -> None:
    conn = storage.init_db(args.db or (_REPO / "data" / "observatory.db"))
    rubric = annotate.load_rubric()
    aggregate.run(conn, out_dir=SITE_DATA, rubric_version=rubric["version"],
                  model_id=args.model)
    print(f"[aggregate] findings written to {SITE_DATA}.")


def cmd_purge(args) -> None:
    conn = storage.init_db(args.db or (_REPO / "data" / "observatory.db"))
    res = storage.purge_expired(conn)
    print(f"[purge] {res}")


def _build() -> None:
    sys.path.insert(0, str(_REPO / "site"))
    import build_site
    print(f"[build] {build_site.build()}")


def cmd_build(args) -> None:
    _build()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Rhetorical Patterns Observatory pipeline")
    p.add_argument("--collect", action="store_true")
    p.add_argument("--analyze", action="store_true")
    p.add_argument("--aggregate", action="store_true")
    p.add_argument("--build", action="store_true")
    p.add_argument("--purge", action="store_true")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--db", default=None)
    p.add_argument("--model", default=None)
    p.add_argument("--sample", type=int, default=None)
    args = p.parse_args(argv)

    if not any([args.collect, args.analyze, args.aggregate, args.build, args.purge, args.demo]):
        p.print_help()
        return 1

    if args.demo:
        cmd_demo(args)
        return 0
    if args.collect:
        cmd_collect(args)
    if args.analyze:
        cmd_analyze(args)
    if args.aggregate:
        cmd_aggregate(args)
    if args.build:
        cmd_build(args)
    if args.purge:
        cmd_purge(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
