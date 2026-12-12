/**
 * EU declarable fragrance allergens — ROBO item CB-3, closed.
 * ----------------------------------------------------------
 * ROBO built the whole safety apparatus (the Annex III vocabulary, the
 * polyhedral safe set of Theorem 5.4, `GeneticConstraint`) but never had the
 * one thing it needed: which catalogue perfume actually contains what. Its
 * own remaining-work note put the acceptance bar at "≥80% of catalog
 * perfumes mapped at allergen-family level".
 *
 * Odora has that missing half — a real note pyramid for every perfume — so
 * the mapping is a join, not a research project. `tools/allergen_map.json`
 * carries note-slug → allergen, and this module turns it into a lookup.
 *
 * HONESTY BOUNDARY (read before touching the UI copy):
 *   These are INFERRED, not declared. "Rose absolute" implies citronellol
 *   and geraniol because rose oil carries them — it is not read off the
 *   product's own label, and a house may use a reconstruction that does not.
 *   So the result is "likely contains", never "contains", and the product's
 *   own ingredient list stays the authority. Do not harden this wording.
 *
 * Vocabulary source: Regulation (EC) No 1223/2009 Annex III, via ROBO's
 * ds_h1_allergen_list.csv (CAS-checked against PubChem). The 2023/1545
 * expansion is not included — ROBO's list predates it.
 */

import { getLang } from "../i18n/index.js";

/** id → [fa, en, CAS]. CAS numbers come straight from ROBO's verified list. */
export const ALLERGENS = {
  "alpha-isomethyl-ionone": ["آلفا-ایزومتیل یونون", "Alpha-Isomethyl Ionone", "127-51-5"],
  "amyl-cinnamal": ["آمیل سینامال", "Amyl Cinnamal", "122-40-7"],
  "amyl-cinnamyl-alcohol": ["آمیل سینامیل الکل", "Amyl Cinnamyl Alcohol", "101-85-9"],
  "anise-alcohol": ["انیس الکل", "Anise Alcohol", "105-13-5"],
  "benzyl-alcohol": ["بنزیل الکل", "Benzyl Alcohol", "100-51-6"],
  "benzyl-benzoate": ["بنزیل بنزوات", "Benzyl Benzoate", "120-51-4"],
  "benzyl-cinnamate": ["بنزیل سینامات", "Benzyl Cinnamate", "103-41-3"],
  "benzyl-salicylate": ["بنزیل سالیسیلات", "Benzyl Salicylate", "118-58-1"],
  "cinnamal": ["سینامال", "Cinnamal", "104-55-2"],
  "cinnamyl-alcohol": ["سینامیل الکل", "Cinnamyl Alcohol", "104-54-1"],
  "citral": ["سیترال", "Citral", "5392-40-5"],
  "citronellol": ["سیترونلول", "Citronellol", "106-22-9"],
  "coumarin": ["کومارین", "Coumarin", "91-64-5"],
  "eugenol": ["اوژنول", "Eugenol", "97-53-0"],
  "evernia-furfuracea": ["عصارهٔ خزهٔ درخت", "Treemoss Extract", ""],
  "evernia-prunastri": ["عصارهٔ خزهٔ بلوط", "Oakmoss Extract", ""],
  "farnesol": ["فارنزول", "Farnesol", "4602-84-0"],
  "geraniol": ["ژرانیول", "Geraniol", "106-24-1"],
  "hexyl-cinnamal": ["هگزیل سینامال", "Hexyl Cinnamal", "101-86-0"],
  "hydroxycitronellal": ["هیدروکسی‌سیترونلال", "Hydroxycitronellal", "107-75-5"],
  "lyral": ["لیرال", "Lyral", "31906-04-4"],
  "isoeugenol": ["ایزواوژنول", "Isoeugenol", "97-54-1"],
  "limonene": ["لیمونن", "Limonene", "5989-27-5"],
  "linalool": ["لینالول", "Linalool", "78-70-6"],
  "methyl-2-octynoate": ["متیل ۲-اوکتینوات", "Methyl 2-Octynoate", "111-12-6"],
};

/**
 * UI copy for the allergen filter, kept here rather than in the locale files.
 *
 * TEMPORARY, and deliberate: fa.json/en.json currently carry another
 * contributor's uncommitted work, so adding keys there risks losing theirs or
 * mine. The project convention still stands — fold these into both locale
 * files as an `allergens` section once that work lands, and delete this map.
 * (`noteNames.js` is the standing precedent for fa/en pairs living in data.)
 */
