# Project module library

This directory contains reusable Python modules and modular feature packages.

## Corporate Intelligence
The `corporate_intelligence/` package is split into small components:
- `core/` — common models, normalization and evidence scoring.
- `connectors/` — isolated public-source adapters (GLEIF, GDELT, Wikidata).
- `discovery/` — supplier/customer/partner mention classification.
- `procurement/` — tender notice normalization.
- `documents/` — optional PDF, DOCX, XLSX and TXT text extraction.
- `graph/` — mapping into the existing shared OSINT graph format.
- `tests/` — unit tests.

Each component has its own files and can be improved independently. The package does not create a second database or replace existing panel modules.

## Adding another module
Create a new snake_case folder with:
1. `__init__.py`
2. small implementation files grouped by responsibility
3. `README.md` describing purpose, inputs, outputs and limits
4. `tests/`
5. `module.json` with version, status, dependencies and integration points
6. `THIRD_PARTY_NOTICES.md` if upstream code or data is used

Do not put API keys, databases, downloaded user datasets or runtime caches in this source directory. Third-party source code must not be copied until its license and dependency chain have been reviewed.
