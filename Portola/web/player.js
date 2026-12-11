"use strict";

const frame = document.getElementById("game");
const launch = document.getElementById("launch");
const play = document.getElementById("play");
const fullscreen = document.getElementById("fullscreen");

play.addEventListener("click", () => {
  play.disabled = true;
  play.textContent = "Loading…";
  frame.addEventListener("load", () => {
    launch.hidden = true;
    frame.hidden = false;
    frame.focus();
    fullscreen.hidden = !document.fullscreenEnabled;
  }, { once: true });
  frame.src = frame.dataset.src;
});

fullscreen.addEventListener("click", async () => {
  try {
    if (document.fullscreenElement) {
      await document.exitFullscreen();
    } else {
      await frame.requestFullscreen();
    }
    frame.focus();
  } catch {
    fullscreen.textContent = "Fullscreen unavailable";
  }
});
