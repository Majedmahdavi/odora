import { perfumeBottle } from "../ui/perfumeBottle.js";
import { t, getLang } from "../i18n/index.js";
import { getPerfumeById } from "../data/perfumes.js";
import { DESC_EN } from "../data/perfumesEn.js";
import { getLibraryById, findLibraryById } from "../data/library.js";
import { noteName } from "../data/noteLabel.js";
import { FAMILIES } from "../data/families.js";
import { heartIcon, giftIcon } from "../ui/icons.js";
import { perfumeCard, wireFavButtons } from "../ui/perfumeCard.js";
import { similarTo } from "../matching/index.js";
import { estimateWearHours } from "../matching/notePhysics.js";
import { getState, isFavorite, toggleFavorite } from "../state/store.js";
import { toFaDigits } from "../utils/format.js";
import { navigate } from "../router.js";
import { applyTheme } from "../ui/theme.js";
import { toast } from "../ui/toast.js";

/**
 * Estimated wear time chip (ROBO Stage 2): hours on skin from the perfume's
 * note-class mix, at the user's current weather temperature when known.
 */
function wearChip(pf) {
  const tempC = getState().weatherTempC ?? 20;
  const hours = estimateWearHours(pf.families, tempC);
  if (!hours) return "";
  return `<span class="meta-chip"><b>${t("perfume.wear")}:</b> ~${toFaDigits(Math.round(hours))} ${t("results.wearHours")}</span>`;
}

/**
 * Facts the imported library carries and the curated 100 do not: release
 * year, community rating, the perfumer, the concentration. All read straight
 * from the source record — nothing here is estimated.
 */
function sourceChips(pf) {
  if (pf.src !== "robo") return "";
  const out = [];
  if (pf.year) out.push(`<span class="meta-chip"><b>${t("perfume.year")}:</b> ${toFaDigits(pf.year)}</span>`);
  if (pf.rating)
    out.push(`<span class="meta-chip is-rating"><b>${t("perfume.rating")}:</b> ${toFaDigits(pf.rating)}${t("perfume.outOf10")}
      <small>(${toFaDigits(pf.votes)} ${t("perfume.votes")})</small></span>`);
  if (pf.conc) out.push(`<span class="meta-chip latin">${pf.conc}</span>`);
  if (pf.perfumer) out.push(`<span class="meta-chip"><b>${t("perfume.perfumer")}:</b> <span class="latin">${pf.perfumer}</span></span>`);
  return out.join("");
}

/**
 * جزئیات عطر (Step 7)
 * Larger art, description, the scent profile (7-family chart = "main notes"),
 * meta (season/occasion/strength) and a placeholder "buy" button for a later
 * phase. Everything is read from the perfume DB by :id.
 */
