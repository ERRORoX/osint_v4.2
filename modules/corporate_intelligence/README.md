# Corporate Intelligence Modules

A modular, dependency-light component library for the OSINT Panel corporate research workflow.

## Design rules
- One module = one directory; implementation is split by responsibility.
- Provider adapters return normalized records; they do not write directly to SQLite.
- The existing `backend/db/corporate_store.py` remains the persistence authority.
- The existing `backend/db/graph_store.py` remains the shared graph authority.
- Every finding retains source, URL, excerpt, capture time and confidence rationale.
- A mention is not a verified supplier/customer relationship.
- Network calls use bounded timeouts, response-size limits and public HTTPS endpoints.
- API keys are read from environment variables only; never commit secrets.
- Optional dependencies must not prevent the core panel from starting.

## Layout
- `core/`: common data contracts, company-name normalization and evidence scoring.
- `connectors/`: isolated public-source provider adapters.
- `discovery/`: supplier/customer/partner lead classification.
- `documents/`: public-document text extraction helpers.
- `graph/`: safe conversion into shared graph payloads.
- `procurement/`: tender notice normalization.
- `tests/`: isolated unit tests.

## Current integration status
These are reusable components and adapters. They are not yet a replacement for the existing Corporate Intelligence routes. Integration must be done incrementally, with tests and no duplicate database. Existing source endpoints remain active until an adapter is explicitly wired into the research runner.

## External projects and licensing
This package contains original adapter code, not copied vendor repositories. Reference projects:
- FollowTheMoney: https://github.com/opensanctions/followthemoney
- OpenAleph: https://github.com/openaleph/openaleph
- OpenSanctions: https://github.com/opensanctions
- Recon-ng: https://github.com/lanmaster53/recon-ng
- Trafilatura: https://github.com/adbar/trafilatura
- TED Open Data: https://github.com/OP-TED/ted-open-data

Before vendoring any upstream source code or dataset, record its exact version, license, attribution and modifications in `THIRD_PARTY_NOTICES.md`. Dataset licenses and API terms must be reviewed separately from software licenses.
