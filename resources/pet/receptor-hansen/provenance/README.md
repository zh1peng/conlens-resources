# Provenance

This resource uses the same frozen neuromaps PET inventory, duplicate-space selection,
target grouping, atlas definitions, and sample-size weights as `pet/receptor-react`. Its scientific
processing differs: negative values are retained, every independent regional map is
z-standardized within its atlas, standardized maps are sample-size-weighted within
target, and the combined target map is z-standardized again.

Included files:

- `input_annotations.csv`: frozen 43-row neuromaps input tuple and reported sample size;
- `selection_audit.csv`: 37 included and 6 excluded alternate-space entries;
- `weighting_audit.csv`: per-target independent-map counts, total weights, and datasets;
- `dk68_long_raw_no_clipping.csv`: 37 unstandardized DK68 maps;
- `dk68_long_zscored.csv`: the same independent maps after population-SD z-scoring;
- `dk68_weighted_pre_final_z.csv`: 19 weighted target maps before final z-scoring;
- `extract_pet_dk68_hansen.py`: frozen DK68 scientific extraction script;
- `schaefer_selection_audit.csv` and `schaefer_weighting_audit.csv`: independently
  generated Schaefer audits, checked against the DK68 selection and weights;
- `schaefer_processing_audit.csv`: source-space and parcel diagnostics;
- `schaefer_atlas_alignment_audit.csv`: CBIG atlas hashes and 4S node alignment;
- `schaefer{100,200,300}_long_raw_no_clipping.csv`: independent raw parcel maps;
- `schaefer{100,200,300}_long_zscored.csv`: study-level z-scored parcel maps;
- `schaefer{100,200,300}_weighted_pre_final_z.csv`: weighted target intermediates;
- `extract_pet_schaefer_multires_hansen.py`: frozen Schaefer extraction script.

The source-space route is part of the resource definition. A rebuild with another
neuromaps version, another volume-to-surface method, another atlas, or another
standardization convention must receive a new resource version.

## Redistribution status

The repository's MIT license covers original code and metadata only. PET values derive
from multiple upstream studies and remain subject to dataset-specific terms.
Redistribution rights must be reviewed before removing the prerelease status.

## Citations

- Hansen et al. (2022): https://doi.org/10.1038/s41593-022-01186-3
- Markello et al. (2022), neuromaps: https://doi.org/10.1038/s41592-022-01625-w
- Larivière et al. (2021), ENIGMA Toolbox: https://doi.org/10.1038/s41592-021-01186-4
- Schaefer et al. (2018): https://doi.org/10.1093/cercor/bhx179
- Yeo et al. (2011): https://doi.org/10.1152/jn.00338.2011
