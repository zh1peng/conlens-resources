"""Build source-faithful raw-parcellated neuromaps node-feature resources.

The only numerical operations are the coordinate transforms required to reach
fsaverage10k and the parcel-wise mean. Values are not clipped, standardized,
ranked, min-max scaled, sign-flipped, or aggregated across annotations.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from importlib.metadata import version as package_version
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys

import nibabel as nib
import nibabel.freesurfer.io as fsio
import numpy as np
from enigmatoolbox.utils.parcellation import surface_to_parcel
import neuromaps
from neuromaps import transforms
from neuromaps.datasets import available_annotations, fetch_annotation
from neuromaps.datasets.annotations import NEUROMAPS_META


RESOURCE_VERSION = "0.1.0-draft.1"
REGISTRY_VERSION = "0.5.1"
ATLAS_IDS = (
    "dk68",
    "schaefer100-7net",
    "schaefer200-7net",
    "schaefer300-7net",
)
SCHAEFER_RESOLUTIONS = (100, 200, 300)
CBIG_COMMIT = "d1454a611f7de10a3b36665e6fbb3fb6c770d140"
EXPECTED_ANNOT_SHA256 = {
    (100, "lh"): "b19c45830f473c802db40171d6af745950edccd614d58f1cf5a25d1b2aa6adce",
    (100, "rh"): "49f7fa5960baca9b291557499a125eb242f3dd17001cc41e5d345d69d3f30c86",
    (200, "lh"): "6c2d0e6e85841f9031f4193a9ceaca34023857c9aaf68538801d78b1ec367b5f",
    (200, "rh"): "19641a1d2b3001c6159383e27aad72d5af62f6fafd0d78ef11d2af3efd143a74",
    (300, "lh"): "b19954ab28d67d2327cc433899c3dda60b61453bec6fc47f125959ad25bfbaee",
    (300, "rh"): "4601733fd8e2ba74af09ee6c83f716511172ba1315107fa66189be590044c6eb",
}


def feature(
    feature_id: str,
    display_name: str,
    source: str,
    desc: str,
    space: str,
    resolution: str,
    unit: str,
    interpretation: str,
    source_hemisphere_coverage: str = "bilateral",
) -> dict:
    return {
        "feature_id": feature_id,
        "display_name": display_name,
        "source": source,
        "desc": desc,
        "space": space,
        "resolution": resolution,
        "unit": unit,
        "interpretation": interpretation,
        "source_hemisphere_coverage": source_hemisphere_coverage,
    }


RESOURCES = [
    {
        "resource_id": "pet/synaptic-density",
        "path": "resources/pet/synaptic-density",
        "title": "PET synaptic density",
        "description": "Source-faithful raw-parcellated SV2A PET binding map.",
        "tags": ["draft", "pet", "raw-parcellated", "synaptic-density"],
        "notes": (
            "SV2A binding is treated as a synaptic-density proxy, not as a "
            "neurotransmitter receptor abundance map."
        ),
        "features": [
            feature(
                "sv2a_ucbj",
                "SV2A [11C]UCB-J binding",
                "finnema2016",
                "ucbj",
                "MNI152",
                "1mm",
                "BPnd (dimensionless)",
                "Higher values indicate greater source-map SV2A binding.",
            )
        ],
    },
    {
        "resource_id": "pet/neuroimmune",
        "path": "resources/pet/neuroimmune",
        "title": "PET neuroimmune markers",
        "description": "Source-faithful raw-parcellated TSPO PET binding map.",
        "tags": ["draft", "neuroimmune", "pet", "raw-parcellated"],
        "notes": (
            "TSPO is stored as its own neuroimmune-related molecular feature. "
            "Future COX-1 or other markers must remain separate columns."
        ),
        "features": [
            feature(
                "tspo_pbr28",
                "TSPO [11C]PBR28 binding",
                "lois2018",
                "pbr28",
                "MNI152",
                "2mm",
                "SUVR (dimensionless)",
                "Higher values indicate greater source-map TSPO tracer uptake.",
            )
        ],
    },
    {
        "resource_id": "pet/epigenetic",
        "path": "resources/pet/epigenetic",
        "title": "PET epigenetic markers",
        "description": "Source-faithful raw-parcellated class-I HDAC PET binding map.",
        "tags": ["draft", "epigenetic", "pet", "raw-parcellated"],
        "notes": (
            "Martinostat binding reflects class-I HDAC isoforms 1, 2, and 3; "
            "it is not merged with receptor/transporter PET resources."
        ),
        "features": [
            feature(
                "hdac_class1_martinostat",
                "Class-I HDAC [11C]Martinostat binding",
                "wey2016",
                "martinostat",
                "MNI152",
                "2mm",
                "SUVR (dimensionless)",
                "Higher values indicate greater source-map class-I HDAC binding.",
            )
        ],
    },
    {
        "resource_id": "gradients/functional-connectivity",
        "path": "resources/gradients/functional-connectivity",
        "title": "Functional-connectivity gradients",
        "description": "Margulies diffusion-embedding FC gradients 1 through 10 on atlas nodes.",
        "tags": ["draft", "functional-connectivity", "gradients", "raw-parcellated"],
        "notes": (
            "Component numbers, signs, and source embedding coordinates are preserved. "
            "Gradient signs must not be independently reoriented by atlas."
        ),
        "features": [
            feature(
                f"fcgradient{component:02d}",
                f"FC gradient {component}",
                "margulies2016",
                f"fcgradient{component:02d}",
                "fsLR",
                "32k",
                "diffusion-embedding coordinate (arbitrary units)",
                f"Published functional-connectivity gradient component {component}.",
            )
            for component in range(1, 11)
        ],
    },
    {
        "resource_id": "transcriptomics/gene-expression-pc1",
        "path": "resources/transcriptomics/gene-expression-pc1",
        "title": "Gene-expression principal component 1",
        "description": "Published abagen PC1 of Allen Human Brain Atlas gene expression.",
        "tags": ["draft", "gene-expression", "raw-parcellated", "transcriptomics"],
        "notes": (
            "The upstream abagen PC1 is preserved. Donor aggregation and PCA are not "
            "recomputed, and the component sign is not changed."
        ),
        "features": [
            feature(
                "gene_expression_pc1",
                "Gene-expression PC1",
                "abagen",
                "genepc1",
                "fsaverage",
                "10k",
                "PC score (arbitrary units)",
                "Published PC1 of Allen Human Brain Atlas gene expression.",
            )
        ],
    },
    {
        "resource_id": "microstructure/hcp-s1200",
        "path": "resources/microstructure/hcp-s1200",
        "title": "HCP S1200 cortical microstructure",
        "description": "HCP S1200 cortical thickness and T1w/T2w ratio maps.",
        "tags": ["draft", "hcp", "microstructure", "raw-parcellated"],
        "notes": (
            "Thickness and T1w/T2w ratio are distinct measurements and remain separate "
            "features with their published direction and scale."
        ),
        "features": [
            feature(
                "cortical_thickness",
                "Cortical thickness",
                "hcps1200",
                "thickness",
                "fsLR",
                "32k",
                "mm (source cortical-thickness metric)",
                "Higher values indicate thicker cortex in the source map.",
            ),
            feature(
                "t1w_t2w_ratio",
                "T1w/T2w ratio",
                "hcps1200",
                "myelinmap",
                "fsLR",
                "32k",
                "T1w/T2w ratio (dimensionless)",
                "Higher values indicate a greater source T1w/T2w ratio.",
            ),
        ],
    },
    {
        "resource_id": "physiology/cerebral-metabolism",
        "path": "resources/physiology/cerebral-metabolism",
        "title": "Cerebral perfusion and metabolism",
        "description": "Source-specific CBF, CBV, oxygen-metabolism, and glucose-metabolism maps.",
        "tags": ["draft", "metabolism", "perfusion", "physiology", "raw-parcellated"],
        "notes": (
            "Different studies and physiological measurements are separate features. "
            "They are not treated as replicates or averaged across sources."
        ),
        "features": [
            feature("raichle_cbf", "Cerebral blood flow — Raichle", "raichle", "cbf", "fsLR", "164k", "source scale; unit not specified by neuromaps metadata", "Published Raichle cerebral blood-flow map."),
            feature("raichle_cbv", "Cerebral blood volume — Raichle", "raichle", "cbv", "fsLR", "164k", "source scale; unit not specified by neuromaps metadata", "Published Raichle cerebral blood-volume map."),
            feature("raichle_cmro2", "Oxygen metabolism — Raichle", "raichle", "cmr02", "fsLR", "164k", "source scale; unit not specified by neuromaps metadata", "Published Raichle oxygen-metabolism map."),
            feature("raichle_cmrglc", "Glucose metabolism — Raichle", "raichle", "cmrglc", "fsLR", "164k", "source scale; unit not specified by neuromaps metadata", "Published Raichle glucose-metabolism map."),
            feature("satterthwaite_meancbf", "Mean cerebral blood flow — Satterthwaite", "satterthwaite2014", "meancbf", "MNI152", "1mm", "source scale; unit not specified by neuromaps metadata", "Published Satterthwaite mean cerebral blood-flow map."),
            feature("castrillon_cmrglc", "Glucose metabolism — Castrillon", "castrillon2023", "cmrglc", "MNI152", "3mm", "source scale; unit not specified by neuromaps metadata", "Published Castrillon glucose-metabolism map."),
        ],
    },
    {
        "resource_id": "development/cortical-expansion",
        "resource_version": "0.1.0-draft.2",
        "path": "resources/development/cortical-expansion",
        "title": "Developmental and evolutionary cortical expansion",
        "description": "Source-specific cortical expansion and areal-scaling maps.",
        "tags": ["development", "draft", "evolution", "raw-parcellated"],
        "notes": (
            "Every study and contrast remains a distinct feature. Developmental "
            "expansion, evolutionary expansion, and areal scaling are not averaged. "
            "Draft 2 corrects xu_evoexp on all four atlases. The source files arrived "
            "in R, L order. Draft 1 assigned them by position. Recompute any analyses "
            "that used the earlier xu_evoexp column."
        ),
        "features": [
            feature("hill_devexp", "Developmental expansion — Hill", "hill2010", "devexp", "fsLR", "164k", "source scale; unit not specified by neuromaps metadata", "Published developmental cortical-expansion map.", "right only"),
            feature("hill_evoexp", "Evolutionary expansion — Hill", "hill2010", "evoexp", "fsLR", "164k", "source scale; unit not specified by neuromaps metadata", "Published evolutionary cortical-expansion map.", "right only"),
            feature("xu_evoexp", "Evolutionary expansion — Xu", "xu2020", "evoexp", "fsLR", "32k", "source scale; unit not specified by neuromaps metadata", "Published evolutionary cortical-expansion map."),
            feature("reardon_scaling_hcp", "Areal scaling — HCP", "reardon2018", "scalinghcp", "civet", "41k", "source scale; unit not specified by neuromaps metadata", "Published HCP cortical areal-scaling map."),
            feature("reardon_scaling_nih", "Areal scaling — NIH", "reardon2018", "scalingnih", "civet", "41k", "source scale; unit not specified by neuromaps metadata", "Published NIH cortical areal-scaling map."),
            feature("reardon_scaling_pnc", "Areal scaling — PNC", "reardon2018", "scalingpnc", "civet", "41k", "source scale; unit not specified by neuromaps metadata", "Published PNC cortical areal-scaling map."),
        ],
    },
    {
        "resource_id": "electrophysiology/hcp-meg",
        "path": "resources/electrophysiology/hcp-meg",
        "title": "HCP S1200 MEG cortical features",
        "description": "HCP MEG frequency-band power and intrinsic-timescale maps.",
        "tags": ["draft", "electrophysiology", "hcp", "meg", "raw-parcellated"],
        "notes": (
            "Frequency bands and intrinsic timescale remain separate features. "
            "No cross-band weighting, averaging, or standardization is applied."
        ),
        "features": [
            feature("meg_delta", "MEG delta power (2–4 Hz)", "hcps1200", "megdelta", "fsLR", "4k", "source power scale; unit not specified by neuromaps metadata", "Published HCP delta-band power distribution."),
            feature("meg_theta", "MEG theta power (5–7 Hz)", "hcps1200", "megtheta", "fsLR", "4k", "source power scale; unit not specified by neuromaps metadata", "Published HCP theta-band power distribution."),
            feature("meg_alpha", "MEG alpha power (8–12 Hz)", "hcps1200", "megalpha", "fsLR", "4k", "source power scale; unit not specified by neuromaps metadata", "Published HCP alpha-band power distribution."),
            feature("meg_beta", "MEG beta power (15–29 Hz)", "hcps1200", "megbeta", "fsLR", "4k", "source power scale; unit not specified by neuromaps metadata", "Published HCP beta-band power distribution."),
            feature("meg_gamma1", "MEG low-gamma power (30–59 Hz)", "hcps1200", "meggamma1", "fsLR", "4k", "source power scale; unit not specified by neuromaps metadata", "Published HCP low-gamma power distribution."),
            feature("meg_gamma2", "MEG high-gamma power (60–90 Hz)", "hcps1200", "meggamma2", "fsLR", "4k", "source power scale; unit not specified by neuromaps metadata", "Published HCP high-gamma power distribution."),
            feature("meg_timescale", "MEG intrinsic timescale", "hcps1200", "megtimescale", "fsLR", "4k", "source timescale; unit not specified by neuromaps metadata", "Published HCP MEG intrinsic-timescale map."),
        ],
    },
    {
        "resource_id": "hierarchy/sensory-association-axis",
        "path": "resources/hierarchy/sensory-association-axis",
        "title": "Sensory–association cortical axis",
        "description": "Published sensory–association mean-rank axis on atlas nodes.",
        "tags": ["draft", "hierarchy", "raw-parcellated", "sensory-association"],
        "notes": (
            "The source mean-rank direction and range are preserved. The axis is not "
            "sign-flipped, re-ranked, or standardized by atlas."
        ),
        "features": [
            feature(
                "sensory_association_axis",
                "Sensory–association mean-rank axis",
                "sydnor2021",
                "SAaxis",
                "fsLR",
                "32k",
                "mean rank",
                "Published sensory-to-association cortical rank axis.",
            )
        ],
    },
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    parser.add_argument("--data-dir", type=Path, help="Optional neuromaps data cache")
    return parser.parse_args()


def configure_workbench() -> None:
    if shutil.which("wb_command") is not None:
        return
    portable = Path(
        r"E:\03_tools\ConnectomeWorkbench-v2.2.1\workbench\bin_windows64"
    )
    executable = portable / "wb_command.exe"
    if not executable.exists():
        raise FileNotFoundError(f"Connectome Workbench not found: {executable}")
    os.environ["PATH"] = f"{portable}{os.pathsep}{os.environ['PATH']}"


def read_table(path: Path, delimiter: str) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def write_table(
    path: Path,
    header: list[str],
    rows: list[list[object]],
    delimiter: str,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=delimiter, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(value.rstrip() + "\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def annotation_tuple(spec: dict) -> tuple[str, str, str, str]:
    return (spec["source"], spec["desc"], spec["space"], spec["resolution"])


def annotation_metadata(spec: dict) -> dict:
    key = "res" if spec["space"] == "MNI152" else "den"
    for item in NEUROMAPS_META["annotations"]:
        annot = item["annot"]
        if (
            annot.get("source") == spec["source"]
            and annot.get("desc") == spec["desc"]
            and annot.get("space") == spec["space"]
            and annot.get(key) == spec["resolution"]
        ):
            return item
    raise ValueError(f"Missing neuromaps metadata: {annotation_tuple(spec)}")


def normalize_files(annotation) -> list[Path]:
    if isinstance(annotation, (str, os.PathLike)):
        return [Path(annotation)]
    return [Path(path) for path in annotation]


def image_values(image_or_path) -> np.ndarray:
    image = nib.load(str(image_or_path)) if isinstance(
        image_or_path, (str, os.PathLike)
    ) else image_or_path
    if isinstance(image, nib.spatialimages.SpatialImage):
        return np.asarray(image.get_fdata(), dtype=float)
    return np.asarray(image.agg_data(), dtype=float).squeeze()


def finite_stats(arrays: list[np.ndarray]) -> dict[str, float | int]:
    flat = np.concatenate([np.asarray(array, dtype=float).ravel() for array in arrays])
    finite = np.isfinite(flat)
    if not np.any(finite):
        raise ValueError("Annotation has no finite values")
    return {
        "n_values": int(flat.size),
        "n_nonfinite": int(np.sum(~finite)),
        "min": float(np.min(flat[finite])),
        "max": float(np.max(flat[finite])),
    }


def ordered_surfaces(files: list[Path], hemis: tuple[str, ...]) -> list[Path]:
    """Bind each surface to its anatomical side before any spatial transform."""
    by_side = {}
    for path in files:
        labels = re.findall(r"(?:^|_)hemi-([^_.]+)", path.name)
        if len(labels) != 1 or labels[0] not in hemis or labels[0] in by_side:
            raise ValueError(f"Unexpected or duplicate hemisphere for {hemis}: {path}")
        side = labels[0]
        expected = {"L": "CortexLeft", "R": "CortexRight"}[side]
        image = nib.load(path)
        for obj in (image, *image.darrays):
            structure = obj.meta.get("AnatomicalStructurePrimary")
            if structure and structure != expected:
                raise ValueError(f"Hemisphere conflicts with {structure}: {path}")
        by_side[side] = path
    if set(by_side) != set(hemis):
        raise ValueError(f"Missing hemisphere for {hemis}: {files}")
    return [by_side[side] for side in hemis]


def fetch_and_transform(spec: dict, data_dir: Path | None):
    kwargs = {
        "source": spec["source"],
        "desc": spec["desc"],
        "space": spec["space"],
        "verbose": 0,
    }
    if data_dir is not None:
        kwargs["data_dir"] = data_dir
    if spec["space"] == "MNI152":
        kwargs["res"] = spec["resolution"]
    else:
        kwargs["den"] = spec["resolution"]
    annotation = fetch_annotation(**kwargs)
    source_files = normalize_files(annotation)
    source_hemis = spec["source_hemisphere_coverage"]
    transform_hemi = {"bilateral": ("L", "R"), "right only": ("R",),
                      "left only": ("L",)}[source_hemis]
    available_hemis = {side.lower() + "h" for side in transform_hemi}
    if spec["space"] != "MNI152":
        source_files = ordered_surfaces(source_files, transform_hemi)
        annotation = tuple(map(str, source_files))
    source_stats = finite_stats([image_values(path) for path in source_files])

    if spec["space"] == "MNI152":
        surface = transforms.mni152_to_fsaverage(annotation, "10k", method="linear")
        route = f"MNI152 {spec['resolution']} -> fsaverage 10k (registration fusion, linear)"
    elif spec["space"] == "fsaverage":
        if spec["resolution"] == "10k":
            surface = tuple(nib.load(str(path)) for path in source_files)
            route = "native fsaverage 10k"
        else:
            surface = transforms.fsaverage_to_fsaverage(
                annotation, "10k", hemi=transform_hemi, method="linear"
            )
            route = f"fsaverage {spec['resolution']} -> fsaverage 10k (linear)"
    elif spec["space"] == "fsLR":
        surface = transforms.fslr_to_fsaverage(
            annotation, "10k", hemi=transform_hemi, method="linear"
        )
        route = f"fsLR {spec['resolution']} -> fsaverage 10k (multimodal surface matching, linear)"
    elif spec["space"] == "civet":
        surface = transforms.civet_to_fsaverage(
            annotation, "10k", hemi=transform_hemi, method="linear"
        )
        route = f"CIVET {spec['resolution']} -> fsaverage 10k (surface matching, linear)"
    else:
        raise ValueError(f"Unsupported annotation space: {spec['space']}")

    transformed = [image_values(image).squeeze() for image in surface]
    if available_hemis == {"lh", "rh"}:
        if len(transformed) != 2:
            raise ValueError(f"Expected bilateral files for {spec['feature_id']}")
        left, right = transformed
    else:
        if len(transformed) != 1:
            raise ValueError(f"Expected one hemisphere for {spec['feature_id']}")
        missing = np.full(10_242, np.nan, dtype=float)
        left, right = (
            (transformed[0], missing)
            if available_hemis == {"lh"}
            else (missing, transformed[0])
        )
        route += f"; source {source_hemis} (unavailable hemisphere retained as missing)"
    if left.size != 10_242 or right.size != 10_242:
        raise ValueError(
            f"Expected 10,242 vertices per hemisphere for {spec['feature_id']}"
        )
    surface_stats = finite_stats([left, right])
    return (
        {"lh": left, "rh": right, "available_hemis": available_hemis},
        source_files,
        source_stats,
        surface_stats,
        route,
    )


def nanmean_reducer(values, weights) -> float:
    del weights
    if not np.isfinite(values).any():
        return math.nan
    return float(np.nanmean(values))


def load_atlases(repo: Path) -> dict[str, dict]:
    atlases: dict[str, dict] = {}
    dk_nodes = read_table(repo / "atlases/dk68/nodes.tsv", "\t")
    atlases["dk68"] = {
        "node_ids": [row["node_id"] for row in dk_nodes],
        "node_hemispheres": [row["hemisphere"] for row in dk_nodes],
        "kind": "dk68",
    }
    asset_dir = repo / "tools/neuromaps_raw_assets/schaefer-fsaverage5"
    for resolution in SCHAEFER_RESOLUTIONS:
        atlas_id = f"schaefer{resolution}-7net"
        nodes = read_table(repo / f"atlases/{atlas_id}/nodes.tsv", "\t")
        hemispheres = {}
        observed_names = []
        for hemi in ("lh", "rh"):
            path = asset_dir / (
                f"{hemi}.Schaefer2018_{resolution}Parcels_7Networks_order.annot"
            )
            digest = sha256(path)
            if digest != EXPECTED_ANNOT_SHA256[(resolution, hemi)]:
                raise ValueError(f"Unexpected Schaefer atlas hash: {path}")
            labels, _, names_bytes = fsio.read_annot(path)
            names = [name.decode("utf-8") for name in names_bytes]
            parcel_names = [
                name for name in names
                if "Background" not in name and "Medial_Wall" not in name
            ]
            observed_names.extend(parcel_names)
            hemispheres[hemi] = {
                "labels": labels,
                "name_to_index": {name: index for index, name in enumerate(names)},
            }
        expected_names = [row["label"] for row in nodes]
        if observed_names != expected_names:
            raise ValueError(f"{atlas_id} surface labels do not match node order")
        atlases[atlas_id] = {
            "node_ids": [row["node_id"] for row in nodes],
            "node_hemispheres": [row["hemisphere"] for row in nodes],
            "label_names": expected_names,
            "hemispheres": hemispheres,
            "kind": "schaefer",
        }
    return atlases


def parcellate(surface: dict[str, np.ndarray], atlas: dict) -> np.ndarray:
    if atlas["kind"] == "dk68":
        values = np.concatenate([surface["lh"], surface["rh"]])
        parcels = surface_to_parcel(
            values,
            "aparc_fsa5",
            red_op=nanmean_reducer,
        )
        parcels = np.delete(parcels, [0, 4, 39])
    else:
        parcel_values = []
        for label_name in atlas["label_names"]:
            hemi = "lh" if label_name.startswith("7Networks_LH_") else "rh"
            hemi_atlas = atlas["hemispheres"][hemi]
            label_index = hemi_atlas["name_to_index"][label_name]
            mask = hemi_atlas["labels"] == label_index
            values = surface[hemi][mask]
            if not np.isfinite(values).any():
                parcel_values.append(math.nan)
            else:
                parcel_values.append(float(np.nanmean(values)))
        parcels = np.asarray(parcel_values, dtype=float)
    if parcels.size != len(atlas["node_ids"]):
        raise ValueError("Parcellation returned an unexpected number of values")
    expected_finite = np.asarray([
        hemisphere.lower() in surface["available_hemis"]
        for hemisphere in atlas["node_hemispheres"]
    ])
    if not np.isfinite(parcels[expected_finite]).all():
        raise ValueError("Parcellation produced a non-finite available parcel value")
    if np.isfinite(parcels[~expected_finite]).any():
        raise ValueError("Parcellation populated a source-unavailable hemisphere")
    return parcels


def metadata_row(spec: dict, item: dict, source_files: list[Path]) -> list[object]:
    demographics = item.get("demographics", {})
    license_info = item.get("license", {})
    references = [
        ref for ref in item.get("refs", {}).get("primary", []) if ref.get("bibkey")
    ]
    return [
        spec["feature_id"],
        spec["source"],
        spec["desc"],
        spec["space"],
        "res" if spec["space"] == "MNI152" else "den",
        spec["resolution"],
        item["full_desc"],
        demographics.get("N", ""),
        demographics.get("age", ""),
        license_info.get("type", "not specified in neuromaps metadata"),
        license_info.get("url", ""),
        "; ".join(ref["bibkey"] for ref in references),
        " || ".join(ref["citation"] for ref in references),
        "; ".join(path.name for path in source_files),
        "; ".join(sha256(path) for path in source_files),
    ]


def feature_table_rows(features: list[dict]) -> list[list[str]]:
    return [
        [
            spec["feature_id"],
            spec["display_name"],
            spec["unit"],
            spec["source"],
            "/".join(annotation_tuple(spec)),
            spec["source_hemisphere_coverage"],
            spec["interpretation"],
        ]
        for spec in features
    ]


def build_readme(
    resource_spec: dict,
    metadata: dict[str, dict],
    ranges: dict[str, dict[str, tuple[float, float, int]]],
) -> str:
    source_rows = []
    citations: dict[str, str] = {}
    for spec in resource_spec["features"]:
        item = metadata[spec["feature_id"]]
        demographics = item.get("demographics", {})
        source_rows.append(
            "| {feature_id} | `{source}/{desc} [{space},{resolution}]` | {description} | "
            "{unit} | {coverage} | {sample} |".format(
                feature_id=spec["feature_id"],
                source=spec["source"],
                desc=spec["desc"],
                space=spec["space"],
                resolution=spec["resolution"],
                description=item["full_desc"],
                unit=spec["unit"],
                coverage=spec["source_hemisphere_coverage"],
                sample=demographics.get("N") or "not reported",
            )
        )
        for ref in item.get("refs", {}).get("primary", []):
            if ref.get("bibkey"):
                citations[ref["bibkey"]] = ref["citation"]

    range_rows = []
    for atlas_id in ATLAS_IDS:
        values = ranges[atlas_id]
        global_min = min(value[0] for value in values.values())
        global_max = max(value[1] for value in values.values())
        missing = sum(value[2] for value in values.values())
        range_rows.append(
            f"| `{atlas_id}` | {len(values)} | {missing} | `{global_min:.8g}` | `{global_max:.8g}` |"
        )
    citation_rows = [f"- `{key}` — {value}" for key, value in citations.items()]

    return f"""# {resource_spec['title']}

