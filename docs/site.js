"use strict";

const menuButton = document.querySelector(".menu-toggle");
const navigation = document.getElementById("navigation");
menuButton.hidden = false;
navigation.classList.add("is-collapsed");
function closeMenu() {
  menuButton.setAttribute("aria-expanded", "false");
  navigation.classList.add("is-collapsed");
  menuButton.textContent = "Menu";
}
menuButton.addEventListener("click", () => {
  const open = menuButton.getAttribute("aria-expanded") !== "true";
  menuButton.setAttribute("aria-expanded", String(open));
  navigation.classList.toggle("is-collapsed", !open);
  menuButton.textContent = open ? "Close" : "Menu";
});
navigation.addEventListener("click", event => {
  if (event.target.closest("a")) closeMenu();
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && menuButton.getAttribute("aria-expanded") === "true") {
    closeMenu();
    menuButton.focus();
  }
});

const routePlans = {
  initial: {
    title: "Initial routes", heading: "Initial stop order", image: "assets/routes-initial.svg",
    routes: ["P1 · P2 · D1 · D2", "P3 · P4 · D3 · D4", "P5 · P6 · D5 · D6"],
    alt: "Initial routes on synthetic coordinates: V1 serves requests 1 and 2, V2 serves 3 and 4, and V3 serves 5 and 6. Each route visits both pickups before the drop-offs and returns to its depot."
  },
  best: {
    title: "Best visited routes", heading: "Best visited stop order", image: "assets/routes-best.svg",
    routes: ["P4 · D4 · P3 · D3", "P5 · D5 · P6 · D6", "P2 · D2 · P1 · D1"],
    alt: "Best visited routes on synthetic coordinates: V1 serves requests 4 then 3, V2 serves 5 then 6, and V3 serves 2 then 1. Each vehicle returns to its depot."
  }
};
const routeSwitch = document.querySelector(".route-switch");
routeSwitch.hidden = false;
routeSwitch.addEventListener("click", event => {
  const button = event.target.closest("button[data-plan]");
  if (!button) return;
  const plan = routePlans[button.dataset.plan];
  document.getElementById("route-heading").textContent = plan.title;
  document.getElementById("route-list-heading").textContent = plan.heading;
  const map = document.getElementById("route-map");
  map.src = plan.image;
  map.alt = plan.alt;
  document.getElementById("map-full").href = plan.image;
  plan.routes.forEach((route, i) => { document.getElementById(`route-v${i + 1}`).textContent = route; });
  routeSwitch.querySelectorAll("button").forEach(item => {
    item.setAttribute("aria-pressed", String(item === button));
  });
});

let statusTimer;
const copyStatus = document.querySelector(".copy-status");
document.querySelectorAll("[data-copy]").forEach(button => {
  if (!navigator.clipboard?.writeText) return;
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(document.getElementById(button.dataset.copy).textContent);
      copyStatus.textContent = button.dataset.copy === "bibtex" ? "BibTeX copied." : "Example code copied.";
    } catch {
      copyStatus.textContent = "Copy unavailable. Select and copy the text below.";
    }
    clearTimeout(statusTimer);
    statusTimer = setTimeout(() => { copyStatus.textContent = ""; }, 4000);
  });
});
