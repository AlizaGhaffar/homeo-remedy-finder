"""Convert the OOREP PostgreSQL dump into our dataset format (docs/DATA_FORMAT.md).

Source: https://github.com/nondeterministic/oorep (file oorep.sql.gz).
Uses repertory "publicum" (Repertorium Publicum, V. Polony 2008, Kent-based, GPL v3)
and materia medica "boericke" (Boericke's Pocket Manual, 1906, public domain).

The dump is only parsed as text (COPY blocks); no SQL from it is ever executed.
Nothing is guessed: rows that cannot be linked exactly are left out and listed in
the conversion report.
"""

import csv
import gzip
import json
import re
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from app.importers.parsing import PATH_SEPARATOR, DataFormatError

REPERTORY = "publicum"
MATERIA_MEDICA = "boericke"
NULL = r"\N"
END_OF_COPY = "\\."
ROOT_MOTHER = "-1"
TABLES = ("chapter", "remedy", "rubric", "rubricremedy", "mminfo", "mmchapter", "mmsection")
DATASET_NAME = (
    "Repertorium Publicum (V. Polony 2008, based on Kent's Repertory, GPL v3) + "
    "Boericke's Pocket Manual of Homoeopathic Materia Medica (1906), via OOREP"
)

# Boericke chapters whose heading is only a spelling variant or synonym of the linked
# remedy's name (checked by hand). Any other heading/remedy mismatch is left out.
ACCEPTED_NAME_VARIANTS: dict[str, str] = {
    "ALUMINA SILICATA": "Alum-sil.",
    "ANTHRACOKALI": "Anthro.",
    "APIS MELLIFICA": "Apis",
    "APOMORPHINUM": "Apom.",
    "ASARUM EUROPAEUM": "Asar.",
    "ASTACUS FLUVIATILIS": "Astac.",
    "BAROSMA CRENULATUM": "Baros.",
    "CAMPHORA": "Camph.",
    "CHLOROFORMIUM": "Chlf.",
    "CINNAMOMUM CEYLANICUM": "Cinnam.",
    "CITRUS VULGARIS": "Cit-a.",
    "DAMIANA": "Dam.",
    "EPIPHEGUS VIRGINIANA": "Epiph.",
    "GETTYSBURG WATER": "Get.",
    "GUARANA": "Paull-s.",
    "HELODERMA": "Helo.",
    "HOMARUS": "Hom.",
    "JOANESIA ASOCA": "Jon.",
    "KALIUM SILICICUM": "Kali-sil.",
    "LACHESIS MUTUS": "Lach.",
    "LOLEUM TEMULENTUM": "Lol.",
    "LYCOPERSICUM ESCULENTUM": "Lycpr.",
    "MANGANUM ACETICUM": "Mang.",
    "METHYLENUM COERULEUM": "Methyl-bl.",
    "MILLEFOLIUM": "Mill.",
    "MORPHINUM": "Morph.",
    "NARCISSUS PSEUDONARCISSUS": "Narc-ps.",
    "OSMIUM": "Osm.",
    "QUEBRACHO": "Quebr.",
    "QUERCUS E GLANDIBUS": "Querc.",
    "SCUTELLARIA LATERIFOLIA": "Scut.",
    "STILLINGIA SILVATICA": "Still.",
    "THALLIUM METALLICUM": "Thal.",
    "THYROIDINUM": "Thyr.",
    "TONGO-DIPTERIX ODORATA": "Tong.",
    "TUBERCULINUM": "Tub.",
    "UPAS TIEUT": "Upa.",
}

# Common rubrics printed for the doctor to compare against her own Kent book.
SPOT_CHECK_RUBRICS: tuple[str, ...] = (
    "MIND > anxiety",
    "MIND > fear",
    "MIND > irritability",
    "HEAD > pain > morning",
    "VERTIGO > morning",
    "STOMACH > nausea",
    "STOMACH > thirst",
    "COUGH > dry",
    "SLEEP > sleeplessness",
    "FEVER > heat in general",
)

# A last level made of only one of these words is a dangling preposition:
# "fear > death > of" says the same as "fear > death".
DANGLING_LEVELS = frozenset({"of", "for", "in", "from"})

