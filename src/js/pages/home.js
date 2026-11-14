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

/** The six essences that flow in, each with its own path and tint. */
const ESSENCES = [
  { d: "M -40 120 C 110 96, 196 150, 252 214", c: "citrus", dur: 7.3, delay: 0 },
  { d: "M 580 92 C 430 86, 352 158, 296 216", c: "floral", dur: 8.9, delay: 1.4 },
  { d: "M -30 330 C 90 318, 184 282, 250 232", c: "woody", dur: 9.7, delay: 2.9 },
  { d: "M 570 322 C 452 330, 356 286, 298 234", c: "spicy", dur: 8.1, delay: 0.8 },
  { d: "M 120 520 C 158 430, 212 320, 256 238", c: "aquatic", dur: 11.3, delay: 4.1 },
  { d: "M 430 508 C 396 424, 332 324, 294 240", c: "amber", dur: 10.1, delay: 2.2 },
];

function heroScene() {
  const trails = ESSENCES.map(
    (e, i) => `<path class="lx-trail lx-t-${e.c}" id="lxP${i}" d="${e.d}"/>`
  ).join("");

  // SMIL keeps the droplets in the SVG's own coordinate space, so they stay
  // glued to their curve at every screen size without any JS.
  const drops = ESSENCES.map(
    (e, i) => `
      <circle class="lx-drop lx-d-${e.c}" r="5">
        <animateMotion dur="${e.dur}s" begin="-${e.delay}s" repeatCount="indefinite"
                       keyPoints="0;1" keyTimes="0;1" calcMode="spline"
                       keySplines="0.42 0 0.35 1">
          <mpath href="#lxP${i}"/>
        </animateMotion>
        <animate attributeName="r" dur="${e.dur}s" begin="-${e.delay}s"
                 repeatCount="indefinite" values="2;5.5;4.5;0" keyTimes="0;0.2;0.78;1"/>
        <animate attributeName="opacity" dur="${e.dur}s" begin="-${e.delay}s"
                 repeatCount="indefinite" values="0;1;0.9;0" keyTimes="0;0.16;0.74;1"/>
      </circle>`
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
        </defs>

        <!-- ambient bloom, off-centre to the upper left (the key light) -->
        <ellipse cx="236" cy="330" rx="230" ry="210" fill="url(#lxBloom)"/>

        <!-- the essences, behind the glass. No blur filter on the trails —
             blurring a 1px stroke in a 540-unit viewBox turns it into a neon
             tube once the SVG is scaled up. Hairlines read as drawn ink. -->
        <g class="lx-trails">${trails}</g>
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
