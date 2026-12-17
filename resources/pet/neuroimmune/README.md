# PET neuroimmune markers

This draft node-feature resource contains 1
source-faithful neuromaps annotation(s), parcellated independently to DK68 and the
Schaefer 100/200/300 7-network atlases.

“Raw” means raw-parcellated: annotation values and signs are retained without
clipping, z-scoring, min-max scaling, ranking, sign flipping, or aggregation across
features. Coordinate transformation and parcel-wise averaging are necessary spatial
operations and are fully recorded in provenance.

## Feature sources and semantics

| Feature ID | Frozen neuromaps tuple | Published meaning | Retained scale/unit | Hemisphere coverage | N |
|---|---|---|---|---|---:|
| tspo_pbr28 | `lois2018/pbr28 [MNI152,2mm]` | PET tracer binding (SUVR) to TSPO (translocator protein) | SUVR (dimensionless) | bilateral | 6 |

TSPO is stored as its own neuroimmune-related molecular feature. Future COX-1 or other markers must remain separate columns.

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
| `dk68` | 1 | 0 | `0.92226469` | `1.1162274` |
| `schaefer100-7net` | 1 | 0 | `0.89384939` | `1.10744` |
| `schaefer200-7net` | 1 | 0 | `0.86958294` | `1.1413912` |
| `schaefer300-7net` | 1 | 0 | `0.82310688` | `1.148762` |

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
- `lois2018neuroinflammation` — Cristina Lois, Iván González, David Izquierdo-García, Nicole R Zürcher, Paul Wilkens, Marco L Loggia, Jacob M Hooker, and H Diana Rosas. Neuroinflammation in huntington’s disease: new insights with 11c-pbr28 pet/mri. ACS chemical neuroscience, 9(11):2563–2571, 2018.
- `ivangonzalez2018zenodo1174364` — Ivan Gonzalez and Cristina Lois. hookerlab/huntington-with-pbr28: ACS Chemical Neuroscience submission. 2018. URL: https://doi.org/10.5281/zenodo.1174364, doi:10.5281/zenodo.1174364.
