# Archetype experiments in the executable micro-system (local_harness)

## Experiment 1, Structure (tier 1, exact)

| Condition | Executable reached | Model reached | Exact |
|---|---|---|---|
| S1_flat | 24 | 24 | True |
| S2_segmented | 8 | 8 | True |
| S3_isolated_critical | 16 | 16 | True |
| S4_redundant_channel | 16 | 16 | True |

All exact: True; Structure signature in executable world: True

## Experiment 2, Time (tier 1, exact; fixed policy on in both conditions)

| Condition | Before obs (exec) | Before obs (model) | Ever reached (exec) | Ever reached (model) | First obs (exec/model) | Exact |
|---|---|---|---|---|---|---|
| T1_immediate | 1.00 | 1.00 | 1.00 | 1.00 | 5/5 | True |
| T2_staged | 0.10 | 0.10 | 0.10 | 0.10 | 5/5 | True |

All exact: True; Time signature in executable world: True; with policy: True

## Experiment 3, Adaptation (tier 2, ordinal; 10 paired seeds)

| Condition | Mean extent (exec) | Mean extent (model) | Clean at horizon (exec) | Clean at horizon (model) | Resets (exec) |
|---|---|---|---|---|---|
| open_loop | 1.000 | 1.000 | 0% | 0% | 0.0 |
| closed_remediate_only | 0.387 | 0.567 | 0% | 0% | 44.3 |
| closed_loop | 0.000 | 0.000 | 100% | 100% | 7.9 |

Executable: median paired diff (open - closed) 1.000, closed lower in 100% of seeds; remediation-only median paired diff 0.633.
Model: median paired diff 1.000, closed lower in 100% of seeds.
Adaptation signature: executable True, model True. Remediation alone lowers the snapshot in both worlds but never reaches a clean estate; the closed loop reaches one in every seed in both worlds.
