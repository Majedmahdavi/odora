import { model } from "../../../odora-bottles/bottle-model.js";
import { BOTTLES } from "../../../odora-bottles/catalog-data.js";
import { bottleIcon } from "./icons.js";
import { t } from "../i18n/index.js";
import { renderLabelTextures } from "../../../odora-bottles/labelTexture.js";

const stylesheet = new URL("../../../odora-bottles/bottle-model.css", import.meta.url);
const profiles = new Map(BOTTLES.map(profile => [profile.id, { profile, model, stylesheet }]));
let libraryPromise;

function loadBottleLibrary() {
  if (!libraryPromise) {
    libraryPromise = import("../../../odora-bottles/library.js").then(({ bottles }) => {
      for (const { profile, model, batch } of bottles) {
        if (profiles.has(profile.id)) continue;
        registerBottle(profile, model, new URL(`../../../odora-bottles/library-batch-${batch}/bottle-model.css`, import.meta.url));
      }
    }).catch(error => {
      libraryPromise = null;
      throw error;
    });
  }
  return libraryPromise;
}

export function registerBottle(profile, model, stylesheet) {
  profiles.set(profile.id, { profile, model, stylesheet });
}
const visibility = new IntersectionObserver(entries => {
  for (const entry of entries) {
    if (entry.isIntersecting && entry.target.isConnected && !entry.target.shadowRoot) entry.target.render();
    entry.target.toggleAttribute("visible", entry.isIntersecting);
  }
});

class PerfumeBottle extends HTMLElement {
  connectedCallback() {
    if (this.hasAttribute("interactive") && !this.shadowRoot) this.render();
    visibility.observe(this);
  }

  disconnectedCallback() {
    visibility.unobserve(this);
  }

  async render() {
    const shadow = this.attachShadow({ mode: "open" });
    const id = this.getAttribute("perfume-id");
    if (!profiles.has(id)) {
      try {
        await loadBottleLibrary();
      } catch {
        shadow.innerHTML = bottleIcon();
        return;
      }
    }
    const source = profiles.get(id);
    if (!source) {
      shadow.innerHTML = bottleIcon();
      return;
    }
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = source.stylesheet.href;
    link.addEventListener("load", () => {
      if (this.isConnected) renderLabelTextures(shadow);
    }, { once: true });
    const style = document.createElement("style");
    style.textContent = `
      :host { display:block; width:100%; --bottle-scale:.8; }
      * { box-sizing:border-box; }
      .scene { height:190px; display:flex; align-items:center; justify-content:center; perspective:850px; }
      .model { flex:none; scale:var(--bottle-scale); direction:ltr; }
      :host([visible]:not([paused])) .model { animation-play-state:running; }
      :host([interactive]) { --bottle-scale:1.1; }
      :host([interactive]) .scene { height:270px; }
      :host([size="small"]) { width:60px; --bottle-scale:.3; }
      :host([size="small"]) .scene { height:74px; }
      .controls { display:flex; flex-wrap:wrap; gap:12px; justify-content:center; align-items:center; padding:10px; }
      button { font:inherit; font-size:12px; color:var(--text); background:var(--surface); border:1px solid var(--primary); border-radius:8px; padding:7px 12px; cursor:pointer; }
      input { width:130px; accent-color:var(--primary); }
      button:focus-visible,input:focus-visible { outline:2px solid var(--primary); outline-offset:3px; }
      @media(prefers-reduced-motion:reduce) { :host(:not([interactive])) .model { animation:none; } }
    `;
    const scene = document.createElement("div");
    scene.className = "scene";
    scene.setAttribute("aria-hidden", "true");
    const bottle = source.model(source.profile);
    scene.append(bottle);
    shadow.append(link, style, scene);
    if (!this.hasAttribute("interactive")) return;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) this.setAttribute("paused", "");

    const controls = document.createElement("div");
    controls.className = "controls";
    const motion = document.createElement("button");
    motion.type = "button";
    const slider = document.createElement("input");
    slider.type = "range";
    slider.min = "0";
    slider.max = "360";
    slider.value = "0";
    slider.setAttribute("aria-label", t("bottle.angle"));
    const update = () => {
      motion.textContent = t(this.hasAttribute("paused") ? "bottle.play" : "bottle.pause");
      motion.setAttribute("aria-pressed", String(!this.hasAttribute("paused")));
    };
    motion.onclick = () => {
      this.toggleAttribute("paused");
      bottle.style.animation = "";
      bottle.style.transform = "";
      update();
    };
    slider.oninput = () => {
      this.setAttribute("paused", "");
      bottle.style.animation = "none";
      bottle.style.transform = `rotateX(-8deg) rotateY(${slider.value}deg)`;
      update();
    };
    update();
    controls.append(motion, slider);
    shadow.append(controls);
  }
}

customElements.define("odora-bottle", PerfumeBottle);

export function perfumeBottle(perfume, { interactive = false, small = false } = {}) {
  return `<odora-bottle perfume-id="${perfume.id}" ${interactive ? "interactive" : 'aria-hidden="true"'} ${small ? 'size="small"' : ""}></odora-bottle>`;
}
