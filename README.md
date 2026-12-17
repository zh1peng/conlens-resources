# conlens-resources

`conlens-resources` is the versioned resource registry for
[ConLens](https://github.com/zh1peng/conlens). It stores reusable spatial priors
and connectome annotations while ConLens remains responsible for transformation,
edge-set construction, enrichment, and inference.

Open the [ConLens Edge Set Explorer](https://zh1peng.github.io/conlens/guide/edge-set-explorer)
to preview the [12 resource collections](resources/README.md) and see how the
choice of atlas, selection rule, and threshold changes which edges are selected.

This repository is under active development. It currently contains two processed PET
receptor/transporter variants and ten source-faithful, raw-parcellated node-feature
families. Redistribution review is still required before public release.

## Design principles

- Atlas definitions and resource collections are separate.
- Continuous node or edge features are retained before analysis-specific filtering.
- Thresholds such as top 10% or top 20% are not canonical resource data.
- Initial resource kinds are `node_features`, `edge_features`, and `edge_sets`.
- Every resource must declare its atlas alignment, version, provenance, license,
  citations, and checksums.
- Derived edge sets are created by ConLens or user code from the published primitives.

## Repository layout

```text
conlens-resources/
├── registry.json
├── schemas/
│   ├── registry.schema.json
│   ├── atlas.schema.json
│   └── resource.schema.json
├── atlases/
│   ├── dk68/
│   ├── schaefer100-7net/
│   ├── schaefer200-7net/
│   └── schaefer300-7net/
├── resources/
│   ├── pet/
│   │   ├── receptor-react/
│   │   ├── receptor-hansen/
│   │   ├── synaptic-density/
│   │   ├── neuroimmune/
│   │   └── epigenetic/
│   ├── gradients/functional-connectivity/
│   ├── transcriptomics/gene-expression-pc1/
│   ├── microstructure/hcp-s1200/
│   ├── physiology/cerebral-metabolism/
│   ├── development/cortical-expansion/
│   ├── electrophysiology/hcp-meg/
│   └── hierarchy/sensory-association-axis/
├── tools/
└── tests/
```

Atlas directories will contain canonical node tables and atlas manifests. Resource
directories will follow `resources/<domain>/<resource-name>/` and contain a resource
manifest, data files, provenance, citations, and reproducible build materials.

## Status

The PET receptor/transporter collections expose two explicitly named processing
variants. `receptor-react` contains aligned DK68 and Schaefer 100/200/300 maps using
clipping and min-max scaling; `receptor-hansen` contains the same four atlas targets
using study-level and final z-standardization. Both include provenance audits, checksums,
and reproducible packaging steps. They remain prerelease resources pending upstream
license and redistribution review.

## Loading and verification

ConLens 2.3.1 includes a loader for this registry. To load a local checkout, add
`source="/path/to/conlens-resources"` to the call.

```python
from conlens import load_maps

maps = load_maps("development/cortical-expansion", atlas="schaefer200-7net")
print(maps.info["resource_version"], maps.info["source_revision"])
```

Registry 0.5.1 includes `development/cortical-expansion` version `0.1.0-draft.2`.
It corrects reversed hemisphere inputs for Xu 2020 on all four atlases. Recompute
analyses using the earlier local `xu_evoexp` column. See the
[verification instructions](tests/README.md) for the source comparison.

The ten raw-parcellated families preserve each upstream annotation as a separate
feature. They retain published sign, component number, direction, and scale without
clipping, z-scoring, min-max scaling, ranking, sign flipping, or cross-map averaging.
Necessary coordinate transforms and parcel-wise means are recorded per feature. All
current resources target DK68 and Schaefer 100/200/300. See
`resources/README.md` for the catalog and `resources/NODE_FEATURE_ROADMAP.md` for
remaining candidates and release gates.

## Licensing

Repository code and original metadata are licensed under MIT. Each curated resource
must separately record the license and redistribution terms of its underlying data.
