import { scentMatrixMatcher } from "./scentMatrixMatcher.js";
import { tempFromSeason } from "./notePhysics.js";
import { ROBO_FIELDS, isRoboComplete } from "../quiz/roboProfile.js";

export async function matchRobo(profile, perfumes) {
  const baseline = scentMatrixMatcher.match(profile, perfumes);
  if (!isRoboComplete(profile.robo) || !baseline.length) {
    return { results: baseline, status: "legacy", matcherId: "scentmatrix" };
  }
  const answers = Object.fromEntries(ROBO_FIELDS
    .filter((field) => profile.robo[field.id])
    .map((field) => [field.id, profile.robo[field.id]]));
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch("/__robo/recommend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      body: JSON.stringify({
        answers, gender: profile.gender, ids: baseline.map((item) => item.perfume.id),
        tempC: profile.tempC ?? tempFromSeason(profile.season),
        hours: profile.robo.hours ?? 2, avoid: profile.robo.avoid ?? [],
      }),
    });
    if (!response.ok) throw new Error("ROBO unavailable");
    const payload = await response.json();
    const scores = new Map(payload.matches.map((item) => [item.id, item]));
    if (baseline.some((item) => !Number.isFinite(scores.get(item.perfume.id)?.similarity))) {
      throw new Error("Incomplete ROBO catalog response");
    }
    // Experimental blend retains explicit scent preferences and practical fit.
    const results = baseline.map((item) => {
      const robo = scores.get(item.perfume.id);
      const score = Math.max(0, Math.min(1, 0.65 * item.score + 0.35 * robo.similarity));
      return { ...item, score, percent: Math.round(score * 100),
        breakdown: { ...item.breakdown, robo: robo.similarity, rawRoboScore: robo.rawScore } };
    }).sort((a, b) => b.score - a.score);
    return { results, status: "active", matcherId: "robo" };
  } catch {
    return { results: baseline, status: "fallback", matcherId: "scentmatrix" };
  } finally {
    clearTimeout(timeout);
  }
}
