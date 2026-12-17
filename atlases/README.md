# Atlas definitions

Each atlas lives in `atlases/<atlas-id>/` and contains:

- `atlas.json`: schema-versioned atlas manifest;
- `nodes.tsv`: canonical node identifiers and order;
- an optional explicit edge-universe table when the universe is not the complete
  directed or undirected graph declared by the manifest.

Resource collections reference atlas IDs and are validated against the atlas node-order
hash. Atlas IDs must be lowercase and stable after release.

`node_order_sha256` is the SHA-256 digest of the UTF-8 `node_id` sequence joined by
line-feed characters, including one final line feed.

## Current atlas sources

The atlas parcellations do not come from the neuromaps annotation registry. Neuromaps
provides coordinate-system templates and transformations; the named parcellations and
their node orders are sourced separately and frozen here.

| Atlas ID | Scope and space | Parcellation source | Frozen node-order source |
|---|---|---|---|
| `dk68` | 68 cortical parcels; FreeSurfer/fsaverage | Desikan-Killiany `lh/rh.aparc.annot`; Desikan et al. (2006), https://doi.org/10.1016/j.neuroimage.2006.01.021 | Canonical ENIGMA DK68 order: 34 left followed by 34 right; ENIGMA Toolbox, https://doi.org/10.1038/s41592-021-01186-4 |
| `schaefer100-7net` | 100 cortical parcels; fsaverage5 | Official CBIG `Schaefer2018_100Parcels_7Networks_order` annotations | CBIG commit `d1454a611f7de10a3b36665e6fbb3fb6c770d140`; verified against the cortical rows of local `4S156Parcels` FC/MSN node tables |
| `schaefer200-7net` | 200 cortical parcels; fsaverage5 | Official CBIG `Schaefer2018_200Parcels_7Networks_order` annotations | Same CBIG commit; verified against local `4S256Parcels` cortical node tables |
| `schaefer300-7net` | 300 cortical parcels; fsaverage5 | Official CBIG `Schaefer2018_300Parcels_7Networks_order` annotations | Same CBIG commit; verified against local `4S356Parcels` cortical node tables |

The Schaefer parcellations are from the official
[CBIG Schaefer2018 release](https://github.com/ThomasYeoLab/CBIG/tree/master/stable_projects/brain_parcellation/Schaefer2018_LocalGlobal),
and their seven-network assignments follow Yeo et al. (2011),
https://doi.org/10.1152/jn.00338.2011. Exact annotation hashes are retained in the PET
resource's `provenance/schaefer_atlas_alignment_audit.csv`.

## Candidate atlas expansion

Add an atlas only when its node order matches a real connectome use case and its exact
parcellation assets, version, license, hemisphere convention, and node-order hash can
be frozen. Do not interpolate an already parcellated node table into a new atlas;
re-parcellate the continuous source-space map.

Recommended order:

1. **Destrieux 148 cortical** — the lowest-friction non-Schaefer addition because the
   official FreeSurfer `aparc.a2009s` annotations are already in fsaverage space.
2. **Glasser HCP-MMP1.0 360 cortical** — scientifically valuable multimodal atlas in
   fsLR32k; requires a separately validated fsLR processing route and HCP data terms.
3. **Cammoun/Lausanne multiscale cortical** — useful for structural-connectome work and
   available in fsaverage, fsLR32k, and MNI152 representations; the cortical versus
   whole-brain node convention must be fixed per scale.
4. **Additional Schaefer resolutions** — 400 or 600 parcels if an actual FC/MSN matrix
   uses that order; this is easy technically but should be demand-driven.

Subcortical atlases should form a separate volumetric track. The current PET maps are
cortical surface derivatives, so adding Pauli, Tian, or other subcortical parcels would
require rebuilding directly from volumetric annotations rather than appending values
to the current surface tables.
