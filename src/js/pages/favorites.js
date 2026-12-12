import { t } from "../i18n/index.js";
import { getState } from "../state/store.js";
import { getPerfumeById } from "../data/perfumes.js";
import { perfumeCard, wireFavButtons } from "../ui/perfumeCard.js";
import { feedbackPanel, wireFeedback } from "../ui/feedbackBar.js";
import { flushFeedback } from "../data/feedback.js";
import { toFaDigits } from "../utils/format.js";

/** علاقه‌مندی‌ها — hearted perfumes, tied to the signed-in account. */
export function renderFavorites(view) {
  if (!getState().user?.token) {
    view.innerHTML = `
      <section class="container catalog">
        <div class="section-head">
          <h1 class="section-title">${t("favorites.title")}</h1>
        </div>
        <div class="empty-state">
          <p>${t("favorites.needAccountLead")}</p>
          <a class="btn btn-primary" href="#/account">${t("giftTest.goAccount")}</a>
        </div>
      </section>`;
    return;
  }

  view.innerHTML = `
    <section class="container catalog">
      <div class="section-head">
        <h1 class="section-title">${t("favorites.title")}</h1>
        <p id="favCount"></p>
      </div>
      <div class="perfume-grid" id="favGrid"></div>
      <div class="empty-state" id="favEmpty" hidden>
        <p>${t("favorites.empty")}</p>
        <a class="btn btn-primary" href="#/catalog">${t("favorites.goCatalog")}</a>
      </div>
      <div id="favFeedback"></div>
    </section>
  `;

  const grid = view.querySelector("#favGrid");
  const empty = view.querySelector("#favEmpty");
  const count = view.querySelector("#favCount");
  const fbHost = view.querySelector("#favFeedback");

  function paint() {
    const list = getState().favorites.map(getPerfumeById).filter(Boolean);
    grid.innerHTML = list.map((p) => perfumeCard(p)).join("");
    empty.hidden = list.length > 0;
    count.textContent = list.length
      ? t("account.favCount").replace("{count}", toFaDigits(list.length))
      : "";
    // Asking here is the start of ROBO's DS-F2: nothing can be calibrated
    // until real people say whether a suggestion actually worked.
    fbHost.innerHTML = feedbackPanel(list);
  }

  wireFavButtons(grid, paint); // un-hearting removes the card immediately
  wireFeedback(fbHost, getState().favorites.map(getPerfumeById).filter(Boolean));
  paint();
  flushFeedback(); // hand over anything queued from an earlier, offline visit
}
