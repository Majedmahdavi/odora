import { t } from "../i18n/index.js";
import { toFaDigits } from "../utils/format.js";
import {
  sparkleIcon,
  fingerprintIcon,
  targetIcon,
  chatIcon,
  helixIcon,
  giftIcon,
  arrowDownIcon,
} from "../ui/icons.js";

/**
 * Landing page (redesigned).
 * A premium "AI fragrance discovery" story — hero → features → how it works
 * → Scent Signature preview → sample recommendation → gift → final CTA.
 * Pure presentation: every link points at EXISTING routes (#/gender,
 * #/gift-test); no routing / business logic is touched. All copy comes from
 * the i18n locale files (home.* keys).
 */

const FEATURE_ICONS = [fingerprintIcon, sparkleIcon, giftIcon];
const STEP_ICONS = [chatIcon, helixIcon, targetIcon];

export function renderHome(view) {
  const features = t("home.features.cards") || [];
  const steps = t("home.how.steps") || [];
  const signatureAxes = t("home.signature.axes") || [];
  const reasons = t("home.sample.reasons") || [];

  view.innerHTML = `
    <div class="landing">

      <!-- 1. HERO -->
      <section class="lx-hero">
        <div class="lx-hero-aura" aria-hidden="true">${heroScene()}</div>
        <div class="container lx-hero-inner">
          <span class="lx-badge reveal">${sparkleIcon("lx-badge-ic")} ${t("home.hero.badge")}</span>
          <h1 class="lx-hero-title reveal">${t("home.hero.title")}</h1>
          <p class="lx-hero-sub reveal">${t("home.hero.subtitle")}</p>
          <div class="lx-hero-actions reveal">
            <a class="btn btn-primary btn-lg" href="#/gender">${t("home.hero.ctaPrimary")}</a>
            <button class="btn btn-ghost btn-lg" type="button" data-scroll="lxHow">${t("home.hero.ctaSecondary")}</button>
          </div>
        </div>
      </section>

      <!-- 2. FEATURES -->
      <section class="lx-section container">
        <div class="lx-head reveal">
          <span class="lx-eyebrow">${t("home.features.eyebrow")}</span>
          <h2 class="lx-title">${t("home.features.title")}</h2>
        </div>
        <div class="lx-cards">
          ${features
            .map(
              (c, i) => `
            <article class="lx-card reveal" style="--d:${i * 90}ms">
              <span class="lx-card-ic">${(FEATURE_ICONS[i] || sparkleIcon)("")}</span>
              <h3>${c.title}</h3>
              <p>${c.text}</p>
            </article>`
            )
            .join("")}
        </div>
      </section>

      <!-- 3. HOW IT WORKS -->
      <section class="lx-section container" id="lxHow">
        <div class="lx-head reveal">
          <span class="lx-eyebrow">${t("home.how.eyebrow")}</span>
          <h2 class="lx-title">${t("home.how.title")}</h2>
        </div>
        <ol class="lx-steps">
          ${steps
            .map(
              (s, i) => `
            <li class="lx-step reveal" style="--d:${i * 90}ms">
              <span class="lx-step-ic">${(STEP_ICONS[i] || chatIcon)("")}</span>
              <span class="lx-step-n latin">${toFaDigits(i + 1)}</span>
              <h3>${s.title}</h3>
              <p>${s.text}</p>
            </li>
            ${i < steps.length - 1 ? `<li class="lx-step-arrow" aria-hidden="true">${arrowDownIcon("")}</li>` : ""}`
            )
            .join("")}
        </ol>
      </section>

      <!-- 4. SCENT SIGNATURE PREVIEW -->
      <section class="lx-section container">
        <div class="lx-head reveal">
          <span class="lx-eyebrow">${t("home.signature.eyebrow")}</span>
          <h2 class="lx-title">${t("home.signature.title")}</h2>
        </div>
        <div class="lx-dna-card reveal">
          <div class="lx-dna-bars">
            ${signatureAxes
              .map(
                (a) => `
              <div class="lx-dna-row">
                <span class="lx-dna-label">${a.label}</span>
                <span class="lx-dna-track"><span class="lx-dna-fill" data-v="${a.value}"></span></span>
                <span class="lx-dna-val latin">${toFaDigits(Math.round(a.value / 10))}<span class="lx-dna-max">/${toFaDigits(10)}</span></span>
              </div>`
              )
              .join("")}
          </div>
          <p class="lx-dna-caption">${t("home.signature.caption")}</p>
          <a class="btn btn-primary" href="#/gender">${t("home.signature.cta")}</a>
        </div>
      </section>

      <!-- 5. SAMPLE RECOMMENDATION -->
      <section class="lx-section container">
        <div class="lx-head reveal">
          <span class="lx-eyebrow">${t("home.sample.eyebrow")}</span>
          <h2 class="lx-title">${t("home.sample.title")}</h2>
        </div>
        <div class="lx-rec reveal">
          <div class="lx-rec-main">
            <span class="lx-rec-tag">${t("home.sample.pick")}</span>
            <h3 class="lx-rec-name latin">${t("home.sample.name")}</h3>
            <div class="lx-rec-why">
              <span class="lx-rec-why-title">${t("home.sample.whyTitle")}</span>
              <div class="lx-rec-chips">
                ${reasons.map((r) => `<span class="lx-chip">✓ ${r}</span>`).join("")}
              </div>
            </div>
          </div>
          <div class="lx-rec-score">
            <div class="lx-rec-ring" style="--p:95">
              <span class="lx-rec-pct latin">${toFaDigits(95)}<small>%</small></span>
            </div>
            <span class="lx-rec-compat">${t("home.sample.compatLabel")}</span>
          </div>
        </div>
        <p class="lx-note reveal">${t("home.sample.note")}</p>
      </section>

      <!-- 6. GIFT DISCOVERY -->
      <section class="lx-section container">
        <div class="lx-gift reveal">
          <span class="lx-gift-ic">${giftIcon("")}</span>
          <h2 class="lx-title">${t("home.gift.title")}</h2>
          <p class="lx-gift-text">${t("home.gift.text")}</p>
          <a class="btn btn-primary btn-lg" href="#/gift-test">${t("home.gift.cta")}</a>
        </div>
      </section>

      <!-- 7. FINAL CTA -->
      <section class="lx-final">
        <div class="lx-final-glow" aria-hidden="true"></div>
        <div class="container lx-final-inner reveal">
          <h2 class="lx-final-title">${t("home.finalCta.title")}</h2>
          <a class="btn btn-primary btn-lg" href="#/gender">${t("home.finalCta.cta")}</a>
        </div>
      </section>

    </div>
  `;

  wireScroll(view);
  wireReveal(view);
  wireParallax(view);
}

