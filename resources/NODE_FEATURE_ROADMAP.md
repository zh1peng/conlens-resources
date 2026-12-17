# ConLens node-feature resource roadmap

## Scope

The primary reusable primitive is a node-feature table: one atlas node per row and one
or more spatial annotations per column. ConLens can derive edge sets or continuous edge
priors from these tables. Fixed top-x edge memberships are optional analysis outputs,
not the canonical resource.

Neuromaps is a strong upstream registry because it exposes annotations in MNI152,
fsaverage, fsLR, and CIVET spaces and provides transformations between those spaces.
It should be treated as a curated access layer: each original annotation paper,
license, demographics, and measurement definition still need to be recorded.

Inventory snapshot: neuromaps `0.0.6`, checked 2026-08-28, exposes 86 public annotation
tuples. Tags overlap; the snapshot includes 55 PET tuples, 22 MRI, 12 fMRI, 7 MEG, one
genetics, one meta-analysis, and several metabolic/physiological maps. Future builds
must freeze `available_annotations()` and `describe_annotations()` outputs instead of
assuming this inventory remains unchanged.

Official registry and transformation documentation:

- https://netneurolab.github.io/neuromaps/user_guide/annotations.html
- https://netneurolab.github.io/neuromaps/listofmaps.html
- https://netneurolab.github.io/neuromaps/user_guide/transformations.html

## Design rules

1. Preserve the continuous node map as the canonical resource.
2. Keep source-map semantics, sign, and units unless a named processing variant has a
   documented scientific reason to transform them.
3. Do not reuse the PET clipping/min-max recipe for unrelated annotations.
4. Re-parcellate from the continuous volume or surface for every atlas; never transform
   one atlas-level table into another atlas.
5. Prefer native-space parcellation when the annotation and atlas share a space;
   otherwise freeze the complete transformation route and software versions.
6. Keep cortical surface and subcortical/whole-brain volumetric resources separate.
7. Record source tuples, citations, licenses, demographics, units, directionality,
   missingness, transforms, parcel aggregation, node-order hashes, and file checksums.
8. Give a new resource version to any change in input selection, transform, atlas
   asset, normalization, aggregation, or node order.
9. Build top-x, high-high, high-low, similarity, or weighted edge definitions in
   ConLens from node features. Do not present one threshold as biological ground truth.

## Priority resource families

“Built” means a reproducible prerelease resource exists for DK68 and Schaefer
100/200/300; it does not mean redistribution review is complete.

