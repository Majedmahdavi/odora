/**
 * Feedback bar — the visible half of ROBO's DS-F2 collection.
 *
 * A deliberately tiny ask: one perfume, two buttons, no form. Satisfaction
 * data only becomes useful in volume (ROBO wants ≥100 events before
 * `chain.calibrate()` can run), and volume comes from the rating costing the
 * visitor nothing.
 *
 * Reusable on purpose. The highest-value place for this is the results page,
 * right under each recommendation, where the rating carries a rank and a
 * score. That file is being worked on elsewhere at the moment, so this ships
 * on the favorites page first; mounting it on results later is one call:
 *
 *     container.innerHTML = feedbackPanel(top.map(r => r.perfume));
 *     wireFeedback(container, top, { matcherId });
 *
 * Copy lives here rather than in the locale files for the same reason — see
 * the note in data/allergens.js. Fold both in once that work lands.
 */

import { getLang } from "../i18n/index.js";
import { rateRecommendation, verdictFor } from "../data/feedback.js";

const UI = {
  title: ["به سلیقه‌ات خورد؟", "Did these suit you?"],
  hint: [
    "جواب‌هایت کمک می‌کند پیشنهادهای بعدی دقیق‌تر شوند.",
    "Your answers make the next suggestions sharper.",
  ],
  up: ["خوب بود", "Good call"],
  down: ["نه زیاد", "Not really"],
  thanks: ["ثبت شد", "Noted"],
};

const tx = (k) => (getLang() === "fa" ? UI[k][0] : UI[k][1]);

/** One perfume's row. `pf` is a perfume record. */
export function feedbackRow(pf) {
  const given = verdictFor(pf.id);
  return `
    <li class="fb-row ${given ? "is-done" : ""}" data-fb-id="${pf.id}">
      <span class="fb-name latin">${pf.name}</span>
      <span class="fb-brand latin">${pf.brand}</span>
      <span class="fb-actions">
        <button class="fb-btn ${given === "up" ? "is-on" : ""}" type="button"
                data-fb="up" aria-label="${tx("up")}" title="${tx("up")}">&#9650;</button>
        <button class="fb-btn ${given === "down" ? "is-on" : ""}" type="button"
                data-fb="down" aria-label="${tx("down")}" title="${tx("down")}">&#9660;</button>
      </span>
      <span class="fb-state">${given ? tx("thanks") : ""}</span>
    </li>`;
}

/** The whole block. Returns "" for an empty list so callers can drop it in. */
export function feedbackPanel(perfumes) {
  if (!perfumes?.length) return "";
  return `
    <section class="fb-panel">
      <h2 class="fb-title">${tx("title")}</h2>
      <p class="fb-hint">${tx("hint")}</p>
      <ul class="fb-list">${perfumes.map(feedbackRow).join("")}</ul>
    </section>`;
}

/**
 * Wire the panel. `items` may be perfume records or matcher results
 * ({ perfume, score }) — the latter also records rank and score, which is
 * what makes a rating useful for calibrating the ranking itself.
 */
export function wireFeedback(container, items, opts = {}) {
  const byId = new Map();
  items.forEach((it, i) => {
    const pf = it.perfume ?? it;
    byId.set(pf.id, { item: it, rank: it.perfume ? i + 1 : null });
  });

  container.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-fb]");
    if (!btn) return;
    const row = btn.closest("[data-fb-id]");
    const entry = byId.get(row?.dataset.fbId);
    if (!entry) return;

    rateRecommendation(entry.item, btn.dataset.fb, {
      rank: entry.rank,
      matcherId: opts.matcherId ?? null,
    });

    row.querySelectorAll(".fb-btn").forEach((b) =>
      b.classList.toggle("is-on", b === btn)
    );
    row.classList.add("is-done");
    const state = row.querySelector(".fb-state");
    if (state) state.textContent = tx("thanks");
  });
}
