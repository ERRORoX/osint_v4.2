import { initPanel } from "/js/tools/tool-anonsms.js?v=20261206-anonsms-history-result-3";
const root = document.getElementById("panel-anonsms");
if (root && typeof initPanel === "function") initPanel(root);
