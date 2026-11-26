import { t } from "../i18n/index.js";
import { PERFUMES } from "../data/perfumes.js";
import { FAMILIES } from "../data/families.js";
import { loadLibrary } from "../data/library.js";
import {
  loadAllergenMap, allergenName, allergenUi,
  allergensPresentIn, isSafeFor,
} from "../data/allergens.js";
import { getState, setState } from "../state/store.js";
import { perfumeCard, wireFavButtons } from "../ui/perfumeCard.js";
import { toFaDigits } from "../utils/format.js";

/**
 * گنجینه‌ی عطرها (top-nav section)
 * Browse the whole DB: gender tabs (همه/زنانه/مردانه/یونیسکس) + text search
 * (name/brand) + season/family/strength filters. All filters combine.
 * This page keeps the general palette (it's a nav page).
 *
 * Two collections live side by side (ROBO Stage 3):
 *   curated  the 100 hand-written perfumes — Persian copy, always loaded
 *   library  2,821 imported ones — fetched on demand, catalogue-only unless
 *            they made the recommendation cut
 * The page opens on "curated" so it stays instant; the library arrives only
 * when the visitor asks for it. Results are paged because a few thousand
 * cards at once would choke the DOM.
 */
const FILTERS = ["all", "feminine", "masculine", "unisex"];
const SEASONS = ["warm", "cold"];
const STRENGTHS = ["light", "medium", "strong"];
const SCOPES = ["curated", "library", "both"];
const PAGE_SIZE = 48;

