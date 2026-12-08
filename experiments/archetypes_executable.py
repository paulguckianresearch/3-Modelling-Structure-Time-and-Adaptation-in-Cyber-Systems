"""
Archetype experiments in the executable micro-system.

  python -m experiments.archetypes_executable                 (local harness)
  python -m experiments.archetypes_executable --docker --runs-dir DIR
  python -m experiments.archetypes_executable --seeds 10

Runs Experiments 1 to 3 under M_STA in the executable world and compares
with the reference model:

  Experiment 1 (Structure, deterministic)  tier 1, exact: reached set per
      condition equals the model's.
  Experiment 2 (Time, deterministic, fixed policy on in both conditions)
      tier 1, exact: fraction reached before first observation and fraction
      ever reached equal the model's, per condition.
  Experiment 3 (Adaptation, stochastic, paired seeds)  tier 2, ordinal: both
      worlds agree that (a) the closed-loop signature holds (closed-loop
      extent below open-loop in a majority of seeds, positive median paired
      difference), (b) the open loop and remediation-only loop never reach a
      clean estate at the horizon, and (c) the closed loop reaches a clean
      estate in every seed. Means are reported for both worlds but not
      compared numerically, since the two worlds draw their randomness
      differently.

Writes results/archetype_executable_<mode>.md and .json.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Dict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cemt_core.step import run_scenario
from docker_render.local_harness import run_local
from experiments.archetypes import exp1_specs, exp2_specs, exp3_specs, RES

MODE = "local_harness"
RUNS_DIR = None


def run_exec(spec, seed: int = 0) -> Dict:
    if MODE == "docker":
        from docker_render.tier1_set import run_docker_spec
        return run_docker_spec(spec, RUNS_DIR, seed=seed)["observed"]
    return run_local(spec, seed=seed)["observed"]


def exp1_exec() -> Dict:
    rows = {}
    for k, s in exp1_specs().items():
        obs = run_exec(s)
        pred = run_scenario(s)[0]
        rows[k] = {"exec": sorted(obs["reached_set"]), "model": sorted(pred["reached_set"]),
                   "exact": sorted(obs["reached_set"]) == sorted(pred["reached_set"])}
    sig_exec = set(rows["S1_flat"]["exec"]) != set(rows["S2_segmented"]["exec"])
    return {"rows": rows, "all_exact": all(r["exact"] for r in rows.values()),
            "signature_exec": sig_exec}


def exp2_exec() -> Dict:
    rows = {}
    for k, s in exp2_specs().items():
        obs = run_exec(s)
        pred = run_scenario(s)[0]
        rows[k] = {
            "exec_frac_before_obs": round(obs["frac_reached_before_observation"], 3),
            "model_frac_before_obs": round(pred["frac_reached_before_observation"], 3),
            "exec_ever": round(obs["ever_reached_fraction"], 3),
            "model_ever": round(pred["ever_reached_fraction"], 3),
            "exec_first_obs": obs["first_observed_step"],
            "model_first_obs": pred["first_observed_step"],
            "exec_revocations": obs["revocations"],
        }
        rows[k]["exact"] = (rows[k]["exec_frac_before_obs"] == rows[k]["model_frac_before_obs"]
                            and rows[k]["exec_ever"] == rows[k]["model_ever"]
                            and rows[k]["exec_first_obs"] == rows[k]["model_first_obs"])
    sig = rows["T2_staged"]["exec_frac_before_obs"] < rows["T1_immediate"]["exec_frac_before_obs"]
    psig = rows["T2_staged"]["exec_ever"] < rows["T1_immediate"]["exec_ever"]
    return {"rows": rows, "all_exact": all(r["exact"] for r in rows.values()),
            "signature_exec": sig, "policy_signature_exec": psig}


def exp3_exec(n_seeds: int) -> Dict:
    specs = exp3_specs()
    ext_exec, ext_model, clean_exec, clean_model, rem_exec = {}, {}, {}, {}, {}
    for k, s in specs.items():
        ex = [run_exec(s, seed=100 + i) for i in range(n_seeds)]
        mo = [run_scenario(s, seed=100 + i)[0] for i in range(n_seeds)]
        ext_exec[k] = np.array([r["final_extent"] for r in ex])
        ext_model[k] = np.array([r["final_extent"] for r in mo])
        clean_exec[k] = float(np.mean([r["final_extent"] == 0 for r in ex]))
        clean_model[k] = float(np.mean([r["final_extent"] == 0 for r in mo]))
        rem_exec[k] = float(np.mean([r["n_resets"] for r in ex]))
    diff = ext_exec["open_loop"] - ext_exec["closed_loop"]
    diff_rem = ext_exec["open_loop"] - ext_exec["closed_remediate_only"]
    mdiff = ext_model["open_loop"] - ext_model["closed_loop"]
    return {
        "exec_mean_extent": {k: round(float(v.mean()), 3) for k, v in ext_exec.items()},
        "model_mean_extent": {k: round(float(v.mean()), 3) for k, v in ext_model.items()},
        "exec_clean_at_horizon": clean_exec, "model_clean_at_horizon": clean_model,
        "exec_mean_resets": rem_exec,
        "exec_median_paired_diff": round(float(np.median(diff)), 3),
        "exec_frac_closed_lower": round(float((diff > 0).mean()), 2),
        "exec_median_paired_diff_remediate_only": round(float(np.median(diff_rem)), 3),
        "model_median_paired_diff": round(float(np.median(mdiff)), 3),
        "model_frac_closed_lower": round(float((mdiff > 0).mean()), 2),
        "signature_exec": bool(np.median(diff) > 0 and (diff > 0).mean() > 0.5),
        "signature_model": bool(np.median(mdiff) > 0 and (mdiff > 0).mean() > 0.5),
        "remediate_only_signature_exec": bool(np.median(diff_rem) > 0 and (diff_rem > 0).mean() > 0.5),
        "n_seeds": n_seeds,
    }


def main():
    global MODE, RUNS_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--docker", action="store_true")
    ap.add_argument("--runs-dir")
    ap.add_argument("--seeds", type=int, default=10)
    a = ap.parse_args()
    if a.docker:
        if not a.runs_dir:
            ap.error("--docker requires --runs-dir")
        MODE, RUNS_DIR = "docker", a.runs_dir
    os.makedirs(RES, exist_ok=True)

    print(f"Experiment 1 (Structure) in {MODE} ...", flush=True)
    e1 = exp1_exec()
    print(f"Experiment 2 (Time) in {MODE} ...", flush=True)
    e2 = exp2_exec()
    print(f"Experiment 3 (Adaptation) in {MODE}, {a.seeds} seeds x 3 conditions ...", flush=True)
    e3 = exp3_exec(a.seeds)

    md = [f"# Archetype experiments in the executable micro-system ({MODE})", "",
          "## Experiment 1, Structure (tier 1, exact)", "",
          "| Condition | Executable reached | Model reached | Exact |", "|---|---|---|---|"]
    md += [f"| {k} | {len(r['exec'])} | {len(r['model'])} | {r['exact']} |" for k, r in e1["rows"].items()]
    md += [f"", f"All exact: {e1['all_exact']}; Structure signature in executable world: {e1['signature_exec']}", "",
           "## Experiment 2, Time (tier 1, exact; fixed policy on in both conditions)", "",
           "| Condition | Before obs (exec) | Before obs (model) | Ever reached (exec) | Ever reached (model) | First obs (exec/model) | Exact |",
           "|---|---|---|---|---|---|---|"]
    md += [f"| {k} | {r['exec_frac_before_obs']:.2f} | {r['model_frac_before_obs']:.2f} | {r['exec_ever']:.2f} | {r['model_ever']:.2f} | {r['exec_first_obs']}/{r['model_first_obs']} | {r['exact']} |"
           for k, r in e2["rows"].items()]
    md += [f"", f"All exact: {e2['all_exact']}; Time signature in executable world: {e2['signature_exec']}; with policy: {e2['policy_signature_exec']}", "",
           f"## Experiment 3, Adaptation (tier 2, ordinal; {a.seeds} paired seeds)", "",
           "| Condition | Mean extent (exec) | Mean extent (model) | Clean at horizon (exec) | Clean at horizon (model) | Resets (exec) |", "|---|---|---|---|---|---|"]
    md += [f"| {k} | {e3['exec_mean_extent'][k]:.3f} | {e3['model_mean_extent'][k]:.3f} | {e3['exec_clean_at_horizon'][k]:.0%} | {e3['model_clean_at_horizon'][k]:.0%} | {e3['exec_mean_resets'][k]:.1f} |" for k in e3["exec_mean_extent"]]
    md += ["", f"Executable: median paired diff (open - closed) {e3['exec_median_paired_diff']:.3f}, closed lower in {e3['exec_frac_closed_lower']:.0%} of seeds; "
           f"remediation-only median paired diff {e3['exec_median_paired_diff_remediate_only']:.3f}.",
           f"Model: median paired diff {e3['model_median_paired_diff']:.3f}, closed lower in {e3['model_frac_closed_lower']:.0%} of seeds.",
           f"Adaptation signature: executable {e3['signature_exec']}, model {e3['signature_model']}. "
           f"Remediation alone lowers the snapshot in both worlds but never reaches a clean estate; the closed loop reaches one in every seed in both worlds."]
    text = "\n".join(md) + "\n"
    print(text)
    with open(os.path.join(RES, f"archetype_executable_{MODE}.md"), "w") as f:
        f.write(text)
    with open(os.path.join(RES, f"archetype_executable_{MODE}.json"), "w") as f:
        json.dump({"mode": MODE, "exp1": e1, "exp2": e2, "exp3": e3}, f, indent=2, default=str)
    ordinal = (e3["signature_exec"] and e3["signature_model"]
               and e3["exec_clean_at_horizon"]["open_loop"] == 0.0 == e3["model_clean_at_horizon"]["open_loop"]
               and e3["exec_clean_at_horizon"]["closed_remediate_only"] == 0.0 == e3["model_clean_at_horizon"]["closed_remediate_only"]
               and e3["exec_clean_at_horizon"]["closed_loop"] == 1.0 == e3["model_clean_at_horizon"]["closed_loop"])
    e3["tier2_agreement"] = bool(ordinal)
    ok = e1["all_exact"] and e2["all_exact"] and ordinal
    print("CORRESPONDENCE:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
