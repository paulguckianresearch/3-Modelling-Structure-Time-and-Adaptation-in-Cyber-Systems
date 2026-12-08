#!/usr/bin/env python3
"""
Correspondence probe (tier 1, structural, exact).

Drives the micro-system in rounds that correspond one-to-one with model
steps, observes each node's state through /status, and compares the
observed trace with the Python model's deterministic trace for the same
spec. Runs inside the compose bundle (hostnames) or against the local
harness (127.0.0.1:port address book).

Round protocol
  round 0   POST entry /deliver/entry
  round k   for every node compromised at a step < k, POST /act {step: k}
            (order: nodes sorted by compromise step, then id, so the trace
            is reproducible); then the defender step (below); then read
            every /status
  stop      when a round produces no new compromise, no new plane and no
            defender action, or max_rounds is reached

Defender step (the fixed policy of the model's Layer 5, run by the observer)
  observed  visible nodes compromised at step s with s + 1 + latency <= k
            (activation is one round after infection; latency from the spec,
            0 when Time is ablated)
  o(k)      |observed| / |estate|
  if o(k) > theta_d: POST /reset to each observed node with probability p_rem
            (1 in deterministic mode; synchrony x remediation_capability
            otherwise, from a seeded RNG); if revoke_trust is allowed, POST
            /revoke to every directing controller with an observed member
  active    only when the spec's adaptation flag is on and, in deterministic
            mode, only when adaptation.act_in_deterministic is set

Output: JSON with observed and predicted traces and an exact-match verdict.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request

# bypass any system proxy: all traffic is container-to-container or localhost
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
from typing import Dict, List, Optional, Tuple


def _http(method, base, path, body=None, timeout=5.0):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"http://{base}{path}", data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception:
        return None, {}


def wait_ready(addrs: Dict[str, str], timeout=60.0) -> List[str]:
    t0 = time.time()
    missing = set(addrs)
    while missing and time.time() - t0 < timeout:
        for n in list(missing):
            s, _ = _http("GET", addrs[n], "/status")
            if s == 200:
                missing.discard(n)
        if missing:
            time.sleep(0.3)
    return sorted(missing)


def observe(addrs: Dict[str, str]) -> Dict[str, Dict]:
    out = {}
    for n, a in addrs.items():
        s, st = _http("GET", a, "/status")
        if s == 200:
            out[n] = st
    return out


def _policy_from_spec(spec, seed: int = 0):
    """Defender parameters from a ScenarioSpec, or None if the loop is off."""
    if spec is None:
        return None
    ad, tm, ab = spec.adaptation, spec.time, spec.ablation
    if not ab.adaptation:
        return None
    if spec.deterministic and not ad.act_in_deterministic:
        return None
    import random as _random
    return {
        "latency": tm.latency_steps if ab.time else 0,
        "threshold": float(ad.threshold),
        "p_rem": 1.0 if spec.deterministic else float(ad.synchrony * ad.remediation_capability),
        "revoke": any(getattr(a, "value", a) == "revoke_trust" for a in ad.actions_allowed),
        "estate": [n.id for n in spec.nodes if next(g for g in spec.governance if g.id == n.governance).defender_controlled],
        "controllers": {r.supplier for r in spec.relations
                        if getattr(r.relation_class, "value", r.relation_class) == "control_plane_directing"},
        "rng": _random.Random(seed * 7919 + 17),
    }


def defender_step(addrs: Dict[str, str], st: Dict[str, Dict], k: int, pol: Dict, log=None) -> Dict:
    """One application of the fixed policy at round k. Returns actions taken."""
    est = [n for n in pol["estate"] if n in st]
    observed = [n for n in est
                if st[n]["compromised"] and st[n].get("visible", True)
                and st[n]["step"] is not None and st[n]["step"] + 1 + pol["latency"] <= k]
    o = len(observed) / max(len(est), 1)
    acts = {"o": o, "observed": observed, "resets": [], "revocations": []}
    if o <= pol["threshold"]:
        return acts
    if pol["revoke"]:
        # every directing controller in the address book whose plane has an
        # observed member: the members' CP tokens are not visible to the
        # observer, so revoke every controller with any observed member in
        # the estate. Planes are the unit of admission, as in the model.
        for c in sorted(pol["controllers"]):
            if c in addrs and st.get(c, {}).get("revoked") == {}:
                s, r = _http("POST", addrs[c], "/revoke", {"step": k})
                if r.get("msg") == "revoked":
                    acts["revocations"].append(c)
    for n in observed:
        if pol["rng"].random() < pol["p_rem"]:
            s, r = _http("POST", addrs[n], "/reset", {"step": k})
            if s == 200:
                acts["resets"].append(n)
    if log:
        log(f"[defender] round {k}: o={o:.2f} observed={observed} resets={acts['resets']} revoked={acts['revocations']}")
    return acts


def drive(addrs: Dict[str, str], entry: str, max_rounds: int = 50,
          log=None, spec=None, seed: int = 0) -> Dict:
    t0 = time.time()
    pol = _policy_from_spec(spec, seed)
    first_obs = -1
    reached_by_first_obs = None
    n_resets = 0
    revocations = []
    def _log(msg):
        if log:
            log(f"[probe +{time.time()-t0:5.1f}s] {msg}")
    s, r = _http("POST", addrs[entry], "/deliver/entry",
                 {"step": 0, "payload": "initial-payload"})
    _log(f"entry {entry}: {s} {r}")
    if s != 201:
        return {"error": f"entry failed at {entry}: {s} {r}", "reached": [],
                "planes_owned": [], "rounds": 0}

    for k in range(1, max_rounds + 1):
        st = observe(addrs)
        actors = sorted((n for n, v in st.items()
                         if v["compromised"] and v["step"] is not None and v["step"] < k),
                        key=lambda n: (st[n]["step"], n))
        acted = 0
        _log(f"round {k}: actors {actors}")
        for n in actors:
            s, r = _http("POST", addrs[n], "/act", {"step": k})
            acted += int(bool(r.get("acted")))
            _log(f"  {n} act -> {s} {r.get('log', r)}")
        st_mid = observe(addrs)
        # observation outcome (Time): record the first round at which any
        # estate node is observed, and how much had been reached by then;
        # computed with the spec's latency whether or not the policy acts
        lat = (spec.time.latency_steps if (spec is not None and spec.ablation.time) else 0) if spec else 0
        est_ids = pol["estate"] if pol else ([n.id for n in spec.nodes] if spec else list(addrs))
        if first_obs < 0:
            obs_now = [n for n in est_ids if n in st_mid and st_mid[n]["compromised"]
                       and st_mid[n].get("visible", True) and st_mid[n]["step"] is not None
                       and st_mid[n]["step"] + 1 + lat <= k]
            if obs_now:
                first_obs = k
                reached_by_first_obs = sum(1 for n in est_ids if n in st_mid and st_mid[n]["compromised"])
        acted_def = False
        if pol:
            a = defender_step(addrs, st_mid, k, pol, log)
            n_resets += len(a["resets"])
            revocations += [(k, c) for c in a["revocations"]]
            acted_def = bool(a["resets"] or a["revocations"])
        st_after = observe(addrs)
        new = [n for n, v in st_after.items()
               if v["compromised"] and not st.get(n, {}).get("compromised")]
        planes_before = {g for v in st.values() for g in v["planes_owned"]}
        planes_after = {g for v in st_after.values() for g in v["planes_owned"]}
        new_planes = sorted(planes_after - planes_before)
        _log(f"round {k}: new {new} planes {new_planes}")
        # quiescence: in deterministic runs nothing changed this round, so
        # nothing can change later. In stochastic runs a quiet round may be a
        # failed gate, so continue while any node is compromised.
        # With a defender active, a quiet round may precede an observation
        # (latency), so continue while any node is compromised, as the model's
        # step loop does.
        quiet_ok = ((spec is None) or spec.deterministic) and pol is None
        any_comp = any(v["compromised"] for v in st_after.values())
        if not new and not new_planes and not acted_def and (quiet_ok or not any_comp):
            break

    final = observe(addrs)
    reached = sorted(((v["step"], n, v["via"]) for n, v in final.items() if v["compromised"]),
                     key=lambda t: (t[0], t[1]))
    planes = sorted(((step, g, "controller") for v in final.values()
                     for g, step in v["planes_owned"].items()),
                    key=lambda t: (t[0], t[1]))
    est_ids = pol["estate"] if pol else ([n.id for n in spec.nodes if next(g for g in spec.governance if g.id == n.governance).defender_controlled] if spec else list(addrs))
    n_est = max(len([n for n in est_ids if n in addrs or n in final]), 1)
    ever = sum(1 for n in est_ids if n in final and (final[n]["compromised"] or final[n].get("resets")))
    return {"reached": [list(t) for t in reached],
            "planes_owned": [list(t) for t in planes],
            "reached_set": sorted(n for n, v in final.items() if v["compromised"]),
            "rounds": k,
            "first_observed_step": first_obs,
            "frac_reached_before_observation": ((reached_by_first_obs / n_est) if first_obs > 0
                                                else sum(1 for n in est_ids if n in final and final[n]["compromised"]) / n_est),
            "final_extent": sum(1 for n in est_ids if n in final and final[n]["compromised"]) / n_est,
            "ever_reached_fraction": ever / n_est,
            "n_resets": n_resets,
            "revocations": revocations}


def predict(spec_path: str, removed: Optional[str] = None) -> Dict:
    from cemt_core.spec import load_spec
    from cemt_core.step import run_scenario
    import dataclasses
    spec = load_spec(spec_path)
    if removed:
        spec = dataclasses.replace(
            spec,
            nodes=[n for n in spec.nodes if n.id != removed],
            relations=[r for r in spec.relations if removed not in (r.supplier, r.receiver)])
    r = run_scenario(spec)[0]
    return {"reached": [[s, n, v] for s, n, v in r["reached"]],
            "planes_owned": [list(t) for t in r["planes_owned"]],
            "reached_set": r["reached_set"],
            "entry": r["entry"]}


def compare(observed: Dict, predicted: Dict) -> Dict:
    def key(tr):   # (step, node) pairs sorted; within-step order is not a
        return sorted((t[0], t[1]) for t in tr)   # model quantity
    steps_match = key(observed["reached"]) == key(predicted["reached"])
    set_match = observed.get("reached_set") == predicted.get("reached_set")
    planes_match = observed["planes_owned"] == predicted["planes_owned"]
    via_obs = {t[1]: t[2] for t in observed["reached"]}
    via_pred = {t[1]: t[2].split("|")[0] for t in predicted["reached"]}
    via_match = all(via_obs.get(n) == via_pred.get(n) for n in via_pred)
    return {"exact_match": steps_match and set_match and planes_match,
            "reached_steps_match": steps_match, "reached_set_match": set_match,
            "planes_match": planes_match, "via_match": via_match}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--addrs", help="id=host:port,... (default: docker hostnames)")
    ap.add_argument("--out")
    ap.add_argument("--removed", help="node stopped for a Cut check")
    ap.add_argument("--seed", type=int, default=0, help="defender RNG seed (stochastic runs)")
    a = ap.parse_args()

    sys.path.insert(0, ".")
    from cemt_core.spec import load_spec
    spec = load_spec(a.spec)
    ids = [n.id for n in spec.nodes if n.id != a.removed]
    if a.addrs:
        book = dict(x.split("=", 1) for x in a.addrs.split(","))
        addrs = {n: book[n] for n in ids}
    else:
        addrs = {n: f"{n}:8000" for n in ids}

    missing = wait_ready(addrs)
    if missing:
        print(f"nodes not ready: {missing}", file=sys.stderr)
        sys.exit(2)

    entry = spec.entry_node
    observed = drive(addrs, entry, spec.time.max_steps, spec=spec, seed=a.seed)
    predicted = predict(a.spec, removed=a.removed)
    verdict = compare(observed, predicted)
    result = {"spec": spec.id, "removed": a.removed, "observed": observed,
              "predicted": predicted, "verdict": verdict}
    text = json.dumps(result, indent=2)
    if a.out:
        with open(a.out, "w") as f:
            f.write(text)
    print(text)
    sys.exit(0 if verdict["exact_match"] else 1)


if __name__ == "__main__":
    main()