export function renderCatalog(view) {
  const { gender } = getState();
  const state = {
    tab: gender && FILTERS.includes(gender) ? gender : "all",
    q: "",
    season: "any",
    family: "any",
    strength: "any",
    scope: "curated",
    shown: PAGE_SIZE,
    library: null, // filled in on first "library"/"both" switch
    loading: false,
    avoid: [...(getState().avoidAllergens ?? [])], // remembered between visits
  };

  view.innerHTML = `
    <section class="container catalog">
      <div class="section-head">
        <h1 class="section-title">${t("catalog.title")}</h1>
        <p id="catalogCount"></p>
      </div>

      <div class="catalog-scope" id="catalogScope" role="tablist">
        ${SCOPES.map(
          (s) => `<button class="scope-tab ${s === state.scope ? "is-active" : ""}"
                    type="button" data-scope="${s}" role="tab"
                    aria-selected="${s === state.scope}">${t(`catalog.scope.${s}`)}</button>`
        ).join("")}
      </div>

      <div class="catalog-tabs" id="catalogTabs" role="tablist">
        ${FILTERS.map(
          (f) => `<button class="cat-tab ${f === state.tab ? "is-active" : ""}"
                    type="button" data-filter="${f}" role="tab"
                    aria-selected="${f === state.tab}">${tabLabel(f)}</button>`
        ).join("")}
      </div>

      <div class="catalog-controls">
        <input class="catalog-search" id="catalogSearch" type="search"
               placeholder="${t("catalog.search")}" autocomplete="off" />
        <select class="filter-select" id="filterSeason" aria-label="${t("catalog.filterSeason")}">
          <option value="any">${t("catalog.filterSeason")}: ${t("catalog.any")}</option>
          ${SEASONS.map((s) => `<option value="${s}">${t(`quiz.questions.season.options.${s}`)}</option>`).join("")}
        </select>
        <select class="filter-select" id="filterFamily" aria-label="${t("catalog.filterFamily")}">
          <option value="any">${t("catalog.filterFamily")}: ${t("catalog.any")}</option>
          ${FAMILIES.map((f) => `<option value="${f}">${t(`families.${f}.name`)}</option>`).join("")}
        </select>
        <select class="filter-select" id="filterStrength" aria-label="${t("catalog.filterStrength")}">
          <option value="any">${t("catalog.filterStrength")}: ${t("catalog.any")}</option>
          ${STRENGTHS.map((s) => `<option value="${s}">${t(`quiz.questions.strength.options.${s}`)}</option>`).join("")}
        </select>
      </div>

      <details class="allergen-box" id="allergenBox">
        <summary>
          <span>${allergenUi("title")}</span>
          <span class="allergen-count" id="allergenCount"></span>
        </summary>
        <p class="allergen-hint">${allergenUi("hint")}</p>
        <div class="allergen-grid" id="allergenGrid"></div>
        <p class="allergen-caveat">${allergenUi("caveat")}</p>
      </details>

      <p class="allergen-excluded" id="allergenExcluded" hidden></p>
      <div class="perfume-grid" id="perfumeGrid"></div>
      <p class="no-results" id="noResults" hidden>${t("catalog.noResults")}</p>
      <div class="catalog-more">
        <button class="btn btn-ghost" id="moreBtn" type="button" hidden></button>
      </div>
    </section>
  `;

  const grid = view.querySelector("#perfumeGrid");
  const count = view.querySelector("#catalogCount");
  const empty = view.querySelector("#noResults");
  const tabs = view.querySelector("#catalogTabs");
  const scopeTabs = view.querySelector("#catalogScope");
  const moreBtn = view.querySelector("#moreBtn");
  const allergenGrid = view.querySelector("#allergenGrid");
  const allergenCount = view.querySelector("#allergenCount");
  const excludedNote = view.querySelector("#allergenExcluded");

  /** The collection the scope tabs select, before any filtering. */
  function source() {
    const lib = state.library ?? [];
    if (state.scope === "library") return lib;
    if (state.scope === "both") return PERFUMES.concat(lib);
    return PERFUMES;
  }

  function filtered() {
    let list = source();
    if (state.tab !== "all") list = list.filter((p) => p.gender === state.tab);
    const q = state.q.trim().toLowerCase();
    if (q) {
      list = list.filter(
        (p) => p.name.toLowerCase().includes(q) || p.brand.toLowerCase().includes(q)
      );
    }
    // a season pick also allows all-season perfumes
    if (state.season !== "any")
      list = list.filter((p) => p.season === state.season || p.season === "all");
    if (state.family !== "any")
      list = list.filter((p) => (p.families[state.family] ?? 0) >= 3);
    if (state.strength !== "any")
      list = list.filter((p) => p.strength === state.strength);
    return list;
  }

  /** Perfumes dropped purely by the allergen choice, so the count is honest
   *  about what the filter did rather than silently shrinking the grid. */
  function applyAllergens(list) {
    if (!state.avoid.length) return { kept: list, dropped: 0 };
    const kept = list.filter((p) => isSafeFor(p, state.avoid));
    return { kept, dropped: list.length - kept.length };
  }

  /** Offer only the allergens that actually occur in what is loaded, each
   *  with its perfume count — limonene sits in ~97% of the catalogue, and a
   *  filter that silently leaves 74 results would just look broken. */
  function paintAllergens() {
    const pool = source();
    const present = allergensPresentIn(pool);
    if (!present.length) {
      view.querySelector("#allergenBox").hidden = true;
      return;
    }
    view.querySelector("#allergenBox").hidden = false;
    allergenGrid.innerHTML = present
      .map(([id, n]) => {
        const on = state.avoid.includes(id);
        const share = n / pool.length;
        return `<label class="allergen-item ${on ? "is-on" : ""}">
          <input type="checkbox" data-allergen="${id}" ${on ? "checked" : ""} />
          <span class="allergen-name">${allergenName(id)}</span>
          <span class="allergen-n">${toFaDigits(n)}</span>
          ${share > 0.9 ? `<span class="allergen-warn" title="${allergenUi("few")}">!</span>` : ""}
        </label>`;
      })
      .join("");
    allergenCount.textContent = state.avoid.length
      ? toFaDigits(state.avoid.length)
      : "";
  }

  function paint() {
    if (state.loading) {
      grid.innerHTML = `<p class="pd-loading">${t("catalog.loading")}</p>`;
      empty.hidden = true;
      moreBtn.hidden = true;
      count.textContent = "";
      return;
    }
    const { kept: list, dropped } = applyAllergens(filtered());
    excludedNote.hidden = dropped === 0;
    if (dropped)
      excludedNote.textContent = allergenUi("hidden").replace("{n}", toFaDigits(dropped));
    // Best first inside the library — but by a confidence-weighted score, not
    // the raw rating: a 9.7 from three voters is not better than a 7.8 from
    // twelve hundred. Standard Bayesian average, pulled toward the dataset
    // mean until a perfume has earned enough votes to speak for itself.
    if (state.scope !== "curated") list.sort((a, b) => rank(b) - rank(a));
    const page = list.slice(0, state.shown);
    grid.innerHTML = page.map((p) => perfumeCard(p)).join("");
    empty.hidden = list.length > 0;
    count.textContent = t("catalog.subtitle").replace("{count}", toFaDigits(list.length));
    const left = list.length - page.length;
    moreBtn.hidden = left <= 0;
    if (left > 0)
      moreBtn.textContent = `${t("catalog.showMore")} (${toFaDigits(left)})`;
  }

  /** Scope switch: fetch the library the first time it is needed. */
  async function setScope(next) {
    state.scope = next;
    state.shown = PAGE_SIZE;
    scopeTabs.querySelectorAll(".scope-tab").forEach((b) => {
      const on = b.dataset.scope === next;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-selected", String(on));
    });
    if (next !== "curated" && !state.library) {
      state.loading = true;
      paint();
      state.library = await loadLibrary();
      state.loading = false;
    }
    paintAllergens(); // the offered allergens follow the visible collection
    paint();
  }

  scopeTabs.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-scope]");
    if (btn && btn.dataset.scope !== state.scope) setScope(btn.dataset.scope);
  });

  moreBtn.addEventListener("click", () => {
    state.shown += PAGE_SIZE;
    paint();
  });

  allergenGrid.addEventListener("change", (e) => {
    const box = e.target.closest("[data-allergen]");
    if (!box) return;
    const id = box.dataset.allergen;
    state.avoid = box.checked
      ? [...state.avoid, id]
      : state.avoid.filter((x) => x !== id);
    setState({ avoidAllergens: state.avoid }); // remembered across pages
    state.shown = PAGE_SIZE;
    box.closest(".allergen-item")?.classList.toggle("is-on", box.checked);
    allergenCount.textContent = state.avoid.length ? toFaDigits(state.avoid.length) : "";
    paint();
  });

  tabs.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-filter]");
    if (!btn) return;
    state.tab = btn.dataset.filter;
    state.shown = PAGE_SIZE;
    tabs.querySelectorAll(".cat-tab").forEach((b) => {
      const on = b === btn;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-selected", String(on));
    });
    paint();
  });

  view.querySelector("#catalogSearch").addEventListener("input", (e) => {
    state.q = e.target.value;
    state.shown = PAGE_SIZE; // a new query starts at page 1
    paint();
  });
  [["filterSeason", "season"], ["filterFamily", "family"], ["filterStrength", "strength"]].forEach(
    ([id, key]) => {
      view.querySelector(`#${id}`).addEventListener("change", (e) => {
        state[key] = e.target.value;
        state.shown = PAGE_SIZE;
        paint();
      });
    }
  );

  wireFavButtons(grid);
  paint();

  // The allergen table is small and the page is useful without it, so it is
  // fetched after the first paint and the filter simply appears when ready.
  loadAllergenMap().then(() => {
    paintAllergens();
    if (state.avoid.length) paint(); // a remembered choice must apply at once
  });
}

function tabLabel(f) {
  return f === "all" ? t("catalog.all") : t(`gender.options.${f}.label`);
}

/** Prior: the dataset's mean rating, and the vote count at which a perfume's
 *  own rating outweighs that prior. */
const RANK_PRIOR = 7.0;
const RANK_VOTES = 60;

/** Confidence-weighted rating. Curated perfumes (no rating) sort just above
 *  the prior so the hand-written 100 stay near the top of "Everything". */
function rank(p) {
  if (!p.rating || !p.votes) return RANK_PRIOR + 0.05;
  const v = p.votes;
  return (v * p.rating + RANK_VOTES * RANK_PRIOR) / (v + RANK_VOTES);
}
