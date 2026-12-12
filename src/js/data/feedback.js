/**
 * Recommendation feedback — ROBO dataset DS-F2, the one blocker Odora can lift
 * ---------------------------------------------------------------------------
 * ROBO's `chain.calibrate()` is written and tested and has never once run,
 * because the satisfaction table it reads has zero rows. Four other items sit
 * behind it: the coupling coefficients α and β, the temperature slopes k, the
 * subsystem weights w₁–w₃, and the cold-start claim nobody has validated.
 * None of them open by writing more code. They open when real people start
 * saying whether a recommendation was any good.
 *
 * This module collects that. It is deliberately small and deliberately
 * durable:
 *
 *   - every rating is kept locally first, so nothing is lost offline or when
 *     the visitor has no account;
 *   - the queue drains to the server when a signed-in visitor is online, the
 *     same way `syncFavorites()` works, and silently retries later if not;
 *   - the endpoint does not exist on the server yet. That is expected. The
 *     handler is written out in `tools/api_feedback_patch.py`, ready to drop
 *     into /opt/odora-api/api.py. Until it is deployed the queue simply keeps
 *     filling, and nothing in the UI breaks.
 *
 * WHAT GETS RECORDED, AND WHY EACH FIELD
 *   perfumeId, rank, score   which suggestion, where it placed, what we scored
 *   verdict                  up | down — the actual signal
 *   tempC                    ROBO's DQ-1 warns the synergy parameter s is
 *                            unidentifiable from cold-only data, so the
 *                            temperature at the time of the rating has to be
 *                            stored or the calibration can never run
 *   season, occasion, strength, families
 *                            the context the score was computed under
 *   matcherId                which engine produced it, so an A/B arm is
 *                            distinguishable later (ROBO PD-4)
 *
 * No name, no email, no account id: the token authenticates the request, the
 * row does not need to identify anybody for calibration to work.
 */

import { getState, setState } from "../state/store.js";

const ENDPOINT = "/api/feedback";
const MAX_QUEUE = 200; // a local queue is a buffer, not an archive

/** Record a verdict on one recommendation. Returns the stored row. */
export function rateRecommendation(item, verdict, extra = {}) {
  const st = getState();
  const pf = item.perfume ?? item;
  const row = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    at: new Date().toISOString(),
    perfumeId: pf.id,
    verdict: verdict === "up" ? "up" : "down",
    rank: extra.rank ?? null,
    score: item.score ?? null,
    matcherId: extra.matcherId ?? null,
    tempC: st.weatherTempC ?? null, // null = ranked from the season, not live weather
    season: pf.season ?? null,
    strength: pf.strength ?? null,
    occasion: pf.occasion ?? null,
    families: pf.families ?? null,
    gender: st.gender ?? null,
    src: pf.src ?? "curated",
  };

  const queue = [...(st.feedbackQueue ?? []), row].slice(-MAX_QUEUE);
  const rated = { ...(st.feedbackGiven ?? {}), [pf.id]: row.verdict };
  setState({ feedbackQueue: queue, feedbackGiven: rated });
  flushFeedback();
  return row;
}

/** The verdict already given for a perfume, or null. */
export function verdictFor(perfumeId) {
  return getState().feedbackGiven?.[perfumeId] ?? null;
}

/**
 * Try to hand the queue to the server. Needs a signed-in visitor, because the
 * API authenticates by bearer token. Anything that fails stays queued.
 */
export function flushFeedback() {
  const st = getState();
  const queue = st.feedbackQueue ?? [];
  if (!queue.length || !st.user?.token) return Promise.resolve(false);

  return fetch(ENDPOINT, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${st.user.token}`,
    },
    body: JSON.stringify({ events: queue }),
  })
    .then((res) => {
      if (!res.ok) throw new Error(String(res.status));
      // only clear what we actually sent — a rating added meanwhile survives
      const sent = new Set(queue.map((r) => r.id));
      const left = (getState().feedbackQueue ?? []).filter((r) => !sent.has(r.id));
      setState({ feedbackQueue: left });
      return true;
    })
    .catch(() => false); // endpoint absent or offline — keep the queue
}

/** How many ratings are waiting. ROBO wants ≥100 events before calibrating. */
export function pendingFeedback() {
  return (getState().feedbackQueue ?? []).length;
}