This draft node-feature resource contains {len(resource_spec['features'])}
source-faithful neuromaps annotation(s), parcellated independently to DK68 and the
Schaefer 100/200/300 7-network atlases.

“Raw” means raw-parcellated: annotation values and signs are retained without
clipping, z-scoring, min-max scaling, ranking, sign flipping, or aggregation across
features. Coordinate transformation and parcel-wise averaging are necessary spatial
operations and are fully recorded in provenance.

## Feature sources and semantics

| Feature ID | Frozen neuromaps tuple | Published meaning | Retained scale/unit | Hemisphere coverage | N |
|---|---|---|---|---|---:|
{chr(10).join(source_rows)}

{resource_spec['notes']}

Neuromaps is the access and transformation layer; each original annotation paper must
also be cited. The inventory was frozen with neuromaps `{neuromaps.__version__}`.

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
{chr(10).join(range_rows)}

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
{chr(10).join(citation_rows)}
"""


def build_provenance_readme() -> str:
    return """# Provenance

`source_annotations.csv` freezes the annotation tuple, published description,
demographics, upstream license metadata, primary references, downloaded filenames,
and source-file SHA-256 hashes.

`processing_audit.csv` records the exact native-to-fsaverage10k route, interpolation,
native and transformed value diagnostics, non-finite counts, and final range for each
atlas. Non-finite surface vertices are excluded only during parcel averaging; the
build fails if an available-hemisphere parcel lacks finite data. A hemisphere absent
from the upstream annotation remains explicitly missing and is never mirrored.

