# Developmental and evolutionary cortical expansion

This draft node-feature resource contains 6
source-faithful neuromaps annotation(s), parcellated independently to DK68 and the
Schaefer 100/200/300 7-network atlases.

“Raw” means raw-parcellated: annotation values and signs are retained without
clipping, z-scoring, min-max scaling, ranking, sign flipping, or aggregation across
features. Coordinate transformation and parcel-wise averaging are necessary spatial
operations and are fully recorded in provenance.

## Feature sources and semantics

| Feature ID | Frozen neuromaps tuple | Published meaning | Retained scale/unit | Hemisphere coverage | N |
|---|---|---|---|---|---:|
| hill_devexp | `hill2010/devexp [fsLR,164k]` | Developmental cortical expansion | source scale; unit not specified by neuromaps metadata | right only | not reported |
| hill_evoexp | `hill2010/evoexp [fsLR,164k]` | Evolutionary cortical expansion | source scale; unit not specified by neuromaps metadata | right only | not reported |
| xu_evoexp | `xu2020/evoexp [fsLR,32k]` | Evolutionary cortical expansion | source scale; unit not specified by neuromaps metadata | bilateral | not reported |
| reardon_scaling_hcp | `reardon2018/scalinghcp [civet,41k]` | Cortical areal scaling during development from the HCP dataset (S1200 release) | source scale; unit not specified by neuromaps metadata | bilateral | 1113 |
| reardon_scaling_nih | `reardon2018/scalingnih [civet,41k]` | Cortical areal scaling during development from the NIH dataset | source scale; unit not specified by neuromaps metadata | bilateral | 1531 |
| reardon_scaling_pnc | `reardon2018/scalingpnc [civet,41k]` | Cortical areal scaling during development from the PNC dataset | source scale; unit not specified by neuromaps metadata | bilateral | 1373 |

Every study and contrast remains a distinct feature. Developmental expansion, evolutionary expansion, and areal scaling are not averaged. Draft 2 corrects xu_evoexp on all four atlases. The source files arrived in R, L order. Draft 1 assigned them by position. Recompute any analyses that used the earlier xu_evoexp column.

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
| `dk68` | 6 | 68 | `-1.7189285` | `37.761491` |
| `schaefer100-7net` | 6 | 100 | `-1.6251899` | `60.382927` |
| `schaefer200-7net` | 6 | 200 | `-1.8415259` | `71.169231` |
| `schaefer300-7net` | 6 | 300 | `-2.3350119` | `80.960086` |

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
- `hill2010pnas` — Jason Hill, Terrie Inder, Jeffrey Neil, Donna Dierker, John Harwell, and David Van Essen. Similar patterns of cortical expansion during human development and evolution. Proceedings of the National Academy of Sciences, 107(29):13135–13140, 2010.
- `xu2020neuroimage` — Ting Xu, Karl-Heinz Nenning, Ernst Schwartz, Seok-Jun Hong, Joshua T Vogelstein, Alexandros Goulas, Damien A Fair, Charles E Schroeder, Daniel S Margulies, Jonny Smallwood, and others. Cross-species functional alignment reveals evolutionary hierarchy within the connectome. Neuroimage, 223:117346, 2020.
- `reardon2018science` — PK Reardon, Jakob Seidlitz, Simon Vandekar, Siyuan Liu, Raihaan Patel, Min Tae M Park, Aaron Alexander-Bloch, Liv S Clasen, Jonathan D Blumenthal, Francois M Lalonde, and others. Normative brain size variation and brain shape diversity in humans. Science, 360(6394):1222–1227, 2018.
