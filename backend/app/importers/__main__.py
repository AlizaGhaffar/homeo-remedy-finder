"""CLI: python -m app.importers load <dataset.json> | load-sample | convert-oorep <dump> <out>"""

import argparse
import sys
from pathlib import Path

from app.db import SessionLocal
from app.importers.loader import SAMPLE_MANIFEST, load_dataset
from app.importers.oorep import convert_dump
from app.importers.parsing import DataFormatError


def _convert(dump: Path, out_dir: Path) -> int:
    try:
        result = convert_dump(dump, out_dir)
    except (DataFormatError, OSError) as exc:
        print(f"Conversion failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Wrote {out_dir}: {len(result.remedies)} remedies, {len(result.grades)} grades, "
        f"{len(result.materia_medica)} materia medica remedies "
        f"({len(result.excluded_mm)} left out, see conversion_report.txt)"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.importers")
    sub = parser.add_subparsers(dest="command", required=True)
    load = sub.add_parser("load", help="Load a dataset from a dataset.json manifest")
    load.add_argument("manifest", type=Path)
    sub.add_parser("load-sample", help="Load the bundled SAMPLE dataset")
    convert = sub.add_parser("convert-oorep", help="Convert the OOREP dump into a dataset folder")
    convert.add_argument("dump", type=Path)
    convert.add_argument("out_dir", type=Path)
    args = parser.parse_args(argv)

    if args.command == "convert-oorep":
        return _convert(args.dump, args.out_dir)

    manifest = SAMPLE_MANIFEST if args.command == "load-sample" else args.manifest
    try:
        with SessionLocal() as session:
            summary = load_dataset(session, manifest)
    except (DataFormatError, OSError) as exc:
        print(f"Import failed, nothing was changed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Loaded '{summary.name}' (sample={summary.is_sample}): {summary.remedies} remedies, "
        f"{summary.rubrics} rubrics, {summary.grades} grades, "
        f"{summary.mm_sections} materia medica sections"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