export async function renderPerfume(view, params) {
  // curated first, then whatever of the library is already in memory, and
  // only then go to the network (a shared link opened cold lands here)
  let pf = getPerfumeById(params.id) || getLibraryById(params.id);
  if (!pf) {
    view.innerHTML = `<section class="container perfume-detail">
      <p class="pd-loading">${t("catalog.loading")}</p></section>`;
    pf = await findLibraryById(params.id);
    if (!pf) return navigate("/catalog");
  }

  applyTheme(pf.gender); // the detail page reflects the perfume's own section

  const occasion = pf.occasion
    .map((o) => t(`quiz.questions.occasion.options.${o}`))
    .join(getLang() === "fa" ? "، " : ", ");
  // library records carry their own English copy; curated ones use DESC_EN
  const desc = getLang() === "fa" ? pf.desc : pf.descEn ?? DESC_EN[pf.id] ?? pf.desc;
  const season = t(`quiz.questions.season.options.${pf.season}`);
  const strength = t(`quiz.questions.strength.options.${pf.strength}`);

  // "main notes" = the family profile, strongest first
  const notes = FAMILIES.map((f) => ({ f, score: pf.families[f] }))
    .filter((n) => n.score > 0)
    .sort((a, b) => b.score - a.score);

  // olfactory pyramid — the perfume's actual ingredients (localized slugs)
  const TIERS = [
    ["top", "perfume.topNotes"],
    ["heart", "perfume.heartNotes"],
    ["base", "perfume.baseNotes"],
  ];
  const structureRows = TIERS.filter(([tier]) => pf.notes?.[tier]?.length)
    .map(
      ([tier, key]) => `
      <div class="tier-row">
        <span class="tier-label">${t(key)}</span>
        <span class="tier-chips">
          ${pf.notes[tier].map((n) => `<span class="note-chip">${noteName(n)}</span>`).join("")}
        </span>
      </div>`
    )
    .join("");

  view.innerHTML = `
    <section class="container perfume-detail">
      <button class="pd-back" id="pdBack" type="button">‹ ${t("perfume.back")}</button>

      <div class="pd-hero">
        <div class="pd-art">${perfumeBottle(pf, { interactive: true })}</div>
        <div class="pd-head">
          <span class="badge badge-${pf.gender}">${t(`gender.options.${pf.gender}.label`)}</span>
          <h1 class="pd-name latin">${pf.name}</h1>
          <p class="pd-brand latin">${pf.brand}</p>
          <p class="pd-desc">${desc}</p>

          <div class="pd-meta">
            <span class="meta-chip"><b>${t("perfume.season")}:</b> ${season}</span>
            <span class="meta-chip"><b>${t("perfume.occasion")}:</b> ${occasion}</span>
            <span class="meta-chip"><b>${t("perfume.strength")}:</b> ${strength}</span>
            ${wearChip(pf)}
            ${sourceChips(pf)}
          </div>

          <div class="pd-actions">
            <button class="btn btn-ghost pd-fav ${isFavorite(pf.id) ? "is-fav" : ""}" id="favBtn" type="button">
              ${heartIcon("icon-heart", isFavorite(pf.id))}
              <span id="favLabel">${isFavorite(pf.id) ? t("perfume.unfav") : t("perfume.fav")}</span>
            </button>
            <button class="btn btn-ghost" id="giftBtn" type="button">
              ${giftIcon("icon-heart")} ${t("perfume.gift")}
            </button>
            <button class="btn btn-ghost" id="buyBtn" type="button" disabled>
              ${t("perfume.buy")} · ${t("perfume.buySoon")}
            </button>
          </div>

          <form class="gift-form" id="giftForm" hidden>
            <div class="field">
              <label for="giftName">${t("perfume.giftName")}</label>
              <input id="giftName" type="text" autocomplete="name" />
            </div>
            <div class="field">
              <label for="giftMsg">${t("perfume.giftMessage")}</label>
              <input id="giftMsg" type="text" />
            </div>
            <button class="btn btn-primary" type="submit">${t("perfume.giftCopy")}</button>
          </form>
        </div>
      </div>

      ${structureRows ? `
      <div class="pd-notes pd-structure">
        <h2>${t("perfume.structure")}</h2>
        <div class="tier-list">${structureRows}</div>
      </div>` : ""}

      <div class="pd-notes">
        <h2>${t("perfume.notesTitle")}</h2>
        <div class="note-bars">
          ${notes
            .map(
              (n) => `
            <div class="note-bar">
              <span class="note-label">${t(`families.${n.f}.name`)}</span>
              <span class="note-track"><span style="width:${(n.score / 5) * 100}%"></span></span>
              <span class="note-val">${toFaDigits(n.score)} ${t("perfume.outOf5")}</span>
            </div>`
            )
            .join("")}
        </div>
      </div>

      <div class="pd-similar">
        <h2>${t("perfume.similar")}</h2>
        <div class="perfume-grid" id="similarGrid">
          ${similarTo(pf).map((s) => perfumeCard(s.perfume)).join("")}
        </div>
      </div>
    </section>
  `;

  view.querySelector("#pdBack")?.addEventListener("click", () => {
    if (history.length > 1) history.back();
    else navigate("/catalog");
  });

  // favorite toggle (needs a signed-in account)
  const favBtn = view.querySelector("#favBtn");
  favBtn.addEventListener("click", () => {
    if (!getState().user?.token) {
      toast(t("favorites.needAccount"));
      navigate("/account");
      return;
    }
    toggleFavorite(pf.id);
    const on = isFavorite(pf.id);
    favBtn.classList.toggle("is-fav", on);
    favBtn.innerHTML = `${heartIcon("icon-heart", on)}
      <span id="favLabel">${on ? t("perfume.unfav") : t("perfume.fav")}</span>`;
  });

  // gift link: open the mini form, then copy a link that reproduces this page
  const giftForm = view.querySelector("#giftForm");
  view.querySelector("#giftBtn").addEventListener("click", () => {
    giftForm.hidden = !giftForm.hidden;
    if (!giftForm.hidden) {
      const user = getState().user;
      if (user && !giftForm.querySelector("#giftName").value)
        giftForm.querySelector("#giftName").value = user.name;
    }
  });
  giftForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      p: pf.id,
      n: giftForm.querySelector("#giftName").value.trim(),
      m: giftForm.querySelector("#giftMsg").value.trim(),
    };
    const encoded = btoa(unescape(encodeURIComponent(JSON.stringify(payload))))
      .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    const link = `${location.origin}${location.pathname}#/gift?g=${encoded}`;
    try {
      await navigator.clipboard.writeText(link);
    } catch {
      window.prompt(t("perfume.giftCopy"), link); // clipboard blocked → manual copy
    }
    toast(t("perfume.giftCopied"));
  });

  wireFavButtons(view.querySelector("#similarGrid"));
}
