# Provenance

The resource starts from 43 group-average PET annotations distributed through
[neuromaps](https://github.com/netneurolab/neuromaps). Six alternate MNI152
representations were excluded when the same biological dataset had an fsaverage
representation, leaving 37 independent maps grouped into 19 targets.

Neuromaps is a registry and transformation layer for maps produced by the original PET
studies. The frozen source tuple for each entry is recorded as `source`, `desc`,
`space`, and `res` in `input_annotations.csv`; `total_n` is the reported sample size
used for within-target weighting. The inventory was checked with neuromaps `0.0.6`.

Negative vertex values were clipped to zero. Each independent map was parcellated and
min-max scaled to `[0, 1]`; maps assigned to the same target were then averaged using
sample size as the weight. DK68 follows canonical ENIGMA order. Schaefer rows match the
frozen cortical node order of the corresponding 4S156/256/356 analyses.

Included audit files record the frozen annotation inventory, selection decisions,
target weights, processing diagnostics, and Schaefer atlas hashes/alignment. The
scientific extraction reported 9,226 clipped negative vertices and reconstruction
errors no larger than `3.33e-16`.

The source-space route is part of the resource definition: native fsaverage was
preferred when an alternate MNI152 representation existed, MNI152-only maps were
projected to fsaverage 10k, and native fsaverage maps were resampled to 10k. A rebuild
with another neuromaps version or another volume-to-surface method must receive a new
resource version rather than silently replacing these values.

## Redistribution status

The repository's MIT license covers original code and metadata only. The PET values
derive from multiple upstream studies and remain subject to dataset-specific terms.
Redistribution rights must be reviewed before changing this resource from prerelease
to a public release.

## Citations

- Markello et al. (2022), neuromaps: https://doi.org/10.1038/s41592-022-01625-w
- Hansen et al. (2022), neurotransmitter maps: https://doi.org/10.1038/s41593-022-01186-3
- Dipasquale et al. (2019), REACT: https://doi.org/10.1016/j.neuroimage.2019.04.007
- Larivière et al. (2021), ENIGMA Toolbox: https://doi.org/10.1038/s41592-021-01186-4
- Schaefer et al. (2018), cortical parcellation: https://doi.org/10.1093/cercor/bhx179
- Yeo et al. (2011), seven-network organization: https://doi.org/10.1152/jn.00338.2011