| Priority | Resource | Neuromaps annotations | State | Canonical interpretation | Main caveat |
|---|---|---|---|---|---|
| P0 | `pet/receptor-react` | Frozen 43-row PET inventory; 37 retained maps aggregated to 19 targets | Built | Relative receptor/transporter abundance on `[0, 1]` | Project-specific clipping, min-max scaling, and weighted aggregation |
| P0 | `pet/receptor-hansen` | Same frozen PET inventory and target grouping | Built | Standardized receptor/transporter spatial profiles | Signed z-scores are relative spatial profiles, not absolute abundance |
| P1 | `gradients/functional-connectivity` | `margulies2016/fcgradient01`–`10` | Built | Published FC gradient components | Preserve component number and sign; do not independently reorient by atlas |
| P1 | `transcriptomics/gene-expression-pc1` | `abagen/genepc1` | Built | Upstream PC1 of Allen Human Brain Atlas expression | Do not rerun donor aggregation or PCA; preserve upstream sign |
| P1 | `microstructure/hcp-s1200` | `hcps1200/myelinmap`, `hcps1200/thickness` | Built | Group cortical T1w/T2w ratio and thickness | Measurements and scales remain separate |
| P1 | `hierarchy/sensory-association-axis` | `sydnor2021/SAaxis` | Built | Sensory-association cortical mean-rank axis | Preserve axis direction, rank definition, and range |
| P2 | `development/cortical-expansion` | `hill2010/devexp`, `hill2010/evoexp`, `xu2020/evoexp`, `reardon2018/scaling*` | Built | Study-specific expansion and areal-scaling maps | Hill inputs are right-hemisphere-only; left values remain missing, not mirrored |
| P2 | `physiology/cerebral-metabolism` | `raichle/cbf`, `cbv`, `cmr02`, `cmrglc`; `satterthwaite2014/meancbf`; `castrillon2023/cmrglc` | Built | Source-specific perfusion, blood volume, oxygen and glucose metabolism | Mixed modalities, units, samples, and native spaces remain separate |
| P2 | `electrophysiology/hcp-meg` | `hcps1200/megdelta`, `megtheta`, `megalpha`, `megbeta`, `meggamma1`, `meggamma2`, `megtimescale` | Built | Frequency-band power and intrinsic timescale | fsLR4k is relatively coarse; no cross-band weighting |
| P2 | `functional/cognitive-organization` | `mueller2013/intersubjvar`, `neurosynth/cogpc1` | Planned | FC variability and cognitive meta-analytic PC1 | These should become separate resources despite both being functional annotations |
| P3 | `pet/synaptic-density` | `finnema2016/ucbj` | Built | SV2A synaptic-density proxy (BPnd) | PET-specific quantification and redistribution terms |
| P3 | `pet/neuroimmune` | `lois2018/pbr28` | Built | TSPO tracer binding (SUVR) | Future COX-1 belongs here as a separate feature, never averaged with TSPO |
| P3 | `pet/epigenetic` | `wey2016/martinostat` | Built | Class-I HDAC tracer binding (SUVR) | Separate molecular category; not part of the 19 receptor panel |
| P3 | `pet/neuroimmune` extension | `kim2020/ps13` | Planned | COX-1 tracer binding | Confirm source semantics and redistribution terms before adding |
| P3 | Molecular PET classification pending | `galovic2021/ge179` | Planned | NMDA-related tracer binding | Not neuroimmune by default; choose a scientifically accurate category first |
| P3 | `pet/receptor-extensions` | `lukow2022/ro154513`, `malen2022/raclopride` | Planned | GABA-A alpha5 and additional D2 maps | Decide whether each extends an existing target or forms a separate processing version |

## Atlas strategy

The first common atlas set remains DK68 plus Schaefer 100/200/300 because it matches
current ConLens use cases. The next non-Schaefer pilots should be Destrieux 148 and
Glasser HCP-MMP1.0 360, followed by Cammoun multiscale if structural-connectome inputs
need it. Each resource does not need every atlas immediately; it needs the atlases for
which there is a tested connectome node order.

For annotations native to fsLR, Glasser and fsLR Schaefer should be parcellated without
an unnecessary fsLR-to-fsaverage conversion. For annotations native to fsaverage,
DK/Destrieux and fsaverage Schaefer are natural targets. MNI-only annotations may be
parcellated volumetrically when a matching MNI atlas exists or projected to a surface,
but those two routes are distinct processing variants and should not be mixed silently.

## Release gates for every resource

1. **Inventory:** freeze annotation tuples and detailed neuromaps descriptions.
2. **Rights:** record neuromaps terms plus original dataset redistribution terms.
3. **Semantics:** define units, sign, expected range, biological meaning, and whether
   multiple maps are independent representations or alternate spaces.
4. **Transform:** pin neuromaps, Workbench, atlas assets, interpolation, target space,
   density, and parcel aggregation.
5. **Alignment:** verify exact `node_id` order against the intended connectome and store
   node-order SHA-256.
6. **Quality control:** test row/column counts, uniqueness, finite values, missingness,
   expected ranges, reconstruction where applicable, and deterministic rebuilds.
7. **Provenance:** publish source tables, processing audits, citations, licenses, and
   checksums before removing the `draft` tag.

## Suggested implementation sequence

1. Complete per-annotation redistribution review and replace draft license text where
   terms permit publishing derived parcel values.
2. Add automated loader tests in ConLens, including explicit handling of the Hill
   right-only columns.
3. Pilot native-space Glasser HCP-MMP1.0 outputs for fsLR annotations, then Destrieux
   for fsaverage annotations; do not route those atlas families through fsaverage10k
   unnecessarily.
4. Split `mueller2013/intersubjvar` and `neurosynth/cogpc1` into scientifically distinct
   functional resources.
5. Evaluate COX-1, NMDA-related PET, and receptor extensions only after category,
   measurement semantics, source unit, and license are frozen.
