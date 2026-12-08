## Experiment 1, Structure (M_STA, deterministic)

| Condition | Nodes reached (of 24) |
|---|---|
| S1_flat | 24 |
| S2_segmented | 8 |
| S3_isolated_critical | 16 |
| S4_redundant_channel | 16 |

Signature (reached set differs, S1 vs S2): True

## Experiment 2, Time (M_STA, deterministic, latency 2)

| Condition | Fraction reached before first observation | Fraction ever reached (fixed policy on in both) | First observation step |
|---|---|---|---|
| T1_immediate | 1.00 | 1.00 | 5 |
| T2_staged | 0.10 | 0.10 | 5 |

Temporal ablation (T2, interval sweep):

| Interval | Fraction before observation | Fraction ever reached |
|---|---|---|
| 0 | 1.00 | 1.00 |
| 1 | 1.00 | 1.00 |
| 2 | 1.00 | 1.00 |
| 3 | 1.00 | 1.00 |
| 4 | 0.10 | 0.10 |
| 6 | 0.10 | 0.10 |
| 8 | 0.10 | 0.10 |

Signature (T2 < T1, before observation): True; with the fixed policy on in both conditions, ever reached T1=1.00 vs T2=0.10: True

## Experiment 3, Adaptation (M_STA, stochastic, 30 paired seeds)

| Condition | Mean final extent | Ever reached | Clean at horizon | Mean remediations | Mean revocations |
|---|---|---|---|---|---|
| open_loop | 1.000 | 1.000 | 0% | 0.0 | 0.0 |
| closed_remediate_only | 0.576 | 0.993 | 0% | 63.4 | 0.0 |
| closed_loop | 0.000 | 0.569 | 100% | 9.0 | 1.0 |

Median paired difference (open - closed, revoke trust): 1.000; closed lower in 100% of seeds. Signature: True
Median paired difference (open - closed, remediation only): 0.467 (secondary: state restoration alone under a persistent trusted source)

## Ablation matrix: signature present?

| Model | Structure | Time | Adaptation |
|---|---|---|---|
| M_STA | True | True | True |
| M_ST | True | True | False |
| M_SA | True | False | True |
| M_S | True | False | False |
| M_TA | False | False | False |

H4 (all three signatures present under M_STA): True
H5 (each dimension's removal loses its signature: TA/Structure, SA/Time, ST/Adaptation): True