/* --- cursor parallax on the hero scene ------------------------------------
 * Tilts the stage a few degrees toward the cursor. Because the bottle sits on
 * its own translateZ plane it swings further than the essences behind it, so
 * the scene gains depth instead of just rotating as one flat picture.
 * Pointer-driven only — ignored on touch and when reduced motion is asked for.
 */
function wireParallax(view) {
  const stage = view.querySelector(".lx-stage");
  const depth = view.querySelector(".lx-depth");
  if (!stage || !depth) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;

  const MAX = 7; // degrees — past this the glass starts to look like it is falling over
  let frame = 0;

  const onMove = (e) => {
    if (frame) return; // one update per animation frame
    frame = requestAnimationFrame(() => {
      frame = 0;
      const r = stage.getBoundingClientRect();
      if (!r.width || !r.height) return;
      const nx = (e.clientX - r.left) / r.width - 0.5;
      const ny = (e.clientY - r.top) / r.height - 0.5;
      depth.style.setProperty("--rx", `${(nx * MAX).toFixed(2)}deg`);
      depth.style.setProperty("--ry", `${(-ny * MAX).toFixed(2)}deg`);
    });
  };

  const reset = () => {
    depth.style.setProperty("--rx", "0deg");
    depth.style.setProperty("--ry", "0deg");
  };

  window.addEventListener("pointermove", onMove, { passive: true });
  window.addEventListener("pointerleave", reset, { passive: true });
  // the router swaps #view wholesale, so drop the listeners with the page
  const stop = new MutationObserver(() => {
    if (!document.body.contains(stage)) {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerleave", reset);
      if (frame) cancelAnimationFrame(frame);
      stop.disconnect();
    }
  });
  stop.observe(view, { childList: true });
}

