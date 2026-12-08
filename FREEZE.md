# FREEZE record

- core version: 0.8
- git commit: 59bcd205b052bbe5f3e2da5c2da89b9c86dd3cd8
- frozen at: 2026-09-17T15:31:09+00:00
- scenarios: 20
- set digest (SHA-256 over all frozen files): `97dbae4714b278aa322588f69291cf10637fc1aaeedd434eb7590d9edbea3a09`

Any change to a frozen file after this record is a model or scenario
revision and requires a new record. Verify with
`python -m docker_render.freeze --verify`.

| File | SHA-256 |
|---|---|
| cemt_core/__init__.py | `68fb08d9ed682904…` |
| cemt_core/layers.py | `a0721d50c60de60f…` |
| cemt_core/network.py | `49539f8a4670547c…` |
| cemt_core/relations.py | `8757d456ad184634…` |
| cemt_core/spec.py | `4974b27b3a401667…` |
| cemt_core/step.py | `6520b76ac28c6de6…` |
| docker_render/node_service.py | `39c8cf78257e60c9…` |
| docker_render/probe.py | `5dc161bb7a36a2e4…` |
| docker_render/render.py | `af9ec6785fdd3d6e…` |
| scenarios/tier1/c01_connection_chain.yaml | `caf0845dde5d723f…` |
| scenarios/tier1/c02_zone_isolation.yaml | `14b6003a816fb152…` |
| scenarios/tier1/c03_no_interface.yaml | `ba563a2320628435…` |
| scenarios/tier1/c04_no_execution_pathway.yaml | `f8e00fb20453db1e…` |
| scenarios/tier1/c05_no_authority.yaml | `86f5ddeb5577383c…` |
| scenarios/tier1/c06_directing_external_trust.yaml | `1379c557c91aed49…` |
| scenarios/tier1/c07_directing_needs_local_x.yaml | `a45801b89970f0ec…` |
| scenarios/tier1/c08_conferring_control_plane.yaml | `82e53bb6213c5467…` |
| scenarios/tier1/c09_cp_timing.yaml | `ebe484c4fc8c2ac5…` |
| scenarios/tier1/c10_channel_route_cascade.yaml | `4b32567ea72baed9…` |
| scenarios/tier1/c11_channel_cut.yaml | `e967ae2cc38570d7…` |
| scenarios/tier1/c12_connection_cut.yaml | `6663eaec53a1a9d5…` |
| scenarios/tier1/c13_conferring_cut.yaml | `dc0f92675e1e3f8c…` |
| scenarios/tier1/c14_directing_cut.yaml | `290bff1e86cfcde7…` |
| scenarios/tier1/c15_fanout.yaml | `452b2752a52ea2ff…` |
| scenarios/tier1/c16_boundary_not_crossed.yaml | `6b048b2ca4f2948f…` |
| scenarios/tier1/c17_two_planes.yaml | `4356add11c755e33…` |
| scenarios/tier1/c18_micro_01_mixed.yaml | `6a3c9cd27f35d644…` |
| scenarios/tier1/c19_cycle.yaml | `f624adf39d1869a7…` |
| scenarios/tier1/c20_static_x_supply.yaml | `d6c35bb80a792157…` |
| scenarios/tier1/manifest.yaml | `35d28e4ae5a0082c…` |
