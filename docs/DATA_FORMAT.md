# Dataset format

A dataset is a folder with a `dataset.json` manifest and three files. Load it with:

```bash
cd backend
python -m app.importers load path/to/dataset.json
```

The import checks **every** row before it changes anything. If any row is wrong it stops,
prints the line number, and leaves the existing data untouched. If the import succeeds it
**replaces** all repertory and materia medica data in a single transaction.

## `dataset.json`

```json
{
  "name": "Kent's Repertory + Boericke's Materia Medica (edition …)",
  "is_sample": false,
  "remedies": "remedies.csv",
  "kent_rubrics": "kent_rubrics.csv",
  "materia_medica": "boericke.json"
}
```

`is_sample: true` shows a yellow "SAMPLE DATA – not for clinical use" banner in the app.

## `remedies.csv` (UTF-8)

| column | meaning |
|---|---|
| `abbrev` | Kent abbreviation, unique (e.g. `Acon.`) |
| `name` | Full remedy name (e.g. `Aconitum napellus`) |

## `kent_rubrics.csv` (UTF-8): one row per rubric × remedy

| column | meaning |
|---|---|
| `chapter` | Kent chapter, e.g. `HEAD` |
| `rubric` | Rubric path inside the chapter, levels joined by ` > `, e.g. `Pain > morning` |
| `remedy` | Remedy abbreviation; must exist in `remedies.csv` |
| `grade` | `1` plain, `2` italic, `3` bold caps |

The full rubric shown in the app is `chapter > rubric`, e.g. `HEAD > Pain > morning`.
The same remedy may not appear twice in one rubric.

## `boericke.json`

```json
{
  "source": "Boericke's Materia Medica, …",
  "remedies": [
    {
      "abbrev": "Acon.",
      "sections": [
        { "heading": "Mind", "body": "…" },
        { "heading": "Head", "body": "…" }
      ]
    }
  ]
}
```

Sections are shown in the order given. A remedy may have no materia medica entry.

## Converting real data

The OOREP dump is converted with `python -m app.importers convert-oorep <oorep.sql.gz> <out_dir>`
(see README, "Loading the real data"). The `kent_rubrics.csv` file name is kept for the
repertory file even though its data comes from Repertorium Publicum.

If your Kent/Boericke files come in another format (another CSV layout, XML, a database
export), share a sample and a small converter will be added. Nothing gets guessed or filled in.