/* --- abstract hero illustration (discovery / identity / AI / aura) -------- */
/* -------------------------------------------------------------------------
 * Hero scene — «پیدایش رایحه» / The Genesis of a Scent
 *
 * A composition rather than a diagram: raw essences drift in along hand-drawn
 * curves, are drawn into the flacon, and the finished scent rises out of the
 * neck and disperses into the air.
 *
 * Depth is real, not implied — the bottle is split across several translateZ
 * planes inside a `perspective` stage, so the mouse parallax in wireParallax()
 * moves the glass, the liquid and the highlight by different amounts.
 *
 * Deliberately asymmetric: the flacon sits a little right of centre, the key
 * light comes from the upper left, the ingredient paths are uneven, and every
 * duration is a different prime-ish number so nothing ever visibly loops in
 * step. Perfect radial symmetry is what makes a background look machine-made.
 * ---------------------------------------------------------------------- */

/**
 * The six raw materials standing around the flacon, each drawn as itself —
 * a rose, a citrus slice, a cedar shaving, a star anise, a drop of water and
 * a piece of amber. Every one sends its essence down a curve into the neck.
 *   art    which drawing in <defs> to place
 *   x, y   where it sits, in scene coordinates
 *   fam    its scent family, which colours both the drawing and its essence
 *   bob    how long it takes to breathe once (all different, so they never sync)
 *   d      the path its essence travels into the bottle
 */
const INGREDIENTS = [
  { art: "Rose",   fam: "floral",  x: 78,  y: 118, s: 1.4, bob: 6.1, dur: 7.3,  delay: 0,
    d: "M 106 136 C 154 156, 206 174, 248 198" },
  { art: "Citrus", fam: "citrus",  x: 454, y: 98,  s: 1.34,  bob: 7.4, dur: 8.9,  delay: 1.4,
    d: "M 436 120 C 386 144, 326 170, 294 198" },
  { art: "Cedar",  fam: "woody",   x: 54,  y: 292, s: 1.34,  bob: 8.3, dur: 9.7,  delay: 2.9,
    d: "M 86 282 C 132 260, 198 230, 246 204" },
  { art: "Anise",  fam: "spicy",   x: 478, y: 274, s: 1.28, bob: 6.8, dur: 8.1,  delay: 0.8,
    d: "M 458 266 C 408 248, 338 224, 294 204" },
  { art: "Water",  fam: "aquatic", x: 92,  y: 432, s: 1.34,  bob: 5.6, dur: 11.3, delay: 4.1,
    d: "M 114 412 C 150 356, 206 272, 244 212" },
  { art: "Amber",  fam: "amber",   x: 456, y: 414, s: 1.34,  bob: 7.9, dur: 10.1, delay: 2.2,
    d: "M 436 396 C 400 344, 332 272, 296 212" },
];

/** Line-art for each raw material, drawn once in <defs> and placed with <use>.
 *  Everything uses currentColor so the family class on the <use> tints it. */
