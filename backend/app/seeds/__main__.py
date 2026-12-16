"""Load reference data into the database.

uv run python -m app.seeds                 # CSV + every model under frontend/public/models
uv run python -m app.seeds --no-models
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

import app.models_registry  # noqa: F401  (registers all ORM tables)
from app.core.config import get_settings
from app.core.db import create_engine, create_session_factory
from app.seeds.loader import SeedError, seed_all

REPO = Path(__file__).resolve().parents[3]
SEEDS = REPO / "backend" / "seeds" / "verified"
DEFAULT_CSV = [
    SEEDS / "limb_bones_draft.csv",
    SEEDS / "muscles_draft.csv",
    SEEDS / "landmarks_draft.csv",
    SEEDS / "organs_draft.csv",
    SEEDS / "vessels_draft.csv",
]
DEFAULT_MODELS = REPO / "frontend" / "public" / "models"


async def main(csv_path: list[Path], models_root: Path | None) -> int:
    engine = create_engine(get_settings())
    try:
        async with create_session_factory(engine)() as session:
            report = await seed_all(session, csv_path, models_root)
    except SeedError as err:
        print(f"ERROR {err}", file=sys.stderr)
        return 1
    finally:
        await engine.dispose()
    print(f"structures: {report.structures}, translations: {report.translations}")
    print(f"models: {', '.join(report.models) or '-'}")
    print(f"questions: {report.questions} (generated, draft), quizzes: {report.quizzes}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, nargs="+", default=DEFAULT_CSV)
    parser.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS)
    parser.add_argument("--no-models", action="store_true")
    args = parser.parse_args()
    sys.exit(asyncio.run(main(args.csv, None if args.no_models else args.models_dir)))
