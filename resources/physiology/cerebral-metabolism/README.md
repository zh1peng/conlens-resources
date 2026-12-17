# Cerebral perfusion and metabolism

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
| raichle_cbf | `raichle/cbf [fsLR,164k]` | Cerebral blood flow | source scale; unit not specified by neuromaps metadata | bilateral | 33 |
| raichle_cbv | `raichle/cbv [fsLR,164k]` | Cerebral blood volume | source scale; unit not specified by neuromaps metadata | bilateral | 33 |
| raichle_cmro2 | `raichle/cmr02 [fsLR,164k]` | Oxygen metabolism | source scale; unit not specified by neuromaps metadata | bilateral | 33 |
| raichle_cmrglc | `raichle/cmrglc [fsLR,164k]` | Glucose metabolism | source scale; unit not specified by neuromaps metadata | bilateral | 33 |
| satterthwaite_meancbf | `satterthwaite2014/meancbf [MNI152,1mm]` | Cerebral blood flow | source scale; unit not specified by neuromaps metadata | bilateral | 922 |
| castrillon_cmrglc | `castrillon2023/cmrglc [MNI152,3mm]` | Glucose metabolism | source scale; unit not specified by neuromaps metadata | bilateral | not reported |

Different studies and physiological measurements are separate features. They are not treated as replicates or averaged across sources.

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
| `dk68` | 6 | 0 | `3.6858225` | `8094.2893` |
| `schaefer100-7net` | 6 | 0 | `11.807152` | `10150.828` |
| `schaefer200-7net` | 6 | 0 | `4.6764912` | `13209.135` |
| `schaefer300-7net` | 6 | 0 | `0` | `19060.949` |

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
- `vaishnavi2010pnas` — S Neil Vaishnavi, Andrei G Vlassenko, Melissa M Rundle, Abraham Z Snyder, Mark A Mintun, and Marcus E Raichle. Regional aerobic glycolysis in the human brain. Proceedings of the National Academy of Sciences, 107(41):17757–17762, 2010.
- `satterthwaite2014pnas` — Theodore D Satterthwaite, Russell T Shinohara, Daniel H Wolf, Ryan D Hopson, Mark A Elliott, Simon N Vandekar, Kosha Ruparel, Monica E Calkins, David R Roalf, Efstathios D Gennatas, and others. Impact of puberty on the evolution of cerebral perfusion during adolescence. Proceedings of the National Academy of Sciences, 111(23):8643–8648, 2014.
- `castrillon2023energy` — Gabriel Castrillon, Samira Epp, Antonia Bose, Laura Fraticelli, André Hechler, Roman Belenya, Andreas Ranft, Igor Yakushev, Lukas Utz, Lalith Sundar, and others. An energy costly architecture of neuromodulators for human brain evolution and cognition. Science advances, 9(50):eadi7632, 2023.
