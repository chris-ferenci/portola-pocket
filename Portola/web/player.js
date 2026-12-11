"use strict";

const frame = document.getElementById("game");
const launch = document.getElementById("launch");
const play = document.getElementById("play");
const fullscreen = document.getElementById("fullscreen");
const main = document.querySelector("main");

play.addEventListener("click", () => {
  play.disabled = true;
  play.textContent = "Loading…";
  frame.addEventListener("load", () => {
    launch.hidden = true;
    frame.hidden = false;
    frame.focus();
    fullscreen.hidden = false;
  }, { once: true });
  frame.src = frame.dataset.src;
});

fullscreen.addEventListener("click", async () => {
  try {
    if (main.classList.contains('expanded')) {
      main.classList.remove('expanded');
      fullscreen.textContent = 'Expand game ↗';
    } else if (document.fullscreenElement) {
      await document.exitFullscreen();
    } else {
      await main.requestFullscreen();
    }
    frame.focus();
  } catch {
    // Embedded browsers may decline native fullscreen. Keep expansion usable.
    main.classList.add('expanded');
    fullscreen.textContent = 'Exit expanded view ↙';
    frame.focus();
  }
});

document.addEventListener('fullscreenchange', () => {
  fullscreen.textContent = document.fullscreenElement ? 'Exit fullscreen ↙' : 'Expand game ↗';
});
