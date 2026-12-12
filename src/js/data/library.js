/**
 * The big library (ROBO Stage 3)
 * ------------------------------
 * 2,821 real perfumes imported from the Parfumo/ROBO dataset by
 * `tools/import_library.py`. They live in two JSON files so the app never
 * downloads more than it needs:
 *
 *   library-picks.json   the ones good enough to be RECOMMENDED
 *                        (rating ≥ 7.0 from ≥ 50 votes) — loaded by the
 *                        results page and the "similar perfumes" strip.
 *   library-rest.json    everything else — catalogue-only, loaded just by
 *                        گنجینه when the visitor asks for the big library.
 *
 * Nothing here is loaded on boot: the home page, the quiz and the curated
 * 100 perfumes stay exactly as fast as before.
 *
 * Every record has the same shape as a `perfumes.js` record, plus:
 *   descEn    English description (perfumes.js keeps English in perfumesEn.js)
 *   src       always "robo" — lets the UI badge it and the matcher weigh it
 *   year, rating, votes, conc, perfumer   when the source stated them
 */

const PICKS_URL = new URL("./library-picks.json", import.meta.url);
const REST_URL = new URL("./library-rest.json", import.meta.url);

/** id → record, for every record pulled in so far. */
const REGISTRY = new Map();

let picks = null;
let rest = null;
let picksPromise = null;
let restPromise = null;

function register(list) {
  list.forEach((p) => REGISTRY.set(p.id, p));
  return list;
}

async function fetchJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`library: ${res.status} ${url}`);
  return res.json();
}

/** The recommendable slice. Safe to call repeatedly — fetched once. */
export function loadPicks() {
  if (picks) return Promise.resolve(picks);
  if (!picksPromise) {
    picksPromise = fetchJson(PICKS_URL)
      .then((list) => (picks = register(list)))
      .catch((err) => {
        console.warn("library picks unavailable:", err.message);
        picksPromise = null; // let a later call retry
        return [];
      });
  }
  return picksPromise;
}

/** The catalogue-only slice (the heavy one). */
export function loadRest() {
  if (rest) return Promise.resolve(rest);
  if (!restPromise) {
    restPromise = fetchJson(REST_URL)
      .then((list) => (rest = register(list)))
      .catch((err) => {
        console.warn("library rest unavailable:", err.message);
        restPromise = null;
        return [];
      });
  }
  return restPromise;
}

/** Both slices, for گنجینه. */
export async function loadLibrary() {
  const [a, b] = await Promise.all([loadPicks(), loadRest()]);
  return a.concat(b);
}

/** Synchronous lookup — only finds what has already been loaded. */
export function getLibraryById(id) {
  return REGISTRY.get(id) ?? null;
}

/**
 * Lookup that is allowed to go to the network: used by the detail page when
 * a visitor opens a library perfume link directly (or after a reload).
 */
export async function findLibraryById(id) {
  if (REGISTRY.has(id)) return REGISTRY.get(id);
  await loadPicks();
  if (REGISTRY.has(id)) return REGISTRY.get(id);
  await loadRest();
  return REGISTRY.get(id) ?? null;
}

/** Whatever is in memory right now (used by `similarTo`). */
export function loadedLibrary() {
  return [...REGISTRY.values()];
}
