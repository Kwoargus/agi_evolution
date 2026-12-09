# ARCHITECTURE_AUDIT.md — Section 7. Consolidation

> This section aggregates all findings from Sections 1–6 into a complete inventory,
> ranked by severity, mapped to subsystems, and translated into a worklist for Stage 2.

## 7.1. Findings inventory (total)

| Section | Finding ID | File:line | Summary |
|---------|-----------|-----------|---------|
| 1 | 1.2 | `core/bot_with_thinking.py:29` | `IntuitionBot.__init__` never reads/awaits `result.new_model` (dead write). |
| 1 | 1.3 | `core/bot_with_thinking.py:69` | Calls `db.load_individual_graph()` which does not exist (guarded by try/except). |
| 1 | 1.4 | `core/individual.py:83` | `MetaModel`/`ConsciousnessDB` instantiated twice (first write overwritten at :87). |
| 6 | 6.6 | `core/emotions/emotion_base.py:38-73,94-120` | `EmotionalResponse` defined twice; second overrides first and loses `id/source/context/to_dict()`. |
| 6 | 6.7 | `consciousness_db.py` / `knowledge_db.py` | `mental_models` operated on by two namespaces, two model classes (`MetaModel` vs `MentalModel`). |
| 6 | 6.7 | `db/emotion_db.py` | `save_emotion` free function vs `EmotionDB.save_emotion` compete on same PK. |
| 6 | 6.7 | `core/emotions/emotion_graph_db.py` | `load_full_graph()` builds the emotion graph in fragments. |
| 5 | 5.5 | `models/instinct_gan.py:247,256` | `InstinctGAN.generation_count` undefined → `AttributeError` in `get_training_stats()`. |
| 5 | 5.6 | `models/instinct_gan.py:285` | Typo key `'generator_stateg_dict'` breaks save/load symmetry. |
| 5 | 5.7 | `core/instinct_evolution.py:62,539,877,986` | `InstinctEvolutionEngine`/`InstinctEvaluator` duplicated; Python uses last definition, others are dead/shadow. |
| 5 | 5.8 | `core/evolution.py:91-103,460-468` | `self.instinct_gan` constructed but never trained in main loop; `evolve()` called every 5 generations. |
| 5 | 5.9 | `models/gan.py:398-413` | GAN pattern quality = discriminator probability, decoupled from bot fitness. |
| 5 | 5.10 | `models/gan.py:366` / `core/evolution.py:274` | Acceptance threshold lowered to `>= 0.01` (was 0.2). |
| 6 | 6.6 | `db/connector.py:73` | `save_generation` present but `save_to_db=False` by default in main loop. |
| 6 | 6.2 | `core/evolution.py:337` | `save_genome()` never called in main flow; genomes evolve in memory, not persisted. |
| 1 | 3.1.3 | `core/evolution.py:157` | `InstinctGAN` import-only, not in main path. |

## 7.2. Severity classification

| Severity | Count | IDs |
|----------|-------|-----|
| CRITICAL | 1 | 6.6 (emotional_response loses required fields) |
| HIGH | 4 | 5.5, 5.6, 5.7, 6.7 (PK competition) |
| MEDIUM | 5 | 5.8, 5.9, 5.10, 1.3, 6.7 (double save_emotion graph) |
| LOW | 6 | 1.2, 5.8 (instinct_gan dead), 6.6 (connector), 6.2, 1.4 |

## 7.3. Critical & high priority list

1. **6.6** — `emotional_response` definition conflict (`emotion_base.py`). The winning second definition drops `id`, `source`, `context`, `to_dict()`. Verify which the runner actually uses; restore missing fields if the second definition is the live one.
2. **5.5** — `InstinctGAN.generation_count` undefined → `AttributeError` on `get_training_stats()`. Initialize/validate before first call.
3. **5.6** — `generator_stateg_dict` typo in `save_models` breaks load/save symmetry of InstinctGAN.
4. **5.7** — duplicate `InstinctEvolutionEngine`/`InstinctEvaluator`; keep one canonical definition, delete the shadow definitions.
5. **6.7** — two namespaces (`con_` vs `know_`) and two model classes operate on `mental_models`; verify no PK/data conflict on write; align on a single model class.

