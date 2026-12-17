# PET synaptic density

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
| sv2a_ucbj | `finnema2016/ucbj [MNI152,1mm]` | PET tracer binding (BPnd) to SV2A (synaptic vesicle glycoprotein 2A, a synapse marker) | BPnd (dimensionless) | bilateral | 76 |

SV2A binding is treated as a synaptic-density proxy, not as a neurotransmitter receptor abundance map.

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
| `dk68` | 1 | 0 | `2.1255602` | `4.486063` |
| `schaefer100-7net` | 1 | 0 | `1.826611` | `4.6866887` |
| `schaefer200-7net` | 1 | 0 | `1.1529009` | `5.1631633` |
| `schaefer300-7net` | 1 | 0 | `0.7538321` | `5.2176334` |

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
- `finnema2018jcerebbloodflowmetab` — Sjoerd J Finnema, Nabeel B Nabulsi, Joël Mercier, Shu-fei Lin, Ming-Kai Chen, David Matuskey, Jean-Dominique Gallezot, Shannan Henry, Jonas Hannestad, Yiyun Huang, and others. Kinetic evaluation and test–retest reproducibility of [11c] ucb-j, a novel radioligand for positron emission tomography imaging of synaptic vesicle glycoprotein 2a in humans. Journal of Cerebral Blood Flow & Metabolism, 38(11):2041–2052, 2018.
- `naganawa2021jnuclmed` — Mika Naganawa, Nabeel Nabulsi, Shannan Henry, David Matuskey, Shu-Fei Lin, Lawrence Slieker, Adam J Schwarz, Nancy Kant, Cynthia Jesudason, Kevin Ruley, and others. First-in-human assessment of 11c-lsn3172176, an m1 muscarinic acetylcholine receptor pet radiotracer. Journal of Nuclear Medicine, 62(4):553–560, 2021.
- `hansen2022natcommun` — Justine Y Hansen, Golia Shafiei, Jacob W Vogel, Kelly Smart, Carrie E Bearden, Martine Hoogman, Barbara Franke, Daan Van Rooij, Jan Buitelaar, Carrie R McDonald, and others. Local molecular and global connectomic contributions to cross-disorder cortical abnormalities. Nature communications, 13(1):1–17, 2022.