_COPY_HEADER = re.compile(r"^COPY public\.(\w+) \(([^)]*)\) FROM stdin;$")
_ESCAPES = {"b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v", "\\": "\\"}

Row = dict[str, str | None]


@dataclass
class ConversionResult:
    remedies: list[tuple[str, str]]
    grades: list[tuple[str, str, str, int]]
    materia_medica: list[dict]
    excluded_mm: list[str] = field(default_factory=list)
    malformed_rubrics: list[str] = field(default_factory=list)
    conflicting_grades: list[str] = field(default_factory=list)
    duplicate_rubrics: list[str] = field(default_factory=list)
    skipped_grades: int = 0


def unescape_copy_field(raw: str) -> str | None:
    """Decode one PostgreSQL COPY text-format field (\\N is NULL)."""
    if raw == NULL:
        return None
    return re.sub(r"\\(.)", lambda m: _ESCAPES.get(m.group(1), m.group(1)), raw)


def read_copy_blocks(lines: Iterable[str], tables: Iterable[str] = TABLES) -> dict[str, list[Row]]:
    """Collect the rows of the wanted COPY blocks as {table: [ {column: value} ]}."""
    wanted = set(tables)
    blocks: dict[str, list[Row]] = {}
    columns: list[str] | None = None
    table = ""
    for line in lines:
        line = line.rstrip("\r\n")
        if columns is None:
            match = _COPY_HEADER.match(line)
            if match and match.group(1) in wanted:
                table, columns = match.group(1), [c.strip() for c in match.group(2).split(",")]
                blocks[table] = []
            continue
        if line == END_OF_COPY:
            columns = None
            continue
        values = line.split("\t")
        if len(values) != len(columns):
            raise DataFormatError(f"{table}: expected {len(columns)} fields, got {len(values)}")
        blocks[table].append(dict(zip(columns, map(unescape_copy_field, values), strict=True)))
    missing = wanted - blocks.keys()
    if missing:
        raise DataFormatError(f"dump is missing tables: {', '.join(sorted(missing))}")
    return blocks


def normalize_name(name: str) -> str:
    """Lowercase ASCII words only, for comparing remedy names."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in ascii_name.lower()).split())


def _alt_names(raw: str | None) -> list[str]:
    """Parse a PostgreSQL text array like {a,"b c"} into its items."""
    if not raw:
        return []
    return [m.group(1) or m.group(2) for m in re.finditer(r'"([^"]*)"|([^,{}]+)', raw)]


def heading_matches_remedy(heading: str, remedy: Row) -> bool:
    """True if a Boericke heading starts with the remedy's name or an alternative name."""
    names = [remedy["namelong"] or "", *_alt_names(remedy["namealt"])]
    target = normalize_name(heading)
    return any(n and target.startswith(normalize_name(n)) for n in names)


def build_rubric_paths(rubrics: list[Row]) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """Map rubric id -> (CHAPTER, 'level > level') using the mother links of the tree.

    Chapter roots are not rubrics and get no path. Rubrics with an empty level or
    '>' in their text are left out and returned as a list of their full paths.
    """
    by_id = {r["id"]: r for r in rubrics}
    paths: dict[str, tuple[str, str]] = {}
    malformed: list[str] = []
    for rubric_id in by_id:
        levels: list[str] = []
        node = by_id[rubric_id]
        while node["mother"] != ROOT_MOTHER:
            levels.append(node["path"] or "")
            if node["mother"] not in by_id or len(levels) > len(by_id):
                raise DataFormatError(f"rubric {rubric_id}: broken mother link")
            node = by_id[node["mother"]]
        if not levels:
            continue
        if any(not level or PATH_SEPARATOR in level for level in levels):
            malformed.append(f"{by_id[rubric_id]['fullpath']!r} (id {rubric_id})")
            continue
        paths[rubric_id] = ((node["path"] or "").upper(), PATH_SEPARATOR.join(reversed(levels)))
    return paths, malformed