No clipping, z-scoring, min-max scaling, ranking, sign flipping, or cross-annotation
aggregation is performed. Changing an input tuple, interpolation, transform route,
atlas asset, parcel statistic, feature order, or node order requires a new resource
version.
"""


def build_build_readme() -> str:
    return """# Build

This resource is generated by the repository-level raw neuromaps builder. Run from
the repository root:

```powershell
python tools/build_neuromaps_raw_resources.py
```

The build requires neuromaps, NumPy, Nibabel, ENIGMA Toolbox, and Connectome
Workbench. `config.json` freezes the resource-specific annotation tuples and feature
semantics, exact software versions, Schaefer source commit, and atlas-asset hashes used
by the shared builder.
"""


def build_resource(
    repo: Path,
    resource_spec: dict,
    atlases: dict[str, dict],
    data_dir: Path | None,
) -> dict:
    resource = repo / resource_spec["path"]
    resource_version = resource_spec.get("resource_version", RESOURCE_VERSION)
    feature_values: dict[str, dict[str, np.ndarray]] = {
        atlas_id: {} for atlas_id in ATLAS_IDS
    }
    metadata_items: dict[str, dict] = {}
    source_rows = []
    audit_rows = []
    ranges: dict[str, dict[str, tuple[float, float, int]]] = {
        atlas_id: {} for atlas_id in ATLAS_IDS
    }

    for index, spec in enumerate(resource_spec["features"], start=1):
        print(
            f"[{resource_spec['resource_id']} {index}/{len(resource_spec['features'])}] "
            f"{spec['source']}/{spec['desc']} {spec['space']} {spec['resolution']}",
            flush=True,
        )
        item = annotation_metadata(spec)
        metadata_items[spec["feature_id"]] = item
        surface, source_files, native_stats, surface_stats, route = fetch_and_transform(
            spec, data_dir
        )
        source_rows.append(metadata_row(spec, item, source_files))
        parcel_stats = {}
        for atlas_id in ATLAS_IDS:
            values = parcellate(surface, atlases[atlas_id])
            feature_values[atlas_id][spec["feature_id"]] = values
            parcel_stats[atlas_id] = (
                float(np.nanmin(values)),
                float(np.nanmax(values)),
                int(np.sum(~np.isfinite(values))),
            )
            ranges[atlas_id][spec["feature_id"]] = parcel_stats[atlas_id]
        audit_rows.append(
            [
                spec["feature_id"],
                spec["source"],
                spec["desc"],
                spec["space"],
                spec["resolution"],
                spec["source_hemisphere_coverage"],
                route,
                "linear for transformed continuous maps; none for native fsaverage10k",
                native_stats["n_values"],
                native_stats["n_nonfinite"],
                repr(native_stats["min"]),
                repr(native_stats["max"]),
                surface_stats["n_values"],
                surface_stats["n_nonfinite"],
                repr(surface_stats["min"]),
                repr(surface_stats["max"]),
                *[
                    value
                    for atlas_id in ATLAS_IDS
                    for value in (
                        repr(parcel_stats[atlas_id][0]),
                        repr(parcel_stats[atlas_id][1]),
                        parcel_stats[atlas_id][2],
                    )
                ],
            ]
        )

    feature_ids = [spec["feature_id"] for spec in resource_spec["features"]]
    write_table(
        resource / "features.tsv",
        [
            "feature_id",
            "display_name",
            "unit",
            "source",
            "annotation_tuple",
            "source_hemisphere_coverage",
            "interpretation",
        ],
        feature_table_rows(resource_spec["features"]),
        "\t",
    )
    for atlas_id in ATLAS_IDS:
        node_ids = atlases[atlas_id]["node_ids"]
        rows = [
            [
                node_id,
                *[
                    (
                        repr(float(feature_values[atlas_id][feature_id][row_index]))
                        if np.isfinite(feature_values[atlas_id][feature_id][row_index])
                        else ""
                    )
                    for feature_id in feature_ids
                ],
            ]
            for row_index, node_id in enumerate(node_ids)
        ]
        write_table(
            resource / f"data/{atlas_id}.node_features.csv",
            ["node_id", *feature_ids],
            rows,
            ",",
        )

    write_table(
        resource / "provenance/source_annotations.csv",
        [
            "feature_id",
            "source",
            "desc",
            "space",
            "resolution_key",
            "resolution",
            "full_description",
            "N",
            "age",
            "license_type",
            "license_url",
            "primary_bibkeys",
            "primary_citations",
            "source_files",
            "source_sha256",
        ],
        source_rows,
        ",",
    )
    audit_header = [
        "feature_id",
        "source",
        "desc",
        "native_space",
        "native_resolution",
        "source_hemisphere_coverage",
        "transform_route",
        "interpolation",
        "native_n_values",
        "native_n_nonfinite",
        "native_min",
        "native_max",
        "fsaverage10k_n_values",
        "fsaverage10k_n_nonfinite",
        "fsaverage10k_min",
        "fsaverage10k_max",
    ]
    for atlas_id in ATLAS_IDS:
        audit_header.extend([
            f"{atlas_id}_min",
            f"{atlas_id}_max",
            f"{atlas_id}_n_missing",
        ])
    write_table(
        resource / "provenance/processing_audit.csv",
        audit_header,
        audit_rows,
        ",",
    )
    write_text(resource / "provenance/README.md", build_provenance_readme())
    write_text(resource / "build/README.md", build_build_readme())
    write_json(
        resource / "build/config.json",
        {
            "resource_id": resource_spec["resource_id"],
            "resource_version": resource_version,
            "processing": "raw-parcellated",
            "target_space": "fsaverage",
            "target_density": "10k",
            "parcel_statistic": "mean of finite vertices",
            "cbig_schaefer_commit": CBIG_COMMIT,
            "schaefer_annot_sha256": {
                f"schaefer{resolution}_{hemi}": digest
                for (resolution, hemi), digest in EXPECTED_ANNOT_SHA256.items()
            },
            "software": {
                "python": sys.version.split()[0],
                "neuromaps": neuromaps.__version__,
                "numpy": np.__version__,
                "nibabel": nib.__version__,
                "enigmatoolbox": package_version("enigmatoolbox"),
                "connectome_workbench": "2.2.1",
            },
            "features": resource_spec["features"],
        },
    )
    write_text(
        resource / "README.md",
        build_readme(resource_spec, metadata_items, ranges),
    )

    checksum_paths = [
        "features.tsv",
        *[f"data/{atlas_id}.node_features.csv" for atlas_id in ATLAS_IDS],
        "provenance/source_annotations.csv",
        "provenance/processing_audit.csv",
        "build/config.json",
    ]
    manifest = {
        "$schema": "../../../schemas/resource.schema.json",
        "schema_version": "1.0.0",
        "resource_id": resource_spec["resource_id"],
        "resource_version": resource_version,
        "kind": "node_features",
        "title": resource_spec["title"],
        "description": resource_spec["description"],
        "features_file": "features.tsv",
        "atlases": {
            atlas_id: f"data/{atlas_id}.node_features.csv"
            for atlas_id in ATLAS_IDS
        },
        "license": "Draft: upstream redistribution terms require review; see provenance/README.md",
        "citations": "See README.md and provenance/source_annotations.csv",
        "checksums": {
            name: sha256(resource / name) for name in checksum_paths
        },
    }
    write_json(resource / "resource.json", manifest)
    return {
        "resource_id": manifest["resource_id"],
        "resource_version": resource_version,
        "kind": "node_features",
        "path": f"{resource_spec['path']}/resource.json",
        "atlases": list(ATLAS_IDS),
        "tags": resource_spec["tags"],
    }


def main() -> None:
    args = parse_args()
    repo = args.repo_root.resolve()
    data_dir = args.data_dir.resolve() if args.data_dir is not None else None
    configure_workbench()

    expected = {
        annotation_tuple(spec)
        for resource in RESOURCES
        for spec in resource["features"]
    }
    observed = set(available_annotations())
    missing = sorted(expected - observed)
    if missing:
        raise ValueError(f"Frozen annotations unavailable in neuromaps: {missing}")
    if len(expected) != 36:
        raise ValueError(f"Expected 36 unique annotations, found {len(expected)}")

    atlases = load_atlases(repo)
    entries = [
        build_resource(repo, resource, atlases, data_dir) for resource in RESOURCES
    ]

    registry_path = repo / "registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    built_ids = {entry["resource_id"] for entry in entries}
    registry["resources"] = [
        entry
        for entry in registry["resources"]
        if entry["resource_id"] not in built_ids
    ]
    registry["resources"].extend(entries)
    registry["resources"].sort(key=lambda entry: entry["resource_id"])
    registry["registry_version"] = REGISTRY_VERSION
    write_json(registry_path, registry)
    print(
        f"Built {len(entries)} raw-parcellated resources from {len(expected)} "
        "annotations across 4 atlases."
    )


if __name__ == "__main__":
    main()
