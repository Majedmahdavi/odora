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

const SCENES = ["rose", "tide", "wood"];

function hero() {
  const labels = t("home.hero.scenes");
  return `
    <section class="lx-hero" data-scene="${SCENES[0]}">
      <div class="lx-art" aria-hidden="true">
        ${SCENES.map((scene, i) => `
          <img src="./assets/img/home/${scene}.webp" alt="" fetchpriority="${i ? "low" : "high"}"
            class="lx-photo${i ? "" : " is-current"}">`).join("")}
      </div>
      <div class="container lx-hero-inner">
        <div class="lx-copy">
          <span class="lx-badge">${sparkleIcon()} ${t("home.hero.badge")}</span>
          <h1 class="lx-hero-title">${t("home.hero.title")}
            <span>${t("home.hero.accent")}</span>
          </h1>
          <p class="lx-hero-sub">${t("home.hero.subtitle")}</p>
          <div class="lx-hero-actions">
            <a class="btn btn-primary btn-lg" href="#/gender">
              ${t("home.hero.ctaPrimary")} ${arrowDownIcon("lx-forward")}
            </a>
            <button class="lx-explain" type="button" data-scroll="lxHow">
              ${t("home.hero.ctaSecondary")} ${arrowDownIcon()}
            </button>
          </div>
        </div>
      </div>
      <div class="container lx-hero-foot">
        <div class="lx-controls" dir="ltr">
          <button type="button" aria-label="${t("home.hero.previous")}" data-step="-1">${arrowDownIcon()}</button>
          <button type="button" aria-label="${t("home.hero.next")}" data-step="1">${arrowDownIcon()}</button>
          <div class="lx-counter" aria-hidden="true">
            <span>${toFaDigits("01")}</span><i></i>${toFaDigits(String(SCENES.length).padStart(2, "0"))}
          </div>
        </div>
        <button class="lx-scroll" type="button" data-scroll="lxFeatures">
          <span aria-hidden="true"></span>${t("home.hero.scroll")}
        </button>
        <div class="lx-choices">
          ${SCENES.map((scene, i) => `
            <button type="button" aria-pressed="${i === 0}" aria-label="${labels[i]}" title="${labels[i]}">
              <img src="./assets/img/home/${scene}.webp" alt="" fetchpriority="low">
            </button>`).join("")}
          <span aria-live="polite">${labels[0]}</span>
        </div>
      </div>
    </section>`;
}

const FEATURE_ICONS = [fingerprintIcon, sparkleIcon, giftIcon];
const STEP_ICONS = [chatIcon, helixIcon, targetIcon];

export function renderHome(view) {
  const features = t("home.features.cards") || [];
  const steps = t("home.how.steps") || [];
  const signatureAxes = t("home.signature.axes") || [];
  const reasons = t("home.sample.reasons") || [];

  view.innerHTML = `
    <div class="landing">

      ${hero()}

      <!-- 2. FEATURES -->
      <section class="lx-section container" id="lxFeatures">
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
            </li>`
            )
            .join("")}
        </ol>
      </section>

      <div class="lx-examples container">
        <!-- 4. SCENT SIGNATURE PREVIEW -->
        <section class="lx-section">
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
        <section class="lx-section">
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
      </div>

      <!-- 6. GIFT DISCOVERY -->
      <section class="lx-section container">
        <div class="lx-gift reveal">
          <img src="./assets/img/home/gift.webp" alt="" loading="lazy">
          <h2 class="lx-title">${t("home.gift.title")}</h2>
          <p class="lx-gift-text">${t("home.gift.text")}</p>
          <a class="btn btn-primary btn-lg" href="#/gift-test">${t("home.gift.cta")}</a>
        </div>
      </section>

      <!-- 7. FINAL CTA -->
      <section class="lx-final">
        <div class="container lx-final-inner reveal">
          <h2 class="lx-final-title">${t("home.finalCta.title")}</h2>
          <a class="btn btn-primary btn-lg" href="#/gender">${t("home.finalCta.cta")}</a>
        </div>
      </section>

    </div>
  `;

  wireScroll(view);
  wireReveal(view);
  wireScenes(view);
}

// Manual navigation keeps the artwork still while the visitor reads.
function wireScenes(view) {
  const hero = view.querySelector(".lx-hero");
  const photos = hero.querySelectorAll(".lx-photo");
  const choices = hero.querySelectorAll(".lx-choices button");
  const label = hero.querySelector(".lx-choices span");
  const counter = hero.querySelector(".lx-counter span");
  let current = 0;

  function select(index) {
    current = (index + SCENES.length) % SCENES.length;
    hero.dataset.scene = SCENES[current];
    photos.forEach((photo, i) => photo.classList.toggle("is-current", i === current));
    choices.forEach((choice, i) => choice.setAttribute("aria-pressed", String(i === current)));
    label.textContent = choices[current].getAttribute("aria-label");
    counter.textContent = toFaDigits(String(current + 1).padStart(2, "0"));
    hero.style.setProperty("--progress", (current + 1) / SCENES.length);
  }

  choices.forEach((choice, i) => choice.addEventListener("click", () => select(i)));
  hero.querySelectorAll("[data-step]").forEach((button) => {
    button.addEventListener("click", () => select(current + Number(button.dataset.step)));
  });
}

/* --- smooth in-page scroll for the "How It Works" button ----------------- */
function wireScroll(view) {
  view.querySelectorAll("[data-scroll]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = view.querySelector(`#${btn.dataset.scroll}`);
      target?.scrollIntoView({ block: "start" });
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