def ordered_sections(sections: list[Row]) -> list[Row]:
    """Order one chapter's sections: the depth-1 intro, then the depth-2 successor chain."""
    intro = [s for s in sections if s["depth"] == "1"]
    body = {s["id"]: s for s in sections if s["depth"] == "2"}
    if len(intro) != 1 or len(intro) + len(body) != len(sections):
        raise DataFormatError("materia medica: unexpected section depths")
    successors = {s["succ_sec_id"] for s in body.values()}
    first = [s for s in body.values() if s["id"] not in successors]
    chain: list[Row] = []
    node = first[0] if len(first) == 1 else None
    while node is not None and len(chain) <= len(body):
        chain.append(node)
        node = body.get(node["succ_sec_id"] or "")
    if len(chain) != len(body):
        raise DataFormatError("materia medica: broken section order")
    return intro + chain


Grade = tuple[str, str, str, int]


def build_grades(
    rows: list[Row], paths: dict[str, tuple[str, str]], abbrev_of: dict[str, str]
) -> tuple[list[Grade], list[str], int]:
    """Make (chapter, rubric, remedy, grade) rows for the repertory.

    A remedy listed twice in one rubric with the same grade is kept once; with
    different grades it is left out and reported. Rows of rubrics without a path
    are counted as skipped.
    """
    found: dict[tuple[str, str, str], set[int]] = {}
    skipped = 0
    for row in rows:
        if row["rubricid"] not in paths:
            skipped += 1
            continue
        chapter, rubric = paths[row["rubricid"]]
        key = (chapter, rubric, abbrev_of[row["remedyid"]])
        found.setdefault(key, set()).add(int(row["weight"]))
    grades = [(*key, next(iter(g))) for key, g in found.items() if len(g) == 1]
    conflicts = [
        f"{c}{PATH_SEPARATOR}{r}: {a} has grades {sorted(g)}"
        for (c, r, a), g in found.items()
        if len(g) > 1
    ]
    return grades, conflicts, skipped


def drop_duplicate_rubrics(grades: list[Grade]) -> tuple[list[Grade], list[str]]:
    """Leave out rubrics like "fear > death > of" that copy their parent exactly.

    A rubric is left out only if its last level is a dangling preposition
    (DANGLING_LEVELS) and its parent rubric has exactly the same remedies with
    exactly the same grades. Its sub-rubrics are kept: their paths are full text.
    Returns the kept grades and the full paths of the rubrics left out.
    """
    by_rubric: dict[tuple[str, str], dict[str, int]] = {}
    for chapter, rubric, abbrev, grade in grades:
        by_rubric.setdefault((chapter, rubric), {})[abbrev] = grade
    dropped: set[tuple[str, str]] = set()
    for (chapter, rubric), remedies in by_rubric.items():
        parent, sep, last = rubric.rpartition(PATH_SEPARATOR)
        if sep and last in DANGLING_LEVELS and by_rubric.get((chapter, parent)) == remedies:
            dropped.add((chapter, rubric))
    kept = [g for g in grades if (g[0], g[1]) not in dropped]
    return kept, sorted(f"{c}{PATH_SEPARATOR}{r}" for c, r in dropped)


def convert_blocks(blocks: dict[str, list[Row]]) -> ConversionResult:
    """Turn parsed OOREP tables into remedies, Kent-style grades and materia medica."""
    remedies = {r["id"]: r for r in blocks["remedy"]}
    paths, malformed = build_rubric_paths([r for r in blocks["rubric"] if r["abbrev"] == REPERTORY])

    abbrev_of = {i: r["nameabbrev"] for i, r in remedies.items()}
    rows = [r for r in blocks["rubricremedy"] if r["abbrev"] == REPERTORY]
    grades, conflicts, skipped = build_grades(rows, paths, abbrev_of)
    grades, duplicates = drop_duplicate_rubrics(grades)
    used = {r["remedyid"] for r in rows if r["rubricid"] in paths}

    mm_id = next(m["id"] for m in blocks["mminfo"] if m["abbrev"] == MATERIA_MEDICA)
    sections_by_chapter: dict[str, list[Row]] = {}
    for s in blocks["mmsection"]:
        sections_by_chapter.setdefault(s["mmchapter_id"], []).append(s)

    materia: list[dict] = []
    excluded: list[str] = []
    for chapter in (c for c in blocks["mmchapter"] if c["mminfo_id"] == mm_id):
        remedy = remedies[chapter["remedy_id"]]
        heading = chapter["heading"] or ""
        accepted = heading_matches_remedy(heading, remedy) or (
            ACCEPTED_NAME_VARIANTS.get(heading) == remedy["nameabbrev"]
        )
        if not accepted:
            excluded.append(
                f"{heading!r} was linked to {remedy['nameabbrev']} ({remedy['namelong']})"
            )
            continue
        sections = ordered_sections(sections_by_chapter.get(chapter["id"], []))
        materia.append(
            {
                "abbrev": remedy["nameabbrev"],
                "sections": [
                    {"heading": s["heading"], "body": (s["content"] or "").strip()}
                    for s in sections
                ],
            }
        )
        used.add(chapter["remedy_id"])

    remedy_rows = sorted(
        ((remedies[i]["nameabbrev"], remedies[i]["namelong"]) for i in used),
        key=lambda r: r[1].lower(),
    )
    return ConversionResult(
        remedies=remedy_rows,
        grades=grades,
        materia_medica=materia,
        excluded_mm=excluded,
        malformed_rubrics=malformed,
        conflicting_grades=conflicts,
        skipped_grades=skipped,
        duplicate_rubrics=duplicates,
    )


