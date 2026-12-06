# Photon source and integration notice

This directory contains the Photon source code from the upstream project:

- Upstream: https://github.com/s0md3v/Photon
- Imported revision: c8d2566841d69a268b244609921143d84b72b0c6
- Upstream license: GNU General Public License v3.0
- Full license text: LICENSE.md
- Upstream copyright and license notices are retained in the source files.

The upstream source has been locally modified for OSINT Panel integration. Local changes are marked in the modified files and include:
- exact-host crawling and redirect restrictions;
- verified TLS and request timeouts;
- a bounded page/depth/concurrency budget;
- robots.txt disallow enforcement;
- HTTPS and timeout handling for Wayback requests.

The panel adapter intentionally does not expose proxy rotation, cookies, custom headers, website cloning, the upstream self-updater, DNSDumpster scraping, or high-entropy secret-key extraction. Existing Subfinder and dnsx remain the panel's dedicated subdomain and DNS tools. SpiderFoot is not part of this integration.

The panel adapter is located at `tools/photon-crawler/backend/tool.py`.