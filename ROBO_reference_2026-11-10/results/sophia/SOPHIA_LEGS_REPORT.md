# SOPHIA Legs Report — Scent-Matrix Synthesis Open Issues
**Operator:** Agent A · **Date:** 2026-11-08/09 · **Total wall time:** ≈ 70 min (23:58 → 01:08 local)
**Worktree:** `E:\New folder (10)\lab\exp\arm_5_fleet_adversarial` (frozen @ a6bb211, uncommitted overlay untouched — verified at end). **Bus:** `bus_arm5`.
**Companion file:** `E:\ROBO\results\sophia\LEG_LOG.md` (per-leg commands, durations, exit statuses).

---

## 1. Per-leg summary

| Leg | What | Result | Cost |
|---|---|---|---|
| 0 | Provisioning + remote-access check: junctions (4/4 OK), Python 3.11.9, `probe-keys`, pool sync to t1/t2/a1/a1 + sm instances, `lit_gate` selfcheck, websearch test | All channels live. LLM pool: opus (deep) + glm/qwen_backup/glm_zhipu (broad) LIVE; opus_backup (403), glm_glmbak (400) dead. lit_gate: arxiv/openalex/crossref=true, zbmath=false (permanent), semanticscholar=false (rate-limit). websearch: Wikipedia+arXiv OK | free |
| 1 | Knowledge provisioning: NEW `lab\sophia\data\scent_matrix\` with `01_ARCHITECTURE.md`, `02_OPEN_ISSUES.md` (plain copies) + authored `ISSUES_BRIEF.md` (English distillation: 14 issues = all 9 critical + 5 high, each with progress-definition + lane tag math/literature/data) | Visible via junction from worktree and every instance (verified) | free |
| 2 | No-LLM smoke `_arm5_fleet.py --pairs 1 --cycles 1 --no-llm --stagger 2` | rc=0 both neurons (t1 43.7 s, a1 44.7 s), consolidation pull ran, FLEET.md written → plumbing intact | free |
| 3 | LLM legs on dedicated pair **sm_t1 (thesis) / sm_a1 (antithesis)** created via documented `create` + steered via documented `--direct` injections; 3 bounded legs (8 min each, `--goals --shared-rate 8 --search --tool-forge`) | A: rc=0, 1 cycle, 1 lemma pushed. B: rc=0, 2 cycles, 1 lemma pulled/1 pushed. C: rc=0, 6 warm cycles, 0 pushed. LLM degradation late in C (circuit breaker) → stopped LLM legs per guide §13 | ~34 min run wall |
| 4 | `harvest --consumer trunk` + `report` | **banked=2** kernel-verified lemmas (store 486→488); report clean; no leftover processes | consolidation only |

## 2. Per-issue progress table

Honest status: **no open issue received a completed mathematical/literature artifact from the LLM legs.** The infrastructure, knowledge feed, and steering all work; output volume was the binding constraint (see §5).

| Issue | What Sophia did/produced | Artifact |
|---|---|---|
| ALL (44) | Knowledge provisioned: full docs + English priority brief visible to every instance through the shared `data` junction | `E:\New folder (10)\lab\sophia\data\scent_matrix\{01_ARCHITECTURE.md, 02_OPEN_ISSUES.md, ISSUES_BRIEF.md}` |
| RY-1, RY-17, ML-1, RY-5 (thesis focus) | USER-DIRECTION injected (dir:7adf7fc1) with the four issue statements + suggested lit queries embedded; verified as the ATTEND seed of sm_t1 cycle 1 and in goal-space seeds of cycles 2,4,6 | `instances\sm_t1\campaign\directions.json`, `instances\sm_t1\results\attention_log.jsonl` (last-run rows) |
| Antithesis targets (same four) | USER-DIRECTION dir:c200a36a injected; seeded sm_a1 cycle 1 (verified in `system_state.cycle_focus`) | `instances\sm_a1\campaign\directions.json`, `instances\sm_a1\results\system_state.json` |
| Cross-cutting (file access) | sm_a1's wall explicitly generated a NEEDS_CONCEPT idea: *"access to the claims in data/scent_matrix/ISSUES_BRIEF.md, so it can be checked whether each lower bound depends on Q or only on B"* — Sophia noticed the material but its programs cannot read data files wholesale | `instances\sm_a1\results\idea_library.jsonl` idea id 960 |
| (math machinery, not issue-specific) | 2 Lean-verified theorems produced by thread/tool-forge stages and **banked into the trunk store** via kernel-verifying harvest: `1412b281b7cb6ea1` (sm_t1 refutation theorem), `9d39345ba304…` (sm_a1 PROVEN theorem). Both are number-theory (RH/ES lane), not scent-matrix | trunk `verified_lemmas\store.jsonl` (486→488) |

## 3. Harvest results

- Lemmas banked: **2** (kernel-verified, deduped; store_before 486 → store_after 488).
- Literature verdicts: **0** (`LIT:no-new-claims` — lit_gate fired at cycles 3/6 of leg C but no new novelty claims existed to judge; offline-safe design held).
- Anomalies spawned / goals from anomalies (sm pair): **none**. Verdicts/certifications (sm pair): **all 0** — the sm instances run base-commit code (a6bb211); the arm5 claim→challenge→verdict certification loop is overlay-only and `neurons.py create` does not copy the overlay (harness-only, fixed t/a names). No 429 storms during legs A/B; circuit-breaker llm-fail appeared late in leg C (wall/prove/xdom/forge) from three consecutive legs on one key pool.

## 4. Remote-capability assessment (what worked / what is missing)

**Worked:**
- `lit_gate` (OpenAlex + Crossref + arXiv; quorum OK) — Sophia's real remote literature channel, zbMATH permanently blind as documented, Semantic Scholar rate-limited.
- `websearch` (Wikipedia + arXiv direct HTTP, keyless) — verified live.
- LLM slots: opus (deep) + 3 broad slots live at probe; deep served PROVE/WALL/XDOM for ~2 legs; `_DeepWithFallback` kept the run alive after degradation.
- Bus protocol (HMAC), goals layer (`--direct` injection reached ATTEND reliably), sandbox/engine/threads, WSL Lean kernel verification, harvest with kernel re-verification. All documented commands behaved as the guide describes.

**Missing / weak:**
1. **No generic file-read tool** — provisioned `data/scent_matrix/*.md` is visible on disk but programs cannot ingest it wholesale (only the goal/direction text, which is why the brief's digest had to be embedded inline).
2. **Custom goal discarded for rh-thesis neurons** — `launcher.create` overwrites `--goal` with the RH lane text; only the antithesis role preserves it. Workaround (`--direct`) works but ATTEND then alternates operator/neuron seeds (~half the cycles run the RH lane).
3. **No overlay for custom-named instances** — `create`-provisioned pairs lack arm5 adversarial certification (no claims/challenges/verdicts possible); the harness that applies the overlay only knows fixed t1..tN/a1..aN names.
4. **Deep-slot rate ceiling** — three consecutive 8-min legs tripped the circuit breaker by leg C; per-key `--shared-rate 8` was not enough for back-to-back legs.
5. `web_explore` is LLM-gated: with deep slots cooling down it returns `llm-down` without using the (working) keyless search channels.

## 5. Why scent-matrix output was thin, and what would change it

1. **Cycle granularity vs budget:** a cold cycle costs 7–9 min; the whole pair produced only 9 cycles within a 60–120 min mission. Warm cycles (30–230 s) only appeared in leg C.
2. **Substrate bias:** engine/moves/wall stages draw from the RH/ES domain-pack corpus; the scent-matrix direction competes with the neuron's built-in lane for ATTEND seeds and LLM budget.
3. **No file ingestion** (see above) — the four issue statements reached the LLM only through the direction digest.

**Concrete recommendations (in order):**
1. Run the next session as ONE warm 45–60 min leg per neuron with ≥20 min gaps (avoids the breaker), and re-inject per-issue `--direct` texts between legs so every ATTEND alternation sees issue content.
2. Lab-owner code fixes (not doable under my no-code-change constraints): honor `--goal` for rh-thesis in `create`; add overlay copy (or a `neurons.py overlay <id>` op) for custom-named pairs; add a sandboxed file-read tool for provisioned `data/` material; let `web_explore` fall back to broad slots when deep is cooling.
3. For literature legs (DA-2/DA-3): `web_explore` enqueues are the right tool but must run while deep slots are fresh; lit_gate only adjudicates novelty claims, it is not an open-ended query engine.
4. Keep `ISSUES_BRIEF.md` as the single steering digest and extend it with per-issue `--direct`-sized texts (≤1200 chars each) so injections can be issue-specific.

## 6. Rule compliance (self-audit)

- No code file under the lab modified (end-state `git status` overlay list identical to start; only data provisioning + instance dirs created by documented commands). HEAD stayed `a6bb211`.
- Secrets/pool contents never printed (existence checks + `probe-keys` output only).
- No `rm -rf` on junctions; nothing removed at all. No `clean` on existing instances. No pytest during runs.
- `--bus` always before subcommand; `run` never given `--neuron-cycles`; every ≥8-min command run in background with polling.
- All processes finished before this report (wmic sweep: none).
