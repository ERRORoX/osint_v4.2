import { initPanel } from "/js/settings.js?v=4.2.72-tunnel-reconnect";
const root = document.getElementById("panel-settings");
if (root && typeof initPanel === "function") initPanel(root);
