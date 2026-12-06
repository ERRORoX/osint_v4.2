import { initPanel } from "/js/tools/tool-anonsms.js?v=20261206-anonsms-full-upgrade";
const root = document.getElementById("panel-anonsms");
if (root && typeof initPanel === "function") initPanel(root);
