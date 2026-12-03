import { initPanel } from "/js/settings.js?v=4.2.71-manual-tunnel";
const root = document.getElementById("panel-settings");
if (root && typeof initPanel === "function") initPanel(root);
