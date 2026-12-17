# PET receptor/transporter abundance (Hansen-style z-score)

This draft resource packages 19 continuous cortical PET receptor/transporter maps for
DK68 and the 100-, 200-, and 300-parcel Schaefer 7-network atlases. Values are signed
spatial z-scores: a positive value means that a
parcel is above the cortical mean for that target, while a negative value means it is
below the cortical mean. These values are relative spatial profiles, not absolute PET
binding measurements and not probabilities.

## Data origin

The source brain maps were obtained through the
[neuromaps annotation registry](https://netneurolab.github.io/neuromaps/user_guide/annotations.html)
with `neuromaps.datasets.fetch_annotation()`. Neuromaps is the curator and delivery
layer, not the original producer of the PET measurements; the original study for each
annotation must also be cited. The frozen inventory was checked against neuromaps
`0.0.6`.

The build starts from 43 annotation entries. Six MNI152 entries are alternate spatial
representations of biological datasets also available on fsaverage and are excluded,
leaving 37 independent maps. These are grouped into 19 biological targets.

## Final feature sources

`Maps` is the number of retained independent annotations. `Weight N` is the sum of
reported sample sizes used for within-target weighting; it is not the number of unique
participants across the resource.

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

The machine-readable source inventory, selection decisions, weights, and intermediate
tables are stored under `provenance/`.

## Hansen-style processing

1. Start from the frozen 43-row neuromaps annotation inventory.
2. Retain fsaverage when the same source/description is available in both fsaverage
   and MNI152 space.
3. Project MNI152-only maps to fsaverage 10k and resample native fsaverage maps to the
   same density.
4. Retain negative vertex values and independently average vertices within each DK68
   or Schaefer parcel.
5. At each atlas resolution, z-standardize every independent regional map using
   population SD (`ddof=0`).
6. Within each biological target, calculate a sample-size-weighted mean of the
   standardized independent maps.
7. Z-standardize each combined target map again within that atlas using population SD.

This adapts the standardization and aggregation strategy used by Hansen et al. (2022)
to a project-defined 19-target inventory and four atlas resolutions. It is not the
original Hansen Schaefer100 matrix. Every atlas is parcellated directly from the
continuous fsaverage10k surface maps; no parcel-level values are transferred between
atlases.

Neuromaps warns that projecting volumetric PET images to a surface can amplify partial
volume effects and curvature-related bias. That limitation applies to MNI152-only maps
and should be considered when interpreting fine-grained regional differences.

## Alignment, verification, and status

Every data table contains `node_id` followed by the 19 features in `features.tsv`.
Rows exactly match the corresponding atlas node table. DK68 follows canonical ENIGMA
order; Schaefer rows match the cortical node order used by the corresponding 4S
connectomes.

- input annotation entries: 43
- excluded alternate-space entries: 6
- retained independent maps: 37
- final biological features: 19
- atlases: DK68 and Schaefer 100/200/300 cortical
- final numerical ranges: DK68 `[-3.12248, 3.91278]`; Schaefer100
  `[-3.19707, 3.68497]`; Schaefer200 `[-4.24228, 4.30106]`; Schaefer300
  `[-4.62933, 4.46250]`
- maximum absolute final-column mean: `5.52e-17`
- maximum population-SD error from 1: `2.22e-16`
- maximum independent weighted reconstruction error across all atlases: `8.88e-16`

This remains a prerelease resource until upstream redistribution terms are reviewed.
Continuous node features are canonical; thresholded edge sets should be derived later
by ConLens or user code.
