"""Static integration tests for migrated workspace frontends."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ModuleFrontendTests(unittest.TestCase):
    def _manifest(self, module_id):
        path = ROOT / "tools" / module_id / "manifest.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_workspace_entrypoints_exist(self):
        module_ids = ("domain-workspace", "photo-workspace", "username-workspace", "ip-rdap", "phone-lookup", "google-osint", "ai-agent", "history", "intelligence-center")
        for module_id in module_ids:
            with self.subTest(module=module_id):
                manifest = self._manifest(module_id)
                frontend = ROOT / manifest["entrypoints"]["frontend"]
                self.assertTrue(frontend.is_file(), str(frontend))
                readme = manifest.get("entrypoints", {}).get("manifest_readme") or f"tools/{module_id}/README.md"
                self.assertTrue((ROOT / readme).is_file(), readme)

    def test_workspace_routes_are_registered(self):
        app_source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        for module_id in ("domain-workspace", "photo-workspace", "username-workspace", "ip-rdap", "google-osint", "ai-agent", "history", "intelligence-center"):
            with self.subTest(module=module_id):
                self.assertIn(f'@app.route("/modules/{module_id}/"', app_source)

    def test_legacy_page_urls_redirect_to_canonical_modules(self):
        app_source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        expected = {
            "domain-workspace": 'redirect("/modules/domain-workspace/"',
            "photo-workspace": 'redirect("/modules/photo-workspace/"',
            "username-workspace": 'redirect("/modules/username-workspace/"',
        }
        for module_id, snippet in expected.items():
            with self.subTest(module=module_id):
                self.assertIn(snippet, app_source)

        legacy_pages = {
            "ip-rdap": "static/p/ip-rdap/index.html",
            "google-osint": "static/p/google-osint/index.html",
            "ai-agent": "static/p/ai-agent/index.html",
            "history": "static/p/history/index.html",
        }
        for module_id, relative_path in legacy_pages.items():
            with self.subTest(module=module_id):
                legacy = (ROOT / relative_path).read_text(encoding="utf-8")
                self.assertIn(f"/modules/{module_id}/", legacy)


    def test_home_navigation_is_manifest_driven(self):
        app_source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        hub_source = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        self.assertIn('@app.route("/api/navigation", methods=["GET"])', app_source)
        self.assertIn("get_navigation_modules(_PROJECT_ROOT)", app_source)
        self.assertIn('registered_routes = {rule.rule for rule in app.url_map.iter_rules()}', app_source)
        self.assertIn('if module["href"] in registered_routes', app_source)
        self.assertIn('fetch(API+"/navigation"', hub_source)
        self.assertIn("applyNavigationModules(loadedNavigation)", hub_source)
        self.assertIn('pageById.get("domain-workspace")', hub_source)

    def test_free_geonames_and_local_email_permutator_integrations(self):
        geohunter_page = (ROOT / "static" / "photo" / "index.html").read_text(encoding="utf-8")
        geohunter_routes = (ROOT / "backend" / "geohunter" / "routes.py").read_text(encoding="utf-8")
        self.assertIn('id="geonames-form"', geohunter_page)
        self.assertIn("geonames-search", self._manifest("photo-workspace")["capabilities"])
        self.assertIn('/api/geohunter/geonames/search', geohunter_page)
        self.assertIn('@app.route("/api/geonames/search", methods=["POST"])', geohunter_routes)
        self.assertIn('https://api.geonames.org/searchJSON', geohunter_routes)
        self.assertIn('timeout=12', geohunter_routes)

        email_page = (ROOT / "tools" / "google-osint" / "frontend" / "index.html").read_text(encoding="utf-8")
        email_script = (ROOT / "static" / "js" / "tools" / "tool-google-osint.js").read_text(encoding="utf-8")
        email_manifest = self._manifest("google-osint")
        self.assertIn('id="go-permutator-form"', email_script)
        self.assertIn('id="go-permutator-copy"', email_script)
        self.assertIn('id="go-permutator-export"', email_script)
        self.assertIn('Существование адресов не проверяется', email_script)
        self.assertIn('normalize("NFKD")', email_script)
        self.assertIn("local-email-pattern-generation", email_manifest["capabilities"])
        self.assertIn("panel-google-osint", email_page)

    def test_phone_lookup_is_a_registered_privacy_preserving_module(self):
        manifest = self._manifest("phone-lookup")
        self.assertEqual(manifest["entrypoints"]["page_url"], "/modules/phone-lookup/")
        self.assertIn("phonenumbers", manifest["dependencies"]["python"])
        tool = (ROOT / "tools" / "phone-lookup" / "backend" / "tool.py").read_text(encoding="utf-8")
        self.assertIn("is_valid_number", tool)
        self.assertNotIn("geolocation", tool.lower())
        self.assertNotIn("owner_lookup", tool.lower())
        page = (ROOT / "tools" / "phone-lookup" / "frontend" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="phone-form"', page)
        phone_script = (ROOT / "tools" / "phone-lookup" / "frontend" / "page.js").read_text(encoding="utf-8")
        self.assertIn("Сформировать выбранные проверки", phone_script)
        self.assertIn("manual-public-source-selection", manifest["capabilities"])
        for capability in ("caller-reputation-directory-search", "business-directory-search", "public-reverse-directory-search", "telecom-numbering-reference-search"):
            self.assertIn(capability, manifest["capabilities"])
        for source in ("Tellows", "WhoCallsMe", "800notes", "Truecaller", "Sync.me", "Brave Search"):
            self.assertIn(source, phone_script)
        app_source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        self.assertIn('@app.route("/modules/phone-lookup/"', app_source)

    def test_module_manager_explains_read_only_manifest_controls(self):
        page = (ROOT / "static" / "p" / "modules" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Поле enabled в manifest управляет загрузкой", page)
        self.assertIn("через веб-интерфейс пока не поддерживается", page)

    def test_module_manager_uses_registry_api(self):
        page = (ROOT / "static" / "p" / "modules" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "p" / "modules" / "page.js").read_text(encoding="utf-8")
        self.assertIn('href="/p/modules/page.css"', page)
        self.assertIn('src="/p/modules/page.js"', page)
        self.assertIn('fetch("/api/modules"', script)
        self.assertIn("runtime_errors", script)

    def test_username_search_saves_findings_to_active_relationship_graph(self):
        script = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "username.js").read_text(encoding="utf-8")
        page = (ROOT / "tools" / "username-workspace" / "frontend" / "index.html").read_text(encoding="utf-8")
        styles = (ROOT / "tools" / "username-workspace" / "frontend" / "css" / "username.css").read_text(encoding="utf-8")
        self.assertIn("function buildUsernameGraphPayload(username, rows)", script)
        self.assertIn("async function persistUsernameGraph(username, rows)", script)
        self.assertIn('fetch("/api/graph/merge"', script)
        self.assertIn('id="usernameGraphStatus"', page)
        self.assertIn("searchInProgress", script)
        self.assertIn('.username-graph-status[data-state="success"]', styles)
        self.assertIn('username.js?v=4.2.19-graph-counts', page)

    def test_maigret_uses_managed_install_instead_of_broken_local_checkout(self):
        source = (ROOT / "tools" / "maigret" / "backend" / "tool.py").read_text(encoding="utf-8")
        self.assertIn("def _ensure_maigret", source)
        self.assertIn('"pip", "install"', source)
        self.assertIn('cwd=_ROOT', source)
        self.assertNotIn('cwd=run_cwd', source)
        defaults = ROOT / "tools" / "maigret" / "maigret" / "resources" / "settings.json"
        self.assertTrue(defaults.is_file(), "Maigret must ship a usable default settings.json")
        config = json.loads(defaults.read_text(encoding="utf-8"))
        self.assertEqual(config["sites_db_path"], "resources/data.json")
        self.assertIn("retries_count", config)
        self.assertIn("max_connections", config)

    def test_blackbird_installs_requirements_before_launch(self):
        source = (ROOT / "tools" / "blackbird" / "backend" / "tool.py").read_text(encoding="utf-8")
        self.assertIn("def _ensure_blackbird_dependencies", source)
        self.assertIn('"requirements.txt"', source)
        self.assertIn("ready, install_error = _ensure_blackbird_dependencies()", source)

    def test_username_page_has_compact_search_pipeline(self):
        page = (ROOT / "tools" / "username-workspace" / "frontend" / "index.html").read_text(encoding="utf-8")
        styles = (ROOT / "tools" / "username-workspace" / "frontend" / "css" / "username.css").read_text(encoding="utf-8")
        self.assertIn('class="username-overview"', page)
        self.assertIn(".username-overview__steps", styles)
        self.assertIn("username.js?v=4.2.19-graph-counts", page)

    def test_username_failed_tools_are_not_shown_as_100_percent_success(self):
        progress = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "progress.js").read_text(encoding="utf-8")
        page = (ROOT / "tools" / "username-workspace" / "frontend" / "index.html").read_text(encoding="utf-8")
        self.assertIn('pctEl.textContent = "ОШИБКА"', progress)
        self.assertIn("username.js?v=4.2.19-graph-counts", page)

    def test_username_frontend_uses_only_canonical_asset_paths(self):
        js = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "username.js").read_text(encoding="utf-8")
        self.assertNotIn("/username/js/", js)
        self.assertIn('import("./username-output.js")', js)
        self.assertIn("await rendererReady", js)


    def test_homepage_uses_full_width_layout_without_sidebar(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "hub-only.css").read_text(encoding="utf-8")
        self.assertNotIn('<aside class="sidebar">', page)
        self.assertNotIn('id="sidebar-toggle"', page)
        self.assertNotIn('function wireSidebar()', script)
        self.assertIn('id="btn-check-updates"', page)
        self.assertIn('id="update-status"', page)
        self.assertIn('.dashboard-shell{display:block!important', styles)
        self.assertIn('@media(max-width:680px)', styles)

    def test_homepage_stylesheet_references_exist(self):
        import re

        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        stylesheets = re.findall(r'<link[^>]+rel=["\\']stylesheet["\\'][^>]+href=["\\']([^"\\']+)', page)
        for href in stylesheets:
            with self.subTest(stylesheet=href):
                asset_path = href.split("?", 1)[0].lstrip("/")
                self.assertTrue((ROOT / "static" / asset_path).is_file(), href)

    def test_graph_snapshot_replay_blocks_all_graph_mutations(self):
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        self.assertIn("let graphReplayReadOnly=false", script)
        self.assertIn("graphReplayReadOnly=Boolean(active)", script)
        self.assertIn('if(graphReplayReadOnly&&normalizedMethod!=="GET"&&isInvestigationWrite)', script)
        self.assertIn('document.addEventListener("click",event=>{', script)
        self.assertIn('[data-graph-chain],[data-transform],[data-action]', script)
        self.assertIn('svg.addEventListener("pointerdown",event=>{', script)
        self.assertIn("graphReplayWriteBlocked()", script)

    def test_graph_advanced_provenance_filters_and_group_layouts(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "hub-only.css").read_text(encoding="utf-8")
        for control in (
            "graph-filter-source", "graph-filter-tool", "graph-filter-confidence",
            "graph-filter-from", "graph-filter-to", "graph-filter-reset",
        ):
            with self.subTest(control=control):
                self.assertIn('id="' + control + '"', page)
        self.assertIn("function graphMatchesAdvancedFilters(item)", script)
        self.assertIn("graphVisibleEdges(){return graphData.edges.filter(graphMatchesAdvancedFilters);}", script)
        for mode in ("group-type", "group-tool", "group-source", "group-component"):
            with self.subTest(mode=mode):
                self.assertIn('value="' + mode + '"', page)
                self.assertIn('mode.startsWith("group-")', script)
        self.assertIn(".graph-advanced-filters", styles)
        self.assertIn("graphLayoutClusters", script)
        self.assertIn("graph-cluster-label-bg", script)
        self.assertIn(".graph-cluster-label", styles)
        self.assertIn("cluster.ids.reduce", script)

    def test_cross_investigation_comparison_controls_and_api(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "hub-only.css").read_text(encoding="utf-8")
        backend = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        store = (ROOT / "backend" / "db" / "graph_store.py").read_text(encoding="utf-8")
        self.assertIn('id="graph-cross-investigation-toggle"', page)
        self.assertIn('id="graph-cross-investigation-panel"', page)
        self.assertIn('id="graph-cross-investigation-refresh"', page)
        self.assertIn('/graph/cross-investigation?limit=1000', script)
        self.assertIn('graph-cross-investigation-open', script)
        self.assertIn('/api/graph/cross-investigation', backend)
        self.assertIn('get_cross_investigation_entities', store)
        self.assertIn('.graph-cross-investigation-panel', styles)

    def test_homepage_uses_professional_dashboard_layer(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        dashboard_css = ROOT / "static" / "css" / "hub-only.css"
        hub_script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        self.assertTrue(dashboard_css.is_file())
        self.assertIn("/css/hub-only.css", page)
        self.assertIn('class="investigation-hero"', page)
        self.assertIn('class="relationship-graph interactive-relationship-graph"', page)
        self.assertIn('id="investigation-graph"', page)
        self.assertNotIn('class="metric-row investigation-metrics"', page)
        self.assertIn('id="system-health-refresh"', page)
        self.assertIn('id="system-health-details"', page)
        self.assertIn('fetch(API+"/system/health"', hub_script)
        self.assertIn('window.setInterval(loadSystemHealth,60000)', hub_script)
        self.assertIn('document.getElementById("backend-state")', hub_script)
        self.assertIn('Promise.allSettled', hub_script)
        backend = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        self.assertIn('@app.route("/api/system/health", methods=["GET"])', backend)
        self.assertIn('get_runtime_module_issues()', backend)
        self.assertIn('shutil.disk_usage(_PROJECT_ROOT)', backend)



    def test_relationship_graph_supports_manual_relationship_creation(self):
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        self.assertIn("Создать связь между выбранными", script)
        self.assertIn('fetch(API+"/graph/merge"', script)
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-graph-filter="phone"', page)

    def test_saved_material_archive_controls(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "hub-only.css").read_text(encoding="utf-8")
        self.assertIn('id="saved-materials-export"', page)
        self.assertIn('link.download="osint-panel-materials-', script)
        self.assertIn('data-saved-index', script)
        self.assertIn('saved-material-source-link', styles)

    def test_home_saved_material_search(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "hub-only.css").read_text(encoding="utf-8")
        self.assertIn('id="saved-materials-search"', page)
        self.assertIn('addEventListener("input",renderSavedMaterials)', script)
        self.assertIn('function renderSavedMaterials()', script)
        self.assertIn('data-saved-index', script)
        self.assertIn('.saved-materials-search input:focus', styles)

    def test_local_investigation_case_workspace(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "hub-only.css").read_text(encoding="utf-8")
        self.assertIn('id="case-project-form"', page)
        self.assertIn('id="case-project-list"', page)
        self.assertIn('const CASE_PROJECTS_KEY="osint-panel-cases-v1"', script)
        self.assertIn("function wireCaseProjects()", script)
        self.assertIn("project.materialIds.push(selected)", script)
        self.assertIn("projects:readCaseProjects()", script)
        self.assertIn(".case-project-card", styles)


    def test_domain_analysis_persists_real_results_to_graph(self):
        domain_script = (ROOT / "tools" / "domain-workspace" / "frontend" / "js" / "domain.js").read_text(encoding="utf-8")
        self.assertIn("function buildDomainGraphPayload(rep)", domain_script)
        self.assertIn('fetch(API + "/graph/merge"', domain_script)
        self.assertIn("await persistReportToGraph(lastReport)", domain_script)
        self.assertIn("Карта связей обновлена", domain_script)
        self.assertIn("if (!successfulTools.length) return { nodes, edges };", domain_script)

    def test_graph_merge_deduplicates_entities_and_edges_across_scans(self):
        store = (ROOT / "backend" / "db" / "graph_store.py").read_text(encoding="utf-8")
        self.assertIn("def _node_identity(node)", store)
        self.assertIn("identity_to_id.get(identity)", store)
        self.assertIn("id_map[node[\"id\"]] = canonical_id", store)
        self.assertIn("_merge_node_details(canonical.get(\"details\"), node.get(\"details\"))", store)
        self.assertIn("key = (source, target, label.casefold())", store)
        self.assertIn("if source == target:", store)
        self.assertIn("www.", store)

    def test_relationship_graph_uses_server_sqlite_api(self):
        app_source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        store_source = (ROOT / "backend" / "db" / "graph_store.py").read_text(encoding="utf-8")
        hub_source = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        self.assertIn('@app.route("/api/graph", methods=["GET", "PUT", "DELETE"])', app_source)
        self.assertIn('@app.route("/api/graph/merge", methods=["POST"], strict_slashes=False)', app_source)
        self.assertIn("CREATE TABLE IF NOT EXISTS relationship_graph", store_source)
        self.assertIn('fetch(API+path', hub_source)
        self.assertIn('requestGraph("PUT",graphData)', hub_source)
        self.assertIn('requestGraph("POST",{name},"/investigations")', hub_source)
        self.assertIn('requestGraph("DELETE")', hub_source)

    def test_homepage_interactive_relationship_graph(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "hub-only.css").read_text(encoding="utf-8")
        self.assertIn('id="investigation-graph"', page)
        self.assertIn('id="graph-investigation-select"', page)
        self.assertIn('id="graph-save-investigation"', page)
        self.assertIn('id="graph-investigation-new"', page)
        self.assertNotIn('id="graph-import-button"', page)
        self.assertNotIn('class="graph-import"', page)
        self.assertIn('function graphValidate(value)', script)
        self.assertIn('function graphWire()', script)
        self.assertIn('GRAPH_STORAGE_KEY="osint-panel-graph-data-v1"', script)
        self.assertNotIn('ДЕМО-ДАННЫЕ', page)
        self.assertNotIn('GRAPH_DEMO', script)
        self.assertIn('investigationDelete?.addEventListener', script)
        self.assertIn('.graph-node.is-selected', styles)
        self.assertIn('touch-action:none', styles)
        self.assertIn('id="graph-context-menu"', page)
        self.assertIn('id="graph-layout-mode"', page)
        self.assertIn('group.addEventListener("contextmenu"', script)
        self.assertIn('action==="neighbors"', script)
        self.assertIn('const GRAPH_TRANSFORMS=', script)
        self.assertIn('async function graphRunTransform(node,toolId)', script)
        self.assertIn('function graphExtractEntities(output,seed)', script)
        self.assertIn('"/tools/"+encodeURIComponent(toolId)+"/run"', script)
        self.assertIn('"/graph/merge"', script)
        self.assertIn('button.dataset.transform=item.id', script)
        self.assertIn('graph-context-section', styles)
        self.assertIn('function graphFocusNode(id)', script)
        self.assertIn('mode==="organic"', script)
        self.assertIn('mode==="circular"', script)
        self.assertIn('mode==="grid"', script)
        self.assertIn('"/modules/domain-search/"', script)
        self.assertIn('"/modules/ip-rdap/"', script)
        self.assertIn(".graph-context-menu", styles)
        self.assertIn(".graph-neighbor-list", styles)


    def test_domain_workspace_stylesheets_and_assets_are_well_formed(self):
        page = (ROOT / "tools" / "domain-workspace" / "frontend" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<link rel="stylesheet" href="/css/unified-workstation.css?v=4.5.0">', page)
        self.assertIn('<link rel="stylesheet" href="/css/panel-42-dashboard.css?v=4.2.1">', page)
        self.assertNotIn('unified-workstation.css?v=4.5.0\\n', page)
        self.assertIn('href="./css/domain.css?v=4.2.22"', page)
        self.assertIn('src="./js/domain.js?v=4.2.22"', page)

    def test_domain_workspace_uses_dashboard_header_without_duplicate_tabs(self):
        page = (ROOT / "tools" / "domain-workspace" / "frontend" / "index.html").read_text(encoding="utf-8")
        workspace = (ROOT / "static" / "js" / "workspace.js").read_text(encoding="utf-8")
        header = (ROOT / "static" / "js" / "header-ui.js").read_text(encoding="utf-8")
        styles = (ROOT / "tools" / "domain-workspace" / "frontend" / "css" / "domain.css").read_text(encoding="utf-8")
        self.assertIn('class="topbar domain-topbar"', page)
        self.assertIn('id="btn-user-menu"', page)
        self.assertIn('id="user-menu"', page)
        self.assertNotIn('class="osint-tabs"', page)
        self.assertIn('classList.contains("domain-standalone")', workspace)
        self.assertIn('event.key === "Escape"', header)
        self.assertIn('.domain-standalone .app-body.osint-body{', styles)
        self.assertIn('display:block!important', styles)

    def test_domain_workspace_limits_large_output_rendering(self):
        script = (ROOT / "tools" / "domain-workspace" / "frontend" / "js" / "domain.js").read_text(encoding="utf-8")
        self.assertIn("const maxOutputChars = 120000;", script)
        self.assertIn('.slice(0, 1200)', script)
        self.assertIn('Полный вывод сохранён для экспорта отчёта', script)

    def test_domain_workspace_validates_and_normalizes_domain_input(self):
        script = (ROOT / "tools" / "domain-workspace" / "frontend" / "js" / "domain.js").read_text(encoding="utf-8")
        backend = (ROOT / "tools" / "domain-search" / "backend" / "domain_search.py").read_text(encoding="utf-8")
        self.assertIn("function isValidDomain(value)", script)
        self.assertIn('parsed.hostname.toLowerCase()', script)
        self.assertIn('setCustomValidity("Введите корректный домен', script)
        self.assertIn("def _validate_domain(domain: str)", backend)
        self.assertIn("ipaddress.ip_address(normalized)", backend)

    def test_domain_workspace_ignores_stale_requests_after_reset(self):
        script = (ROOT / "tools" / "domain-workspace" / "frontend" / "js" / "domain.js").read_text(encoding="utf-8")
        self.assertIn("let runSession = 0;", script)
        self.assertIn("if (session !== runSession) return;", script)
        self.assertIn("runSession += 1;", script)
        self.assertIn("const totalSelected = Math.max(1, selectedTools.size);", script)
        self.assertIn('doneSet.size + "/" + totalSelected + " завершено"', script)
        self.assertIn('(progress / totalSelected) * 100', script)
        self.assertIn('Math.round((progress / totalSelected) * 100)', script)


    def test_ip_registry_saves_successful_lookups_to_persistent_graph(self):
        page = (ROOT / "tools" / "ip-rdap" / "frontend" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "tools" / "ip-rdap" / "frontend" / "page.js").read_text(encoding="utf-8")
        self.assertIn('id="ip-graph-status"', page)
        self.assertIn('page.js?v=4.2.3', page)
        self.assertIn('fetch("/api/graph/merge"', script)
        self.assertIn('type: "ip"', script)
        self.assertIn('type: "organization"', script)
        self.assertIn('await saveToGraph(ip, lastOutput)', script)
        self.assertIn('currentRequest !== requestId', script)

    def test_ip_registry_page_has_accessible_loading_result_and_copy_controls(self):
        page = (ROOT / "tools" / "ip-rdap" / "frontend" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "tools" / "ip-rdap" / "frontend" / "page.js").read_text(encoding="utf-8")
        self.assertIn('aria-live="polite"', page)
        self.assertIn('id="ip-copy"', page)
        self.assertIn('button.disabled = true', script)
        self.assertIn('navigator.clipboard.writeText(lastOutput)', script)


    def test_settings_page_preserves_saved_api_keys_and_has_dependency_controls(self):
        script = (ROOT / "static" / "js" / "settings.js").read_text(encoding="utf-8")
        page = (ROOT / "static" / "p" / "settings" / "index.html").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "tools" / "packs" / "settings" / "panel.css").read_text(encoding="utf-8")
        self.assertIn("if (v) payload[input.name] = v", script)
        self.assertIn("Пустое поле не должно стирать ранее сохранённый ключ", script)
        self.assertIn('id="btn-check-tools"', script)
        self.assertIn('id="btn-install-update"', script)
        self.assertIn('src="/p/settings/page.js"', page)
        self.assertIn(".settings-key-state.is-set", styles)

    def test_workspace_does_not_inject_sidebar_into_settings_or_module_pages(self):
        script = (ROOT / "static" / "js" / "workspace.js").read_text(encoding="utf-8")
        self.assertIn("Keep the compact top navigation. Do not create a sidebar", script)
        mount = script.split("function mount()", 1)[1]
        self.assertNotIn("ensureSidebarLayout();", mount)



    def test_username_layout_and_graphical_dependency_authorization(self):
        page = (ROOT / "tools" / "username-workspace" / "frontend" / "index.html").read_text(encoding="utf-8")
        styles = (ROOT / "tools" / "username-workspace" / "frontend" / "css" / "username.css").read_text(encoding="utf-8")
        manager = (ROOT / "backend" / "tool_manager.py").read_text(encoding="utf-8")
        settings = (ROOT / "static" / "js" / "settings.js").read_text(encoding="utf-8")
        self.assertIn("username.css?v=4.2.11", page)
        self.assertIn("#nav-tools.tab-nav", styles)
        self.assertIn("width: 100% !important", styles)
        self.assertIn('attempts.append(("pkexec", [pkexec, *command]))', manager)
        self.assertIn("системное окно подтверждения (Polkit)", settings)

    def test_username_result_review_filters_and_exports(self):
        page = (ROOT / "tools" / "username-workspace" / "frontend" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "username.js").read_text(encoding="utf-8")
        styles = (ROOT / "tools" / "username-workspace" / "frontend" / "css" / "username.css").read_text(encoding="utf-8")
        self.assertIn('id="usernameResultSearch"', page)
        self.assertIn('id="usernameResultCategory"', page)
        self.assertIn('id="usernameResultSort"', page)
        self.assertIn('id="usernameExportJson"', page)
        self.assertIn('id="usernameExportCsv"', page)
        self.assertIn("function refreshUsernameResultControls()", script)
        self.assertIn("function downloadUsernameExport(format)", script)
        self.assertIn("function openUsernameProfileDetails(card)", script)
        self.assertIn("username-profile-dialog__panel", styles)
        self.assertIn("Не проверено", script)
        self.assertIn("Совпадения по username", script)
        self.assertIn(".username-results-tools__controls", styles)
        output = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "username-output.js").read_text(encoding="utf-8")
        verify = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "verify.js").read_text(encoding="utf-8")
        app = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        self.assertIn("function isRootDomainUrl(url)", output)
        self.assertIn("data-verify-url=", output)
        self.assertIn("HTTP 200 only proves that a page responded", app)
        self.assertIn("soft_404_markers", app)
        self.assertIn("reachable_unconfirmed", app)
        self.assertIn("профиль не подтверждён", verify)
        self.assertIn("Не найден", verify)


    def test_username_search_verification_and_export_regressions(self):
        script = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "username.js").read_text(encoding="utf-8")
        verify = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "verify.js").read_text(encoding="utf-8")
        backend = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        blackbird = (ROOT / "tools" / "blackbird" / "backend" / "tool.py").read_text(encoding="utf-8")
        self.assertIn("badge?.textContent?.trim()", script)
        self.assertIn("!card.querySelector('a.result-url[href]')", script)
        self.assertIn("const batchSize = 150", verify)
        self.assertIn("!res.ok || data.success === false", verify)
        self.assertIn("allow_redirects=False", backend)
        self.assertIn('"blocked_redirect"', backend)
        self.assertIn("urljoin", backend)
        self.assertNotIn('"pip", "check"', blackbird)
        maigret = (ROOT / "tools" / "maigret" / "backend" / "tool.py").read_text(encoding="utf-8")
        social = (ROOT / "tools" / "social-analyzer" / "backend" / "tool.py").read_text(encoding="utf-8")
        username_page = (ROOT / "tools" / "username-workspace" / "frontend" / "js" / "username.js").read_text(encoding="utf-8")
        self.assertIn('"--no-autoupdate", "--timeout", "15"', maigret)
        self.assertIn('"--no-update", "--timeout", "15"', blackbird)
        self.assertIn("importlib.metadata.version(package)", blackbird)
        self.assertIn('"--method", "find"', social)
        self.assertIn('"ошибка: " + detail', username_page)

    def test_phone_intelligence_has_structured_metadata_and_report_controls(self):
        page = (ROOT / "tools" / "phone-lookup" / "frontend" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "tools" / "phone-lookup" / "frontend" / "page.js").read_text(encoding="utf-8")
        backend = (ROOT / "tools" / "phone-lookup" / "backend" / "tool.py").read_text(encoding="utf-8")
        manifest = self._manifest("phone-lookup")
        self.assertIn('id="phone-export"', page)
        self.assertIn('id="phone-history"', page)
        self.assertIn('Возможные часовые пояса', page)
        self.assertIn("URL.createObjectURL", script)
        self.assertIn("sessionHistory", script)
        self.assertIn('fetch("/api/graph/merge"', script)
        self.assertIn("peopleLookup?.matches||[]", script)
        self.assertIn('type:"person"', script)
        self.assertIn('label:"номер сохранён в профиле"', script)
        self.assertIn("Точное совпадение нормализованного номера", script)
        self.assertIn("country_name_for_number", backend)
        self.assertIn("time_zones_for_number", backend)
        self.assertIn("is_possible_number_with_reason", backend)
        self.assertIn("national_significant_number", backend)
        self.assertIn("country_code_source", backend)
        self.assertIn("keep_raw_input=True", backend)
        self.assertNotIn("PhoneNumber.CountryCodeSource", backend)
        self.assertIn("public-spam-reputation-search-links", manifest["capabilities"])
        self.assertIn('id="ph-public-links"', page)
        self.assertIn("renderPublicChecks", script)
        self.assertIn("duckduckgo.com/?q=", script)
        self.assertIn("site:instagram.com", script)
        self.assertIn("site:vk.com", script)
        self.assertIn("site:t.me", script)
        self.assertIn("public-social-media-mentions-search", manifest["capabilities"])
        self.assertIn('id="ph-auto-search-result"', page)
        self.assertIn("search_public:true", script)
        self.assertIn("renderAutoSearch", script)
        self.assertIn("phone-lookup-selected-sources-v1", script)
        self.assertIn("https://wa.me/", script)
        self.assertIn("tg://resolve?phone=", script)
        self.assertIn("imo — поиск публичных упоминаний", script)
        self.assertIn("renderSelected();", script)
        self.assertIn("ph-direct-messengers", script)
        self.assertIn("BRAVE_SEARCH_API_KEY", backend)
        self.assertIn("brave-search-api-provider", manifest["capabilities"])
        self.assertIn("GOOGLE_CSE_API_KEY", backend)
        self.assertIn("GOOGLE_CSE_CX", backend)
        self.assertIn("site:wa.me", backend)
        self.assertIn("site:imo.im", backend)
        self.assertIn("automatic-public-web-search", manifest["capabilities"])
        self.assertIn("page.js?v=2.7.0", page)
        self.assertIn("json-report-export", manifest["capabilities"])
        self.assertIn("Не устанавливает личность владельца", (ROOT / "tools" / "phone-lookup" / "README.md").read_text(encoding="utf-8"))


    def test_intelligence_center_and_module_findings_collection(self):
        page = (ROOT / "tools" / "intelligence-center" / "frontend" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "tools" / "intelligence-center" / "frontend" / "page.js").read_text(encoding="utf-8")
        app = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        phone_script = (ROOT / "tools" / "phone-lookup" / "frontend" / "page.js").read_text(encoding="utf-8")
        person_page = (ROOT / "tools" / "person-intelligence" / "frontend" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="ic-list"', page)
        self.assertIn('/api/intelligence/findings?limit=500', script)
        self.assertIn('id="ic-export"', page)
        self.assertIn('@app.route("/modules/intelligence-center/"', app)
        self.assertIn('def _save_module_findings(', app)
        self.assertIn('def _findings_from_phone_report(', app)
        self.assertIn('def _findings_from_email_report(', app)
        self.assertIn('saved_to_intelligence', app)
        self.assertIn('merge_graph_data({', app)
        self.assertIn('saved_to_intelligence', phone_script)
        self.assertIn('сохранено в Intelligence Center', person_page)
        self.assertIn('raw breach output or account lists', app)


    def test_people_database_search_spans_all_investigations(self):
        backend = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        store = (ROOT / "backend" / "db" / "people_store.py").read_text(encoding="utf-8")
        people_page = (ROOT / "tools" / "people-database" / "frontend" / "index.html").read_text(encoding="utf-8")
        profile_page = (ROOT / "tools" / "people-database" / "frontend" / "profile.html").read_text(encoding="utf-8")
        phone_script = (ROOT / "tools" / "phone-lookup" / "frontend" / "page.js").read_text(encoding="utf-8")
        self.assertIn('request.args.get("scope", "").lower() == "all"', backend)
        self.assertIn('LEFT JOIN investigations inv ON inv.id = p.investigation_id', store)
        self.assertIn('/api/people?scope=all&q=', people_page)
        self.assertIn('data-investigation=', people_page)
        self.assertIn('/api/investigations/"+encodeURIComponent(investigationId)+"/activate', people_page)
        self.assertIn('scope=all&phone=', phone_script)
        self.assertIn('investigation_id=', phone_script)
        self.assertIn('profileParams.get("investigation_id")', profile_page)


if __name__ == "__main__":
    unittest.main()

    def test_saved_material_archive_controls(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "js" / "app-hub.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "css" / "hub-only.css").read_text(encoding="utf-8")
        self.assertIn('id="saved-materials-export"', page)
        self.assertIn('link.download="osint-panel-materials-', script)
        self.assertIn('data-saved-index', script)
        self.assertIn('saved-material-source-link', styles)
