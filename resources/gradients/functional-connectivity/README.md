# Functional-connectivity gradients

This draft node-feature resource contains 10
source-faithful neuromaps annotation(s), parcellated independently to DK68 and the
Schaefer 100/200/300 7-network atlases.

“Raw” means raw-parcellated: annotation values and signs are retained without
clipping, z-scoring, min-max scaling, ranking, sign flipping, or aggregation across
features. Coordinate transformation and parcel-wise averaging are necessary spatial
operations and are fully recorded in provenance.

## Feature sources and semantics

| Feature ID | Frozen neuromaps tuple | Published meaning | Retained scale/unit | Hemisphere coverage | N |
|---|---|---|---|---|---:|
| fcgradient01 | `margulies2016/fcgradient01 [fsLR,32k]` | Diffusion map embedding gradient 1 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient02 | `margulies2016/fcgradient02 [fsLR,32k]` | Diffusion map embedding gradient 2 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient03 | `margulies2016/fcgradient03 [fsLR,32k]` | Diffusion map embedding gradient 3 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient04 | `margulies2016/fcgradient04 [fsLR,32k]` | Diffusion map embedding gradient 4 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient05 | `margulies2016/fcgradient05 [fsLR,32k]` | Diffusion map embedding gradient 5 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient06 | `margulies2016/fcgradient06 [fsLR,32k]` | Diffusion map embedding gradient 6 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient07 | `margulies2016/fcgradient07 [fsLR,32k]` | Diffusion map embedding gradient 7 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient08 | `margulies2016/fcgradient08 [fsLR,32k]` | Diffusion map embedding gradient 8 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient09 | `margulies2016/fcgradient09 [fsLR,32k]` | Diffusion map embedding gradient 9 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |
| fcgradient10 | `margulies2016/fcgradient10 [fsLR,32k]` | Diffusion map embedding gradient 10 of group-averaged functional connectivity | diffusion-embedding coordinate (arbitrary units) | bilateral | 820 |

Component numbers, signs, and source embedding coordinates are preserved. Gradient signs must not be independently reoriented by atlas.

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
| `dk68` | 10 | 0 | `-5.0052232` | `6.4355939` |
| `schaefer100-7net` | 10 | 0 | `-5.3370672` | `6.2302341` |
| `schaefer200-7net` | 10 | 0 | `-5.3469776` | `6.5534683` |
| `schaefer300-7net` | 10 | 0 | `-5.3700486` | `6.5351709` |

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
- `margulies2016pnas` — Daniel S Margulies, Satrajit S Ghosh, Alexandros Goulas, Marcel Falkiewicz, Julia M Huntenburg, Georg Langs, Gleb Bezgin, Simon B Eickhoff, F Xavier Castellanos, Michael Petrides, and others. Situating the default-mode network along a principal gradient of macroscale cortical organization. Proc Natl Acad Sci USA, 113(44):12574–12579, 2016.
