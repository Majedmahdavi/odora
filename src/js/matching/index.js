import { buildProfile } from "./profile.js";
import { localMatcher, cosine } from "./localMatcher.js";
import { scentMatrixMatcher } from "./scentMatrixMatcher.js";
import { aiMatcher } from "./aiMatcher.js";
import { PERFUMES } from "../data/perfumes.js";
import { loadPicks, loadedLibrary } from "../data/library.js";
import { loadAllergenMap, isSafeFor } from "../data/allergens.js";
import { getState } from "../state/store.js";
import { matchRobo } from "./roboMatcher.js";

/**
 * Matching facade (strategy pattern).
 * The rest of the app only ever calls recommend(); swapping engines is a
 * one-liner: setMatcher("scentmatrix") / setMatcher("local").
 */

const MATCHERS = { local: localMatcher, scentmatrix: scentMatrixMatcher, ai: aiMatcher };
let activeId = "local";

export function setMatcher(id) {
  if (MATCHERS[id]) activeId = id;
  return activeId;
}

export function getMatcherId() {
  return activeId;
}

/**
 * Build the user profile and return ranked recommendations.
 * @param {object} state  app state ({ gender, answers })
 * @param {object} [opts] { limit = 5, perfumes = PERFUMES }
 * @returns {Promise<{ profile, matcherId, top, all }>}
 */
export async function recommend(state, { limit = 5, perfumes = null, tempC = null } = {}) {
  const profile = buildProfile(state);
  if (tempC != null) profile.tempC = tempC; // real weather overrides the season bridge
  // The curated 100 plus the library perfumes that earned a place in the
  // recommendation pool (rating ≥ 7.0 / ≥ 50 votes). If the library cannot
  // be fetched we simply recommend from the curated set, as before.
  let pool = perfumes ?? PERFUMES.concat(await loadPicks());

  // An allergen the visitor told us to avoid is a hard exclusion, not a
  // ranking penalty: a perfume that would make someone react should never be
  // offered, however well it scores. This mirrors ROBO's `GeneticConstraint`,
  // which treats safety as a constraint on the feasible set rather than a
  // term in the objective. If the map cannot load, nothing is excluded.
  const avoid = getState().avoidAllergens ?? [];
  let excludedByAllergen = 0;
  if (avoid.length) {
    await loadAllergenMap();
    const safe = pool.filter((p) => isSafeFor(p, avoid));
    excludedByAllergen = pool.length - safe.length;
    // An empty eligible set remains empty when every perfume is excluded.
    pool = safe;
  }

  const matcher = MATCHERS[activeId];
  const output = activeId === "scentmatrix"
    ? await matchRobo(profile, pool)
    : { results: await matcher.match(profile, pool), matcherId: matcher.id };
  const results = output.results;
  return {
    profile,
    matcherId: output.matcherId,
    roboStatus: output.status,
    top: results.slice(0, limit),
    all: results,
    excludedByAllergen, // 0 unless an allergen filter actually removed something
  };
}

/**
 * Perfumes most similar to a given one (same gender, by note profile).
 * Used by the "similar perfumes" strip on the detail page.
 */
export function similarTo(pf, limit = 4) {
  return PERFUMES.concat(loadedLibrary())
    .filter((p) => p.id !== pf.id && p.gender === pf.gender)
    .map((p) => ({ perfume: p, score: cosine(pf.families, p.families) }))
    .sort((a, b) => b.score - a.score)
    .slice(0, limit);
}
