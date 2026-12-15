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
