# Photon vendored source

This directory contains an unmodified copy of the upstream Photon source code.

- Upstream: https://github.com/s0md3v/Photon
- Imported revision: c8d2566841d69a268b244609921143d84b72b0c6
- Upstream license: GNU General Public License v3.0
- License text: LICENSE.md
- Upstream source files are retained under their original relative paths.

The panel integration must invoke Photon through a constrained adapter. Do not expose arbitrary proxy,
cookie, custom-header, site-cloning, updater, or secret-key collection options in the panel UI.
Before enabling crawling, enforce an explicit authorized target, same-host scope, bounded depth,
bounded request concurrency, request delay, timeouts, and a hard request budget.
