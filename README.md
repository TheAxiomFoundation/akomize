# akomize

`akomize` converts structured legal and regulatory documents into Akoma Ntoso XML.
Generated XML is a local intermediate for downstream parsing and validation; do not
commit it to Git or upload it to R2.

The core idea is:

1. ingest a source document such as a PDF, HTML page, or existing XML
2. normalize it into a neutral document AST
3. serialize that AST into Akoma Ntoso XML
4. preserve provenance and confidence so downstream tools know what was inferred

This repo is intentionally scoped to structured legal and regulatory documents.
It is not a generic "any PDF to perfect XML" converter.

## Initial scope

The first version focuses on:

- a neutral document AST
- Akoma Ntoso serialization using the generic `doc` root and `hcontainer` sections
- PDF outline extraction via `pypdf`
- generic outline profiles for bookmarked regulations and manuals

## Why this exists

For statutes, we often already have structured source XML.
For manuals, regulations, and administrative guidance, we often only have PDFs.

`akomize` is meant to sit before encoding:

- PDF or HTML in
- normalized legal structure out
- then AutoRuleSpec and related encoding systems operate on stable sections and tables instead of raw pages

## CLI

Print a PDF outline:

```bash
uv run akomize outline /path/to/document.pdf
```

List available outline profiles:

```bash
uv run akomize profiles
```

Generate a skeleton Akoma Ntoso document from PDF bookmarks:

```bash
uv run akomize skeleton /path/to/document.pdf --title "Colorado Works Program" > out.xml
```

Force a specific outline profile:

```bash
uv run akomize skeleton /path/to/document.pdf --title "Colorado Works Program" --profile numbered > out.xml
```

## Development

```bash
uv run pytest -q
```

## Status

This is an early scaffold. It already supports:

- a typed document model
- Akoma Ntoso XML serialization
- bookmark extraction from PDFs
- raw and numbered outline profiles
- auto-detection between raw and numbered bookmark structures
- Colorado compatibility as a thin profile alias

It does not yet support:

- full text segmentation from PDFs
- table extraction from page geometry
- confidence scoring
- rich FRBR metadata inference
- schema validation against the full Akoma Ntoso XSD
