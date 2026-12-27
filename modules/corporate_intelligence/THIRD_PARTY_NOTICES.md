# Third-party notices and license audit

License files checked against the upstream repositories on 2026-12-27. This is a preliminary repository-level check, not a complete audit of transitive dependencies, bundled assets, datasets, or every individual file.

| Project | Upstream | Observed repository license | Handling decision |
|---|---|---|---|
| FollowTheMoney | https://github.com/opensanctions/followthemoney | MIT | Eligible for vendoring with copyright and license notice preserved. |
| OpenSanctions | https://github.com/opensanctions/opensanctions | MIT | Software may be vendored with notices preserved; datasets and data sources require separate terms review. |
| Trafilatura | https://github.com/adbar/trafilatura | Apache-2.0 | Eligible for vendoring with LICENSE/NOTICE and applicable attribution/patent terms preserved. |
| TED Open Data | https://github.com/OP-TED/ted-open-data | EUPL-1.2 | Do not merge blindly into proprietary/other-licensed code. Keep isolated and comply with EUPL obligations when distributing covered/derivative work. |
| Recon-ng | https://github.com/lanmaster53/recon-ng | GPL-3.0 | Keep as a separately distributed/isolated program unless the project is prepared to satisfy GPL obligations for a combined/derivative distribution. |
| OpenAleph | https://github.com/openaleph/openaleph | Not verified (repository URL returned 404 during this check) | No source copying until the canonical repository and applicable license are verified. |

## Important conditions

- "Open source" is not synonymous with MIT or public domain.
- A repository's root LICENSE does not automatically license every dataset, model, logo, sample, third-party asset, or dependency included in it.
- Before importing a full upstream tree, inspect its pinned release/commit, per-directory license notices, dependency manifests, submodules, generated assets, and data terms.
- Preserve upstream copyright notices and license texts. For Apache-2.0, preserve applicable NOTICE files and include required change notices when modifying files. For EUPL/GPL projects, assess source-disclosure and compatibility obligations before distribution.
- Keep upstream code in its own folder, record upstream URL, commit/tag, local modifications, and update procedure. Do not silently blend copied files into our original implementation.
- This audit is informational, not legal advice.

## Provenance

No upstream repository source code has been copied into this package by the initial scaffold commit. The adapters currently in this package are original implementations.