function ingredientArt() {
  const anisePetals = Array.from({ length: 8 }, (_, i) =>
    `<ellipse cx="0" cy="-11.5" rx="4.4" ry="7.6" transform="rotate(${i * 45})"/>`
  ).join("");

  return `
  <!-- A rose seen from above. The first attempt was a bare spiral and read as
       a snail; a lobed bloom outline with petal separations is what makes it
       legible at this size. -->
  <g id="lxRose" fill="none" stroke="currentColor" stroke-width="1.7"
     stroke-linecap="round" stroke-linejoin="round">
    <path d="M -3 20 C -4 27, -9 31, -16 32" stroke-opacity=".75"/>
    <path d="M -7 26 C -13 24, -19 26, -21 31 C -14 34, -9 31, -7 26 Z"
          fill="currentColor" fill-opacity=".22"/>
    <path d="M 0 -18 C 9 -21, 18 -14, 17 -5 C 24 -1, 23 9, 15 14
             C 14 22, 4 25, -3 20 C -11 24, -19 18, -18 9
             C -25 4, -23 -7, -15 -11 C -15 -19, -7 -22, 0 -18 Z"
          fill="currentColor" fill-opacity=".13"/>
    <path d="M -1 -9 C 5 -11, 11 -7, 10 0 C 9 7, 2 10, -3 7
             C -9 3, -8 -6, -1 -9 Z" stroke-opacity=".85"/>
    <path d="M 2 -4 C 6 -5, 8 -1, 6 2 C 4 5, 0 4, -1 2" stroke-opacity=".65"
          stroke-width="1.3"/>
    <path d="M 0 -18 L -1 -9 M 17 -5 L 10 0 M 15 14 L 5 7
             M -3 20 L -3 7 M -18 9 L -8 4 M -15 -11 L -6 -7"
          stroke-opacity=".3" stroke-width="1.1"/>
  </g>

  <g id="lxCitrus" fill="none" stroke="currentColor" stroke-width="1.6">
    <circle r="17"/>
    <circle r="12.4" stroke-opacity=".55"/>
    <g stroke-opacity=".7" stroke-width="1.2">
      <path d="M 0 0 V -12.4"/><path d="M 0 0 L 10.7 -6.2"/><path d="M 0 0 L 10.7 6.2"/>
      <path d="M 0 0 V 12.4"/><path d="M 0 0 L -10.7 6.2"/><path d="M 0 0 L -10.7 -6.2"/>
    </g>
  </g>

  <g id="lxCedar" fill="none" stroke="currentColor" stroke-width="1.6"
     stroke-linecap="round" stroke-linejoin="round">
    <path d="M -20 -9 L 13 -15 C 18 -16, 22 -13, 21 -8 L 17 9
             C 16 14, 12 17, 7 16 L -19 11 C -23 10, -25 6, -24 2 Z"
          fill="currentColor" fill-opacity=".12"/>
    <path d="M -16 -5 C -4 -7, 8 -9, 18 -9" stroke-opacity=".5" stroke-width="1.1"/>
    <path d="M -18 1 C -6 -1, 7 -3, 19 -3" stroke-opacity=".5" stroke-width="1.1"/>
    <path d="M -17 7 C -5 5, 6 3, 16 3" stroke-opacity=".5" stroke-width="1.1"/>
  </g>

  <g id="lxAnise" fill="none" stroke="currentColor" stroke-width="1.4">
    <g fill="currentColor" fill-opacity=".1">${anisePetals}</g>
    <circle r="3.6" fill="currentColor" fill-opacity=".35" stroke="none"/>
  </g>

  <g id="lxWater" fill="none" stroke="currentColor" stroke-width="1.7"
     stroke-linecap="round">
    <path d="M 0 -17 C 7 -6, 13 1, 13 7 C 13 14, 7 19, 0 19
             C -7 19, -13 14, -13 7 C -13 1, -7 -6, 0 -17 Z"
          fill="currentColor" fill-opacity=".12"/>
    <path d="M -5 7 C -5 11, -2 14, 1 14" stroke-opacity=".55" stroke-width="1.2"/>
    <path d="M -21 25 C -13 22, 13 22, 21 25" stroke-opacity=".35" stroke-width="1.2"/>
  </g>

  <g id="lxAmber" fill="none" stroke="currentColor" stroke-width="1.6"
     stroke-linejoin="round">
    <path d="M -14 -6 L -4 -17 L 10 -14 L 16 -1 L 9 13 L -6 16 L -15 6 Z"
          fill="currentColor" fill-opacity=".18"/>
    <path d="M -4 -17 L -1 -2 L 16 -1 M -1 -2 L -6 16 M -1 -2 L -14 -6"
          stroke-opacity=".45" stroke-width="1.1"/>
  </g>`;
}