## 7.4. MEDIUM priority

1. **5.8** — `instinct_gan` never `.train()`-ed in main loop; `evolve()` every 5 generations. Confirm whether this is intended.
2. **5.9** — Pattern quality = discriminator output, decoupled from bot fitness. Add fitness feedback if GAN is meant to optimize behavior.
3. **5.10** — `>= 0.01` threshold may accept too many patterns; consider reverting to `0.2` or making it configurable.
4. **1.3** — `db.load_individual_graph()` non-existent call; guarded by try/except but graph data may not load.
5. **6.7** — fragmentary emotion graph construction (`load_full_graph()`).

## 7.5. LOW priority

- **1.2 dead write** (`result.new_model` unused) — dead write, no runtime impact.
- **1.4 double init** (`MetaModel`/`ConsciousnessDB`) — first assignment overwritten, harmless.
- **6.2** — `save_to_db=False` default; genomes not persisted. Confirm whether in-memory evolution is acceptable.
- **6.6 connector** — `save_generation` exists but gating param off by default.

## 7.6. Recommendations

1. Fix CRITICAL/HIGH items (6.6, 5.5, 5.6, 5.7, 6.7 PK) before proceeding to new development.
2. Resolve section 6 model-class unification: pick one canonical class for `mental_models`.
3. Introduce a single, canonical `save_emotion` path; keep duplicate detection in CI.
4. Make GAN threshold and `save_to_db` explicit configuration rather than relying on current defaults.
5. Add static lint/CI rules to catch duplicate definitions and undefined-field usage.
6. Verify `InstinctGAN` training cadence against intended architecture before relying on it.

## 7.7. Limitations

- Static analysis only; no programs executed, no `text_units.parquet` load. Section 6 `emotional_response` conflict is the only finding with confirmed runtime impact. Other items are statically inferred and should be verified by targeted test runs.

---

# ARCHITECTURE_AUDIT.md — Section 8. Recommendations for Stage 2

> Post-udit direction: prioritize the verified CRITICAL/HIGH items, then address structural
> consistency before expanding new features.

## 8.1. Priority sequence

1. **6.6** — Emotional model field reconciliation.
2. **5.5, 5.6** — InstinctGAN save/validate fixes.
3. **5.7** — Remove shadow class definitions; keep canonical copy.
4. **6.7** — Unify model class + PK policy for `mental_models`.
5. **6.7** — Reconcile dual `save_emotion`; pick single path.
6. **5.9** — Add GAN↔fitness feedback loop (if behavior optimization required).
7. **1.3** — Add missing `load_individual_graph` OR remove the call.
8. **6.6, 6.2** — Document default persistence behavior; make `save_to_db` explicit in `run.py`/`core/run_evolution.py`.

## 8.2. Structural improvements

- Introduce CI lint for duplicate class definitions (`ruff`/`flake8` D rules + dead-code detection).
- Add a schema/model registry so `meta_model.py` and `knowledge_db` share a single `MentalModel` source of truth.
- Add contract tests for GAN save/load symmetry (InstinctGAN + GAN).
- Add tests asserting `EmotionalResponse` carries `id/source/context/to_dict()` regardless of which definition wins.

## 8.3. Verification plan

- Unit tests for each CRITICAL/HIGH fix.
- Integration smoke run of main evolution loop with `save_to_db=True` and `True` emotion path.
- Verify no `AttributeError` in `get_training_stats()`.
- Verify metadata load path (`load_individual_graph`) after 1.3 fix.

## 8.4. Risk register (post-fix target)

| Risk | Current | After 8.1 |
|------|---------|-----------|
| `emotional_response` broken fields | CRITICAL | Resolved |
| InstinctGAN save/load | HIGH | Resolved |
| Duplicate classes | HIGH | Resolved |
| PK competition on mental_models | HIGH | Resolved |
| GAN↔fitness decoupling | MEDIUM | Assessed |
| Fragmentary emotion graph | MEDIUM | Assessed |