const UI = {
  title: ["حساسیت‌ها", "Allergens"],
  hint: [
    "اگر به مادهٔ خاصی حساسیت داری، انتخابش کن تا عطرهایی که احتمالاً آن را دارند کنار بروند.",
    "Pick anything you react to and perfumes likely to contain it drop out.",
  ],
  caveat: [
    "این فهرست از روی نت‌های هر عطر تخمین زده می‌شود، نه از برچسب سازنده. مرجع نهایی، جعبه و برچسب خودِ محصول است.",
    "Estimated from each perfume's notes, not from the maker's declaration. The product's own label remains the authority.",
  ],
  clear: ["پاک کردن", "Clear"],
  hidden: ["{n} عطر به‌خاطر حساسیت کنار گذاشته شد", "{n} hidden by your allergen filter"],
  few: [
    "این ماده تقریباً در همهٔ عطرها هست، برای همین گزینه‌های کمی می‌ماند.",
    "This one is in almost every fragrance, so very little is left.",
  ],
};

/** Localized UI string for the allergen filter. */
export function allergenUi(key) {
  const row = UI[key];
  if (!row) return key;
  return getLang() === "fa" ? row[0] : row[1];
}

const MAP_URL = new URL("./allergenMap.json", import.meta.url);

let noteMap = null;
let mapPromise = null;

/** Load the note→allergen table once. Fails soft: no table, no filtering. */
export function loadAllergenMap() {
  if (noteMap) return Promise.resolve(noteMap);
  if (!mapPromise) {
    mapPromise = fetch(MAP_URL)
      .then((r) => {
        if (!r.ok) throw new Error(`allergen map: ${r.status}`);
        return r.json();
      })
      .then((raw) => {
        delete raw._README;
        noteMap = raw;
        return noteMap;
      })
      .catch((err) => {
        console.warn("allergen map unavailable:", err.message);
        mapPromise = null;
        return (noteMap = {});
      });
  }
  return mapPromise;
}

/** Display name for an allergen id, in the current language. */
export function allergenName(id) {
  const row = ALLERGENS[id];
  if (!row) return id;
  return getLang() === "fa" ? row[0] : row[1];
}

/** Longest map key that sits inside a slug as a whole word, or null. */
const derived = new Map();
let keysByLength = null;

function inherited(slug) {
  if (derived.has(slug)) return derived.get(slug);
  if (!keysByLength) {
    keysByLength = Object.keys(noteMap).sort((a, b) => b.length - a.length);
  }
  let hit = null;
  for (const key of keysByLength) {
    if (slug === key || slug.endsWith(`-${key}`) ||
        slug.startsWith(`${key}-`) || slug.includes(`-${key}-`)) {
      hit = key;
      break;
    }
  }
  derived.set(slug, hit);
  return hit;
}

/**
 * Allergen ids a perfume is likely to carry, from its own note pyramid.
 *
 * A variant inherits from the material it is a variant of: "lavender
 * absolute" carries lavender's coumarin and linalool, "italian-lime" carries
 * lime's limonene. The importer admits ~518 such variants, and without this
 * the safety filter would quietly under-report on every one of them.
 */
export function allergensOf(pf) {
  if (!noteMap || !pf?.notes) return [];
  const found = new Set();
  for (const tier of ["top", "heart", "base"]) {
    for (const slug of pf.notes[tier] ?? []) {
      const key = slug in noteMap ? slug : inherited(slug);
      for (const id of noteMap[key] ?? []) found.add(id);
    }
  }
  return [...found];
}

/** Which of the avoided ids this perfume is likely to carry (empty = clear). */
export function conflictsWith(pf, avoid) {
  if (!avoid?.length) return [];
  const has = allergensOf(pf);
  return avoid.filter((id) => has.includes(id));
}

/** True when the perfume carries none of the avoided allergens. */
export function isSafeFor(pf, avoid) {
  return conflictsWith(pf, avoid).length === 0;
}

/** Ids actually present in a set of perfumes, commonest first — so the UI
 *  can offer the allergens that exist here rather than all 25. */
export function allergensPresentIn(perfumes) {
  const count = new Map();
  for (const pf of perfumes) {
    for (const id of allergensOf(pf)) count.set(id, (count.get(id) ?? 0) + 1);
  }
  return [...count.entries()].sort((a, b) => b[1] - a[1]);
}