function heroScene() {
  const streams = INGREDIENTS.map(
    (g, i) => `<path class="lx-stream lx-t-${g.fam}" id="lxP${i}" d="${g.d}"/>`
  ).join("");

  const pieces = INGREDIENTS.map(
    (g) => `<use class="lx-ing lx-t-${g.fam}" href="#lx${g.art}"
                 transform="translate(${g.x} ${g.y}) scale(${g.s})"
                 style="--bob:${g.bob}s"/>`
  ).join("");

  // SMIL keeps the essence droplets in the SVG's own coordinate space, so they
  // stay glued to their curve at every screen size without any JS. Two per
  // stream, half a cycle apart, so each ingredient reads as "still flowing".
  const drops = INGREDIENTS.flatMap((g, i) =>
    [0, g.dur / 2].map(
      (off) => `
      <circle class="lx-drop lx-d-${g.fam}" r="4.5">
        <animateMotion dur="${g.dur}s" begin="-${(g.delay + off).toFixed(2)}s"
                       repeatCount="indefinite" calcMode="spline"
                       keyPoints="0;1" keyTimes="0;1" keySplines="0.42 0 0.35 1">
          <mpath href="#lxP${i}"/>
        </animateMotion>
        <animate attributeName="r" dur="${g.dur}s"
                 begin="-${(g.delay + off).toFixed(2)}s" repeatCount="indefinite"
                 values="1.5;5;4;0" keyTimes="0;0.2;0.78;1"/>
        <animate attributeName="opacity" dur="${g.dur}s"
                 begin="-${(g.delay + off).toFixed(2)}s" repeatCount="indefinite"
                 values="0;1;0.9;0" keyTimes="0;0.16;0.74;1"/>
      </circle>`
    )
  ).join("");

  // The scent lifting off the flacon. It starts just above the cap and is
  // painted AFTER the bottle — drawn before, the glass and the cap simply
  // hid it. Uneven radii and offsets so it drifts rather than puffs.
  const plumes = [
    [266, 0, 15, 1.0], [288, 1.7, 20, 0.85], [246, 3.1, 12, 0.9],
    [302, 4.6, 24, 0.6], [258, 6.2, 18, 0.75], [276, 7.8, 14, 0.8],
  ]
    .map(
      ([x, d, r, o]) =>
        `<circle class="lx-plume" cx="${x}" cy="84" r="${r}"
                 style="--d:${d}s; --o:${o}"/>`
    )
    .join("");

  return `
  <div class="lx-stage">
    <div class="lx-depth">

      <!-- The viewBox starts at y = -140 purely to give the scent headroom to
           rise into. Every drawing coordinate below is unchanged; without the
           extra space the plumes left the box the moment they lifted off and
           the hero's top fade erased them. -->
      <svg class="lx-scene" viewBox="0 -140 540 700" fill="none"
           xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <defs>
          <linearGradient id="lxGlass" x1="0.1" y1="0" x2="0.9" y2="1">
            <stop offset="0%"  stop-color="#fff" stop-opacity="0.26"/>
            <stop offset="38%" stop-color="#fff" stop-opacity="0.05"/>
            <stop offset="72%" stop-color="#fff" stop-opacity="0.11"/>
            <stop offset="100%" stop-color="#fff" stop-opacity="0.03"/>
          </linearGradient>
          <linearGradient id="lxJuice" x1="0" y1="0" x2="0.35" y2="1">
            <stop offset="0%"   stop-color="var(--primary-soft)" stop-opacity="0.95"/>
            <stop offset="55%"  stop-color="var(--primary)"      stop-opacity="0.85"/>
            <stop offset="100%" stop-color="var(--primary-deep)" stop-opacity="0.95"/>
          </linearGradient>
          <radialGradient id="lxBloom" cx="42%" cy="38%" r="62%">
            <stop offset="0%"   stop-color="var(--primary)" stop-opacity="0.30"/>
            <stop offset="55%"  stop-color="var(--primary)" stop-opacity="0.07"/>
            <stop offset="100%" stop-color="var(--primary)" stop-opacity="0"/>
          </radialGradient>
          <radialGradient id="lxVapor" cx="50%" cy="60%" r="50%">
            <stop offset="0%"   stop-color="var(--primary-soft)" stop-opacity="0.85"/>
            <stop offset="55%"  stop-color="var(--primary)"      stop-opacity="0.40"/>
            <stop offset="100%" stop-color="var(--primary)"      stop-opacity="0"/>
          </radialGradient>
          <radialGradient id="lxPool" cx="50%" cy="50%" r="50%">
            <stop offset="0%"   stop-color="var(--primary)" stop-opacity="0.34"/>
            <stop offset="100%" stop-color="var(--primary)" stop-opacity="0"/>
          </radialGradient>
          <clipPath id="lxBody">
            <path d="M 248 196 C 248 216, 208 226, 183 250 C 164 268, 160 288, 160 326
                     L 160 462 C 160 492, 178 508, 206 508 L 334 508
                     C 362 508, 380 492, 380 462 L 380 326
                     C 380 288, 376 268, 357 250 C 332 226, 292 216, 292 196 Z"/>
          </clipPath>
          <filter id="lxSoft" x="-70%" y="-70%" width="240%" height="240%">
            <feGaussianBlur stdDeviation="9"/>
          </filter>
          <filter id="lxHaze" x="-90%" y="-90%" width="280%" height="280%">
            <feGaussianBlur stdDeviation="9"/>
          </filter>
          ${ingredientArt()}
        </defs>

        <!-- ambient bloom, off-centre to the upper left (the key light) -->
        <ellipse cx="236" cy="330" rx="230" ry="210" fill="url(#lxBloom)"/>

        <!-- the raw materials and the essence they send into the flacon.
             No blur filter on the streams — blurring a 1px stroke in a
             540-unit viewBox turns it into a neon tube once the SVG is scaled
             up. Hairlines read as drawn ink. -->
        <g class="lx-streams">${streams}</g>
        <g class="lx-ingredients">${pieces}</g>
        <g class="lx-drops">${drops}</g>

        <!-- light pooling under the flacon, so it stands on something -->
        <ellipse class="lx-pool" cx="270" cy="512" rx="150" ry="22" fill="url(#lxPool)"/>

        <!-- ---- the flacon ---- -->
        <g class="lx-bottle">
          <!-- liquid, clipped to the body -->
          <g clip-path="url(#lxBody)">
            <path class="lx-juice" fill="url(#lxJuice)"
                  d="M 150 366 C 198 350, 236 382, 284 372 C 330 362, 358 342, 392 356
                     L 392 520 L 150 520 Z"/>
            <ellipse class="lx-juice-gloss" cx="236" cy="392" rx="52" ry="11"/>
          </g>

          <!-- glass body -->
          <path class="lx-glass" fill="url(#lxGlass)"
                d="M 248 196 C 248 216, 208 226, 183 250 C 164 268, 160 288, 160 326
                   L 160 462 C 160 492, 178 508, 206 508 L 334 508
                   C 362 508, 380 492, 380 462 L 380 326
                   C 380 288, 376 268, 357 250 C 332 226, 292 216, 292 196 Z"/>

          <!-- neck + collar + cap -->
          <path class="lx-glass" fill="url(#lxGlass)"
                d="M 247 150 L 293 150 L 293 198 L 247 198 Z"/>
          <rect class="lx-collar" x="239" y="138" width="62" height="14" rx="6"/>
          <path class="lx-cap" d="M 236 90 L 304 90 C 310 90, 313 94, 313 100
                                  L 313 132 C 313 138, 310 142, 304 142
                                  L 236 142 C 230 142, 227 138, 227 132
                                  L 227 100 C 227 94, 230 90, 236 90 Z"/>
          <path class="lx-cap-lit" d="M 238 95 L 256 95 L 256 137 L 238 137 Z"/>
          <path class="lx-cap-edge" d="M 231 102 L 309 102 M 231 128 L 309 128"/>

          <!-- specular sweep across the glass -->
          <g clip-path="url(#lxBody)">
            <path class="lx-spec" d="M 118 300 L 196 196 L 234 196 L 156 300 Z"/>
          </g>
          <!-- rim light down the right edge, where the key light wraps -->
          <path class="lx-rim" d="M 377 268 C 380 292, 380 306, 380 330 L 380 460"/>
        </g>

        <!-- the finished scent, rising off the flacon and into the air -->
        <g class="lx-plumes" filter="url(#lxHaze)">${plumes}</g>
      </svg>

      <span class="lx-grain" aria-hidden="true"></span>
    </div>
  </div>`;
}

/* --- smooth in-page scroll for the "How It Works" button ----------------- */
function wireScroll(view) {
  view.querySelectorAll("[data-scroll]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = view.querySelector(`#${btn.dataset.scroll}`);
      target?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });
}

/* --- reveal-on-scroll + animated signature bars (IntersectionObserver) ---- */
function wireReveal(view) {
  const items = view.querySelectorAll(".reveal");
  if (!("IntersectionObserver" in window)) {
    items.forEach((el) => el.classList.add("is-visible"));
    view.querySelectorAll(".lx-dna-fill").forEach((f) => (f.style.width = `${f.dataset.v}%`));
    return;
  }
  const io = new IntersectionObserver(
    (entries, obs) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        e.target.classList.add("is-visible");
        e.target.querySelectorAll?.(".lx-dna-fill").forEach((f) => (f.style.width = `${f.dataset.v}%`));
        obs.unobserve(e.target);
      });
    },
    { threshold: 0.15, rootMargin: "0px 0px -40px 0px" }
  );
  items.forEach((el) => io.observe(el));
}
