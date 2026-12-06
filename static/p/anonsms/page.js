import { initPanel } from "/js/tools/tool-anonsms.js?v=20261206-anonsms-single-sms-limit";
const root = document.getElementById("panel-anonsms");
if (root && typeof initPanel === "function") initPanel(root);
