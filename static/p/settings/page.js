import { initPanel } from "/js/settings.js?v=4.2.90-settings-nmap-installer";
const root = document.getElementById("panel-settings");
if (root && typeof initPanel === "function") initPanel(root);
