# Photon integration

Photon is included as a vendored upstream project under `third_party/photon`.
The original source and GPL-3.0 license are retained there.

The panel exposes Photon as an optional engine in Domain Workspace. Its findings are separated into:
- internal and external URLs;
- image links and document/file links;
- JavaScript files and endpoints;
- public email addresses;
- discovered subdomains;
- robots.txt paths and parameterized URLs.

The adapter intentionally does not expose proxy rotation, cookies, custom headers, website cloning,
the upstream self-updater, DNSDumpster scraping, or high-entropy secret-key collection. Existing
Subfinder and dnsx remain the panel's dedicated subdomain and DNS tools. SpiderFoot is unchanged.

The crawler is restricted to public IP targets and the exact requested hostname, verifies TLS,
records but does not crawl robots.txt Disallow paths, and applies request limits.
