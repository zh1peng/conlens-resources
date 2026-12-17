# Resource collections

Collections follow `resources/<domain>/<resource-name>/` and declare one of three initial
resource kinds:

- `node_features`: continuous or categorical annotations defined on atlas nodes;
- `edge_features`: continuous or categorical annotations defined on atlas edges;
- `edge_sets`: externally defined discrete edge memberships.

Each collection will include `resource.json`, a human-readable README, data files,
provenance, citations, licensing information, and reproducible build materials where
redistribution permits. Analysis-specific thresholds and filters are not stored as
canonical resource data.

## Current node-feature catalog

All current resources provide DK68 and Schaefer 100/200/300 tables.

Explore these maps in the [ConLens Edge Set Explorer](https://zh1peng.github.io/conlens/guide/edge-set-explorer).
For example, choose `pet/receptor-react` and compare edges connecting high-D1
regions with edges whose endpoints have similar D1 values. Switch to profile
similarity to compare the full set of 19 receptor and transporter annotations.

| Resource ID | Features | Processing |
|---|---:|---|
| `pet/receptor-react` | 19 | Clipping, per-map min-max scaling, weighted target aggregation |
| `pet/receptor-hansen` | 19 | Per-map z-score, weighted target aggregation, final z-score |
| `pet/synaptic-density` | 1 | Raw-parcellated SV2A PET |
| `pet/neuroimmune` | 1 | Raw-parcellated TSPO PET |
| `pet/epigenetic` | 1 | Raw-parcellated HDAC PET |
| `gradients/functional-connectivity` | 10 | Raw-parcellated FC components 1–10 |
| `transcriptomics/gene-expression-pc1` | 1 | Raw-parcellated upstream abagen PC1 |
| `microstructure/hcp-s1200` | 2 | Raw-parcellated thickness and T1w/T2w ratio |
| `physiology/cerebral-metabolism` | 6 | Raw-parcellated, source-specific physiological maps |
| `development/cortical-expansion` | 6 | Raw-parcellated, study-specific expansion/scaling maps |
| `electrophysiology/hcp-meg` | 7 | Raw-parcellated bands and timescale |
| `hierarchy/sensory-association-axis` | 1 | Raw-parcellated source mean-rank axis |

“Raw-parcellated” retains source values and signs but necessarily performs the frozen
coordinate transform and parcel-wise finite-vertex mean. It does not mean that the
downloaded vertex/voxel array can be copied directly into an atlas table. Hill 2010
provides only the right hemisphere in neuromaps; its left-hemisphere cells remain empty
rather than being mirrored.

See `NODE_FEATURE_ROADMAP.md` for atlas policy, remaining candidates, and release
gates. PET-specific distinctions are catalogued in `pet/README.md`.
