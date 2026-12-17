# HCP S1200 MEG cortical features

This draft node-feature resource contains 7
source-faithful neuromaps annotation(s), parcellated independently to DK68 and the
Schaefer 100/200/300 7-network atlases.

“Raw” means raw-parcellated: annotation values and signs are retained without
clipping, z-scoring, min-max scaling, ranking, sign flipping, or aggregation across
features. Coordinate transformation and parcel-wise averaging are necessary spatial
operations and are fully recorded in provenance.

## Feature sources and semantics

| Feature ID | Frozen neuromaps tuple | Published meaning | Retained scale/unit | Hemisphere coverage | N |
|---|---|---|---|---|---:|
| meg_delta | `hcps1200/megdelta [fsLR,4k]` | MEG delta (2-4 Hz) power distribution from the Human Connectome Project S1200 release | source power scale; unit not specified by neuromaps metadata | bilateral | 33 |
| meg_theta | `hcps1200/megtheta [fsLR,4k]` | MEG theta (5-7 Hz) power distribution from the Human Connectome Project S1200 release | source power scale; unit not specified by neuromaps metadata | bilateral | 33 |
| meg_alpha | `hcps1200/megalpha [fsLR,4k]` | MEG alpha (8-12 Hz) power distribution from the Human Connectome Project S1200 release | source power scale; unit not specified by neuromaps metadata | bilateral | 33 |
| meg_beta | `hcps1200/megbeta [fsLR,4k]` | MEG beta (15-29 Hz) power distribution from the Human Connectome Project S1200 release | source power scale; unit not specified by neuromaps metadata | bilateral | 33 |
| meg_gamma1 | `hcps1200/meggamma1 [fsLR,4k]` | MEG low gamma (30-59 Hz) power distribution from the Human Connectome Project S1200 release | source power scale; unit not specified by neuromaps metadata | bilateral | 33 |
| meg_gamma2 | `hcps1200/meggamma2 [fsLR,4k]` | MEG high gamma (60-90 Hz) power distribution from the Human Connectome Project S1200 release | source power scale; unit not specified by neuromaps metadata | bilateral | 33 |
| meg_timescale | `hcps1200/megtimescale [fsLR,4k]` | MEG intrinsic timescale from the Human Connectome Project S1200 release | source timescale; unit not specified by neuromaps metadata | bilateral | 33 |

Frequency bands and intrinsic timescale remain separate features. No cross-band weighting, averaging, or standardization is applied.

Neuromaps is the access and transformation layer; each original annotation paper must
also be cited. The inventory was frozen with neuromaps `0.0.6`.

## Processing

1. Fetch the exact source/description/space/resolution tuple listed above.
2. Match surface files by `hemi-L` and `hemi-R`, checking GIFTI anatomical metadata
   when present. Pass the observed sides explicitly in left-to-right order.
3. Transform continuous maps to fsaverage10k only when required: MNI152 uses
   registration fusion, while fsLR/CIVET use surface-to-surface matching. Continuous
   values use linear interpolation. Native fsaverage10k maps are not resampled.
4. Preserve negative values, zeros, component orientation, and source scale.
5. Average finite vertex values within DK68 or the official Schaefer 7-network parcel
   at each requested resolution. No atlas-level table is converted into another atlas.
   If neuromaps supplies only one hemisphere, the unavailable hemisphere remains
   missing; it is never mirrored or otherwise fabricated.
6. Write rows in the exact order of the matching `atlases/<atlas-id>/nodes.tsv`.
7. Freeze source-file hashes, transform routes, native/transformed diagnostics,
   parcel ranges, data checksums, citations, and licensing metadata.

## Atlas outputs and verification

| Atlas | Features | Missing cells | Global minimum | Global maximum |
|---|---:|---:|---:|---:|
| `dk68` | 7 | 0 | `0.0078471429` | `42.192094` |
| `schaefer100-7net` | 7 | 0 | `0.0071887822` | `39.461865` |
| `schaefer200-7net` | 7 | 0 | `0.0071119793` | `42.000611` |
| `schaefer300-7net` | 7 | 0 | `0.0068874032` | `43.638473` |

Every table contains one `node_id` column followed by the feature IDs in
`features.tsv`. Available-hemisphere values are finite, source-unavailable hemispheres
are empty, node identifiers are unique, and row order is identical to the matching
atlas node table.

## Interpretation

Cross-feature standardization, thresholds, similarity measures, and edge-set
construction are analysis-time operations for ConLens or user code; they are not part
of this canonical resource.

## Licensing status

The repository MIT license covers original code and metadata only. Annotation values
remain subject to the license and terms of neuromaps and the original studies. This
resource remains prerelease until every upstream redistribution term is reviewed.

## References

- Markello et al. (2022), neuromaps: https://doi.org/10.1038/s41592-022-01625-w
- `van2013neuroimage` — David C Van Essen, Stephen M Smith, Deanna M Barch, Timothy EJ Behrens, Essa Yacoub, Kamil Ugurbil, Wu-Minn HCP Consortium, and others. The wu-minn human connectome project: an overview. Neuroimage, 80:62–79, 2013.
- `shafiei2022plosbiol` — Golia Shafiei, Sylvain Baillet, and Bratislav Misic. Human electromagnetic and haemodynamic networks systematically converge in unimodal cortex and diverge in transmodal cortex. PLoS biology, 20(8):e3001735, 2022.
