# HCP S1200 cortical microstructure

This draft node-feature resource contains 2
source-faithful neuromaps annotation(s), parcellated independently to DK68 and the
Schaefer 100/200/300 7-network atlases.

“Raw” means raw-parcellated: annotation values and signs are retained without
clipping, z-scoring, min-max scaling, ranking, sign flipping, or aggregation across
features. Coordinate transformation and parcel-wise averaging are necessary spatial
operations and are fully recorded in provenance.

## Feature sources and semantics

| Feature ID | Frozen neuromaps tuple | Published meaning | Retained scale/unit | Hemisphere coverage | N |
|---|---|---|---|---|---:|
| cortical_thickness | `hcps1200/thickness [fsLR,32k]` | MRI cortical thickness from the Human Connectome Project S1200 release | mm (source cortical-thickness metric) | bilateral | not reported |
| t1w_t2w_ratio | `hcps1200/myelinmap [fsLR,32k]` | MRI T1w/T2w ratio from the Human Connectome Project S1200 release | T1w/T2w ratio (dimensionless) | bilateral | not reported |

Thickness and T1w/T2w ratio are distinct measurements and remain separate features with their published direction and scale.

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
| `dk68` | 2 | 0 | `1.0176202` | `3.6079071` |
| `schaefer100-7net` | 2 | 0 | `1.0490103` | `3.2373473` |
| `schaefer200-7net` | 2 | 0 | `0.79093741` | `3.487024` |
| `schaefer300-7net` | 2 | 0 | `0.74784723` | `3.5263983` |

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
- `glasser2016multi` — Matthew F Glasser, Timothy S Coalson, Emma C Robinson, Carl D Hacker, John Harwell, Essa Yacoub, Kamil Ugurbil, Jesper Andersson, Christian F Beckmann, Mark Jenkinson, and others. A multi-modal parcellation of human cerebral cortex. Nature, 536(7615):171–178, 2016.
