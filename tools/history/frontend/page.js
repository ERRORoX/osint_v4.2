import { initPanel } from "/js/tools/tool-history.js?v=4.2.39";
const root = document.getElementById("panel-history");
if (root && typeof initPanel === "function") initPanel(root);