def spot_check_text(grades: list[tuple[str, str, str, int]], rubrics: Iterable[str]) -> str:
    """Plain-text list of remedies per grade for a few rubrics, to compare with the book."""
    by_rubric: dict[str, dict[int, list[str]]] = {}
    for chapter, rubric, abbrev, grade in grades:
        by_rubric.setdefault(f"{chapter}{PATH_SEPARATOR}{rubric}", {}).setdefault(grade, []).append(
            abbrev
        )
    out = ["Spot check: compare these rubrics with Kent's Repertory (book).", ""]
    labels = {3: "Grade 3 (bold)", 2: "Grade 2 (italic)", 1: "Grade 1 (plain)"}
    for path in rubrics:
        out.append(path)
        found = by_rubric.get(path)
        if not found:
            out.append("  (not found in this repertory)")
        for grade in (3, 2, 1):
            if found and found.get(grade):
                out.append(f"  {labels[grade]}: {', '.join(sorted(found[grade], key=str.lower))}")
        out.append("")
    return "\n".join(out)


def _open_dump(path: Path) -> Iterator[str]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as handle:
        yield from handle


def convert_dump(dump: Path, out_dir: Path) -> ConversionResult:
    """Read the OOREP dump and write dataset.json + files into out_dir."""
    result = convert_blocks(read_copy_blocks(_open_dump(dump)))
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "remedies.csv").open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([("abbrev", "name"), *result.remedies])
    with (out_dir / "kent_rubrics.csv").open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([("chapter", "rubric", "remedy", "grade"), *result.grades])
    boericke = {
        "source": "Boericke's Pocket Manual (1906), via OOREP",
        "remedies": result.materia_medica,
    }
    (out_dir / "boericke.json").write_text(
        json.dumps(boericke, ensure_ascii=False), encoding="utf-8"
    )
    manifest = {
        "name": DATASET_NAME,
        "is_sample": False,
        "remedies": "remedies.csv",
        "kent_rubrics": "kent_rubrics.csv",
        "materia_medica": "boericke.json",
    }
    (out_dir / "dataset.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out_dir / "spot_check.txt").write_text(
        spot_check_text(result.grades, SPOT_CHECK_RUBRICS), encoding="utf-8"
    )
    report = [
        f"Source: {dump.name}",
        "",
        "Boericke chapters left out (linked to the wrong remedy in the source):",
        *(f"  {line}" for line in result.excluded_mm),
        "",
        "Rubrics left out (empty level in the source):",
        *(f"  {line}" for line in result.malformed_rubrics),
        "Remedy entries left out because they belong to no rubric (chapter-level lists)",
        f"or to the rubrics above: {result.skipped_grades}",
        "",
        "Remedies listed twice in one rubric with different grades (left out):",
        *(f"  {line}" for line in result.conflicting_grades),
        "",
        "Rubrics left out because they only repeat their parent (same remedies, same grades),",
        f"e.g. 'fear > death > of' next to 'fear > death': {len(result.duplicate_rubrics)}",
        *(f"  {line}" for line in result.duplicate_rubrics),
    ]
    (out_dir / "conversion_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    return result
