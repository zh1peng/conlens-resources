# PET receptor/transporter abundance (REACT-inspired)

This draft collection packages 19 continuous cortical PET receptor/transporter maps
for DK68 and the 100-, 200-, and 300-parcel Schaefer 7-network atlases. Values are
sample-size-weighted means of independently min-max-scaled maps and lie in `[0, 1]`.

## Data origin

Yes: the source brain maps were obtained through the
[neuromaps annotation registry](https://netneurolab.github.io/neuromaps/user_guide/annotations.html)
with `neuromaps.datasets.fetch_annotation()`. Neuromaps is the curator and delivery
layer, not the original producer of the PET measurements; the original study for every
annotation must also be cited. The current frozen inventory was checked against
neuromaps `0.0.6`.

The final 19 columns were not downloaded as one finished 19-map matrix. The build
started from 43 annotation entries in `provenance/input_annotations.csv`. Six MNI152
entries were alternate spatial representations of biological datasets also available
on fsaverage and were excluded, leaving 37 independent PET maps. Those maps were then
processed and aggregated into 19 biological targets.

## Final feature sources

`Maps` is the number of retained independent annotations. `Weight N` is the sum of
reported sample sizes used to weight maps within that target; it is not a count of
unique participants across the whole resource. Annotation identifiers use
`source/description [space, resolution, N]`.

| Feature | Class | Maps | Weight N | Retained neuromaps annotations |
|---|---|---:|---:|---|
| 5-HT1a | receptor | 2 | 43 | `beliveau2017/cumi101 [fsaverage,164k,N=8]`; `savli2012/way100635 [MNI152,3mm,N=35]` |
| 5-HT1b | receptor | 3 | 82 | `beliveau2017/az10419369 [fsaverage,164k,N=36]`; `gallezot2010/p943 [MNI152,1mm,N=23]`; `savli2012/p943 [MNI152,3mm,N=23]` |
| 5-HT2a | receptor | 2 | 48 | `beliveau2017/cimbi36 [fsaverage,164k,N=29]`; `savli2012/altanserin [MNI152,3mm,N=19]` |
| 5-HT4 | receptor | 1 | 59 | `beliveau2017/sb207145 [fsaverage,164k,N=59]` |
| 5-HT6 | receptor | 1 | 30 | `radnakrishnan2018/gsk215083 [MNI152,1mm,N=30]` |
| 5-HTT | transporter | 3 | 128 | `beliveau2017/dasb [fsaverage,164k,N=100]`; `fazio2016/madam [MNI152,3mm,N=10]`; `savli2012/dasb [MNI152,3mm,N=18]` |
| a4b2 | receptor | 1 | 30 | `hillmer2016/flubatine [MNI152,1mm,N=30]` |
| CB1 | receptor | 2 | 99 | `laurikainen2018/fmpepd2 [MNI152,1mm,N=22]`; `normandin2015/omar [MNI152,1mm,N=77]` |
| D1 | receptor | 1 | 13 | `kaller2017/sch23390 [MNI152,3mm,N=13]` |
| D2 | receptor | 4 | 148 | `alarkurtti2015/raclopride [MNI152,3mm,N=7]`; `jaworska2020/fallypride [MNI152,1mm,N=49]`; `sandiego2015/flb457 [MNI152,1mm,N=55]`; `smith2017/flb457 [MNI152,1mm,N=37]` |
| DAT | transporter | 2 | 180 | `dukart2018/fpcit [MNI152,3mm,N=174]`; `sasaki2012/fepe2i [MNI152,1mm,N=6]` |
| GABAa | receptor | 2 | 22 | `dukart2018/flumazenil [MNI152,3mm,N=6]`; `norgaard2021/flumazenil [fsaverage,164k,N=16]` |
| H3 | receptor | 1 | 8 | `gallezot2017/gsk189254 [MNI152,1mm,N=8]` |
| KOR | receptor | 1 | 28 | `vijay2018/ly2795050 [MNI152,2mm,N=28]` |
| M1 | receptor | 1 | 24 | `naganawa2020/lsn3172176 [MNI152,1mm,N=24]` |
| mGluR5 | receptor | 3 | 123 | `dubois2015/abp688 [MNI152,1mm,N=28]`; `rosaneto/abp688 [MNI152,1mm,N=22]`; `smart2019/abp688 [MNI152,1mm,N=73]` |
| MOR | receptor | 2 | 243 | `kantonen2020/carfentanil [MNI152,3mm,N=204]`; `turtonen2020/carfentanil [MNI152,1mm,N=39]` |
| NET | transporter | 2 | 87 | `ding2010/mrb [MNI152,1mm,N=77]`; `hesse2017/methylreboxetine [MNI152,3mm,N=10]` |
| VAChT | transporter | 3 | 27 | `aghourian2017/feobv [MNI152,1mm,N=18]`; `bedard2019/feobv [MNI152,1mm,N=5]`; `tuominen/feobv [MNI152,2mm,N=4]` |

The machine-readable row-level inventory, duplicate-selection decisions, and complete
weight strings are in `provenance/input_annotations.csv`, `selection_audit.csv`, and
`weighting_audit.csv`.

## Processing

1. Query the frozen 43-row neuromaps annotation inventory.
2. Treat MNI152 and fsaverage files from the same source/description as alternate
   spatial representations, not independent studies. Retain fsaverage when both exist.
3. Project MNI152-only maps to fsaverage 10k with neuromaps registration fusion;
   resample native fsaverage maps to the same density.
4. Set negative vertex values to zero.
5. Average vertices within each atlas parcel.
6. At each atlas resolution, independently min-max scale every retained study-level
   parcel map to `[0, 1]`.
7. Within each biological target, calculate a sample-size-weighted mean of the scaled
   independent maps. Do not apply a second z-score or min-max transform afterward.

The clipping and min-max steps are adapted from REACT, while the aggregation strategy
is adapted from Hansen et al. The resource groups all retained datasets assigned to a
target, which can include different tracers; it is therefore a project-defined
REACT-inspired derivative, not a verbatim neuromaps or Hansen matrix.

Neuromaps warns that projecting volumetric PET images to a surface can amplify partial
volume effects and curvature-related bias. That limitation applies to MNI152-only maps
in this resource and should be considered when interpreting fine-grained regional
differences.

## Atlas alignment and resource semantics

Every data table contains one row per cortical atlas node, with `node_id` first and the
19 features from `features.tsv` in a fixed order. Row order must match the corresponding
`atlases/<atlas-id>/nodes.tsv` file exactly. DK68 follows canonical ENIGMA order;
Schaefer tables follow the frozen cortical order used by the matching 4S connectomes.

These continuous node features are the canonical resource. Top-5%, top-10%, top-20%,
high-high edges, or continuous edge weights are analysis definitions that should be
constructed by ConLens or user code and are intentionally not stored here.

## Verification and status

- input annotation entries: 43
- excluded alternate-space entries: 6
- retained independent maps: 37
- final biological features: 19
- atlases: DK68 and Schaefer 100/200/300 cortical
- reported clipped negative vertices: 9,226
- final numerical range: `[0, 1]`
- maximum independent weighted-reconstruction error: `3.33e-16`

The scientific processing and frozen audits are documented under `provenance/`.
This remains a prerelease resource until upstream redistribution terms are reviewed.
