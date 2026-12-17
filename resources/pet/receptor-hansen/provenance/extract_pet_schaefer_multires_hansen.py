"""Extract Hansen-style PET maps for Schaefer 100/200/300 cortical parcels.

Every retained PET annotation is transformed to fsaverage10k, parcellated
independently at each Schaefer resolution without negative-value clipping,
z-standardized across parcels, sample-size weighted within target, and finally
z-standardized again. Output rows are validated against the exact cortical node
order used by the local 4S156/4S256/4S356 FC and MSN analyses.
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import shutil

import nibabel.freesurfer.io as fsio
import numpy as np
import pandas as pd
from neuromaps import transforms
from neuromaps.datasets import fetch_annotation
from scipy.stats import zscore


SCRIPT_DIR = Path(__file__).resolve().parent
LOCAL_METADATA = SCRIPT_DIR / "pet_annotations_input.csv"
PARENT_METADATA = SCRIPT_DIR.parent / "pet_annotations_input.csv"
ATLAS_DIR = SCRIPT_DIR / "atlases" / "fsaverage5"
NODE_DIR = SCRIPT_DIR / "node_annotations"
PORTABLE_WORKBENCH_BIN = Path(
    r"E:\03_tools\ConnectomeWorkbench-v2.2.1\workbench\bin_windows64"
)

META_COLUMNS = ["Transmitter", "Source", "Desc", "Space", "Res", "total_n"]
TARGET_ORDER = [
    "5-HT1a", "5-HT1b", "5-HT2a", "5-HT4", "5-HT6", "5-HTT",
    "a4b2", "CB1", "D1", "D2", "DAT", "GABAa", "H3", "KOR",
    "M1", "mGluR5", "MOR", "NET", "VAChT",
]
RESOLUTIONS = {
    100: {"four_s": "4S156Parcels", "edges": 4_950},
    200: {"four_s": "4S256Parcels", "edges": 19_900},
    300: {"four_s": "4S356Parcels", "edges": 44_850},
}
CBIG_COMMIT = "d1454a611f7de10a3b36665e6fbb3fb6c770d140"
EXPECTED_ANNOT_SHA256 = {
    (100, "lh"): "b19c45830f473c802db40171d6af745950edccd614d58f1cf5a25d1b2aa6adce",
    (100, "rh"): "49f7fa5960baca9b291557499a125eb242f3dd17001cc41e5d345d69d3f30c86",
    (200, "lh"): "6c2d0e6e85841f9031f4193a9ceaca34023857c9aaf68538801d78b1ec367b5f",
    (200, "rh"): "19641a1d2b3001c6159383e27aad72d5af62f6fafd0d78ef11d2af3efd143a74",
    (300, "lh"): "b19954ab28d67d2327cc433899c3dda60b61453bec6fc47f125959ad25bfbaee",
    (300, "rh"): "4601733fd8e2ba74af09ee6c83f716511172ba1315107fa66189be590044c6eb",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, help="Optional PET metadata CSV")
    parser.add_argument("--output-dir", type=Path, default=SCRIPT_DIR)
    return parser.parse_args()


def configure_workbench() -> None:
    if shutil.which("wb_command") is not None:
        return
    executable = PORTABLE_WORKBENCH_BIN / "wb_command.exe"
    if not executable.exists():
        raise FileNotFoundError(f"Connectome Workbench not found: {executable}")
    os.environ["PATH"] = f"{PORTABLE_WORKBENCH_BIN}{os.pathsep}{os.environ['PATH']}"


def load_metadata(path: Path | None, output_dir: Path) -> pd.DataFrame:
    source = path or (LOCAL_METADATA if LOCAL_METADATA.exists() else PARENT_METADATA)
    if not source.exists():
        raise FileNotFoundError(f"PET metadata source not found: {source}")
    metadata = pd.read_csv(source)
    missing = [column for column in META_COLUMNS if column not in metadata.columns]
    if missing:
        raise ValueError(f"Metadata is missing required columns: {missing}")
    metadata = metadata[META_COLUMNS].drop_duplicates().reset_index(drop=True)
    metadata["total_n"] = pd.to_numeric(metadata["total_n"], errors="raise")
    if (metadata["total_n"] <= 0).any():
        raise ValueError("All total_n values must be positive")
    metadata.to_csv(output_dir / LOCAL_METADATA.name, index=False)
    return metadata


def select_annotations(metadata: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    audit = metadata.copy()
    audit["Status"] = "included"
    audit["Reason"] = "only_available_representation"
    keys = ["Transmitter", "Source", "Desc"]
    for _, indices in audit.groupby(keys, sort=False).groups.items():
        indices = list(indices)
        spaces = set(audit.loc[indices, "Space"])
        if "fsaverage" in spaces and "MNI152" in spaces:
            if (audit.loc[indices, "Space"] == "fsaverage").sum() != 1:
                raise ValueError(
                    "Expected exactly one fsaverage representation for "
                    f"{audit.loc[indices[0], keys].to_dict()}"
                )
            audit.loc[indices, "Reason"] = "preferred_native_surface_representation"
            drop_indices = [i for i in indices if audit.at[i, "Space"] == "MNI152"]
            audit.loc[drop_indices, "Status"] = "excluded"
            audit.loc[drop_indices, "Reason"] = (
                "alternate_MNI152_representation_excluded_fsaverage_available"
            )
    selected = audit.loc[audit["Status"] == "included", META_COLUMNS].reset_index(drop=True)
    return selected, audit


def fetch_fsaverage10k(row: pd.Series):
    kwargs = {
        "source": row["Source"],
        "desc": row["Desc"],
        "space": row["Space"],
        "verbose": 0,
    }
    if row["Space"] == "fsaverage":
        kwargs["den"] = row["Res"]
    elif row["Space"] == "MNI152":
        kwargs["res"] = row["Res"]
    else:
        raise ValueError(f"Unsupported annotation space: {row['Space']}")
    annotation = fetch_annotation(**kwargs)
    if row["Space"] == "MNI152":
        return transforms.mni152_to_fsaverage(annotation, "10k")
    if row["Res"] == "10k":
        return annotation
    return transforms.fsaverage_to_fsaverage(annotation, "10k")


def annot_path(resolution: int, hemi: str) -> Path:
    return ATLAS_DIR / f"{hemi}.Schaefer2018_{resolution}Parcels_7Networks_order.annot"


def load_atlases() -> tuple[dict[int, dict], pd.DataFrame]:
    atlases: dict[int, dict] = {}
    audit_rows: list[dict] = []
    for resolution, specification in RESOLUTIONS.items():
        node_path = NODE_DIR / f"{specification['four_s']}_cortical_node_annotation.tsv"
        nodes = pd.read_csv(node_path, sep="\t", keep_default_na=False)
        if len(nodes) != resolution:
            raise ValueError(f"{node_path}: expected {resolution} cortical nodes")
        if nodes["index"].astype(int).tolist() != list(range(1, resolution + 1)):
            raise ValueError(f"{node_path}: node indices are not in matrix order")

        hemisphere_data = {}
        observed_names: list[str] = []
        for hemi in ("lh", "rh"):
            path = annot_path(resolution, hemi)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != EXPECTED_ANNOT_SHA256[(resolution, hemi)]:
                raise ValueError(f"Unexpected SHA256 for {path}: {digest}")
            labels, _, names_bytes = fsio.read_annot(path)
            names = [name.decode("utf-8") for name in names_bytes]
            parcel_names = [
                name for name in names
                if "Background" not in name and "Medial_Wall" not in name
            ]
            observed_names.extend(parcel_names)
            hemisphere_data[hemi] = {
                "labels": labels,
                "name_to_index": {name: index for index, name in enumerate(names)},
            }
            audit_rows.append(
                {
                    "Resolution": resolution,
                    "FourSAtlas": specification["four_s"],
                    "Hemisphere": hemi,
                    "AnnotFile": path.name,
                    "CBIGCommit": CBIG_COMMIT,
                    "SHA256": digest,
                    "Vertices": len(labels),
                    "CorticalParcels": len(parcel_names),
                    "ExpectedEdges": specification["edges"],
                }
            )

        expected_names = nodes["label_7network"].astype(str).tolist()
        if observed_names != expected_names:
            raise ValueError(
                f"Schaefer{resolution} annotation order does not match FC/MSN nodes"
            )
        if resolution * (resolution - 1) // 2 != specification["edges"]:
            raise ValueError(f"Incorrect expected edge count for {resolution}")
        atlases[resolution] = {"nodes": nodes, "hemispheres": hemisphere_data}
    return atlases, pd.DataFrame(audit_rows)


def surface_without_clipping(surface) -> tuple[dict[str, np.ndarray], dict[str, float | int]]:
    left, right = surface
    values = {
        "lh": np.asarray(left.agg_data(), dtype=float).squeeze(),
        "rh": np.asarray(right.agg_data(), dtype=float).squeeze(),
    }
    if any(array.size != 10_242 for array in values.values()):
        raise ValueError("Expected 10,242 fsaverage5 vertices per hemisphere")
    concatenated = np.concatenate([values["lh"], values["rh"]])
    diagnostics = {
        "negative_vertices_retained": int(np.sum(concatenated < 0)),
        "vertex_min": float(np.min(concatenated)),
        "vertex_max": float(np.max(concatenated)),
    }
    return values, diagnostics


def parcellate_surface(surface: dict[str, np.ndarray], atlas: dict) -> np.ndarray:
    values = []
    for row in atlas["nodes"].itertuples(index=False):
        label_name = str(row.label_7network)
        hemi = "lh" if label_name.startswith("7Networks_LH_") else "rh"
        hemi_atlas = atlas["hemispheres"][hemi]
        label_index = hemi_atlas["name_to_index"].get(label_name)
        if label_index is None:
            raise ValueError(f"Missing surface label: {label_name}")
        mask = hemi_atlas["labels"] == label_index
        if not np.any(mask):
            raise ValueError(f"Surface label has no vertices: {label_name}")
        values.append(float(np.mean(surface[hemi][mask])))
    result = np.asarray(values, dtype=float)
    if not np.isfinite(result).all():
        raise ValueError("Parcellation produced non-finite values")
    return result


def standardize(values: np.ndarray) -> np.ndarray:
    standardized = zscore(np.asarray(values, dtype=float), ddof=0)
    if not np.isfinite(standardized).all():
        raise ValueError("Z-scoring produced non-finite values")
    return standardized


def build_outputs(selected: pd.DataFrame, atlases: dict[int, dict]):
    raw_rows = {resolution: [] for resolution in RESOLUTIONS}
    z_rows = {resolution: [] for resolution in RESOLUTIONS}
    processing_rows: list[dict] = []

    for index, row in selected.iterrows():
        print(
            f"[{index + 1:02d}/{len(selected):02d}] "
            f"{row['Transmitter']} | {row['Source']} | {row['Desc']} | "
            f"{row['Space']} {row['Res']}",
            flush=True,
        )
        surface, diagnostics = surface_without_clipping(fetch_fsaverage10k(row))
        metadata = row[META_COLUMNS].to_dict()
        processing_record = metadata | diagnostics
        for resolution, atlas in atlases.items():
            node_names = atlas["nodes"]["label"].astype(str).tolist()
            raw = parcellate_surface(surface, atlas)
            standardized = standardize(raw)
            raw_rows[resolution].append(metadata | dict(zip(node_names, raw)))
            z_rows[resolution].append(metadata | dict(zip(node_names, standardized)))
            processing_record[f"Schaefer{resolution}_parcel_min"] = float(raw.min())
            processing_record[f"Schaefer{resolution}_parcel_max"] = float(raw.max())
        processing_rows.append(processing_record)

    return (
        {resolution: pd.DataFrame(rows) for resolution, rows in raw_rows.items()},
        {resolution: pd.DataFrame(rows) for resolution, rows in z_rows.items()},
        pd.DataFrame(processing_rows),
    )


def node_metadata(nodes: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "MatrixIndex": nodes["index"].astype(int),
            "NodeName": nodes["label"].astype(str),
            "Label7Network": nodes["label_7network"].astype(str),
            "Hemisphere": nodes["label"].astype(str).str[:2],
            "Network": nodes["network_label"].astype(str),
        }
    )


def aggregate_targets(
    long_z: pd.DataFrame,
    nodes: pd.DataFrame,
    processing_audit: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    node_names = nodes["label"].astype(str).tolist()
    if set(long_z["Transmitter"]) != set(TARGET_ORDER):
        raise ValueError("Observed PET targets do not match the frozen target order")

    pre_final = node_metadata(nodes)
    final = node_metadata(nodes)
    weighting_rows = []
    for target in TARGET_ORDER:
        target_rows = long_z.loc[long_z["Transmitter"] == target]
        weights = target_rows["total_n"].to_numpy(dtype=float)
        values = target_rows[node_names].to_numpy(dtype=float)
        weighted = np.average(values, weights=weights, axis=0)
        pre_final[target] = weighted
        final[target] = standardize(weighted)
        weighting_rows.append(
            {
                "Transmitter": target,
                "n_independent_maps": len(target_rows),
                "total_weight": float(weights.sum()),
                "included_datasets": "; ".join(
                    f"{r.Source}:{r.Desc}:{r.Space}:{r.Res}:N={r.total_n:g}"
                    for r in target_rows.itertuples(index=False)
                ),
                "negative_vertices_retained_total": int(
                    processing_audit.loc[
                        processing_audit["Transmitter"] == target,
                        "negative_vertices_retained",
                    ].sum()
                ),
            }
        )
    return pre_final, final, pd.DataFrame(weighting_rows)


def verify(
    long_z: dict[int, pd.DataFrame],
    pre_final: dict[int, pd.DataFrame],
    final: dict[int, pd.DataFrame],
    atlases: dict[int, dict],
) -> None:
    for resolution, atlas in atlases.items():
        nodes = atlas["nodes"]
        node_names = nodes["label"].astype(str).tolist()
        study_values = long_z[resolution][node_names].to_numpy(dtype=float)
        final_values = final[resolution][TARGET_ORDER].to_numpy(dtype=float)
        if long_z[resolution].shape != (37, resolution + len(META_COLUMNS)):
            raise ValueError(f"Unexpected Schaefer{resolution} long-table shape")
        expected_final_shape = (resolution, len(TARGET_ORDER) + 5)
        if pre_final[resolution].shape != expected_final_shape:
            raise ValueError(f"Unexpected Schaefer{resolution} pre-final shape")
        if final[resolution].shape != expected_final_shape:
            raise ValueError(f"Unexpected Schaefer{resolution} final shape")
        if not np.allclose(study_values.mean(axis=1), 0, atol=1e-10):
            raise ValueError(f"Schaefer{resolution}: study means are not zero")
        if not np.allclose(study_values.std(axis=1, ddof=0), 1, atol=1e-10):
            raise ValueError(f"Schaefer{resolution}: study SDs are not one")
        if not np.allclose(final_values.mean(axis=0), 0, atol=1e-10):
            raise ValueError(f"Schaefer{resolution}: final means are not zero")
        if not np.allclose(final_values.std(axis=0, ddof=0), 1, atol=1e-10):
            raise ValueError(f"Schaefer{resolution}: final SDs are not one")
        if final[resolution]["NodeName"].tolist() != node_names:
            raise ValueError(f"Schaefer{resolution}: final node order mismatch")


def main() -> None:
    args = parse_args()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    configure_workbench()

    metadata = load_metadata(args.metadata, output_dir)
    selected, selection_audit = select_annotations(metadata)
    atlases, atlas_audit = load_atlases()
    long_raw, long_z, processing_audit = build_outputs(selected, atlases)

    pre_final = {}
    final = {}
    weighting_audit = None
    for resolution, atlas in atlases.items():
        pre_final[resolution], final[resolution], current_weights = aggregate_targets(
            long_z[resolution], atlas["nodes"], processing_audit
        )
        if weighting_audit is None:
            weighting_audit = current_weights
        elif not weighting_audit.equals(current_weights):
            raise ValueError("Weighting audit differs across resolutions")
    verify(long_z, pre_final, final, atlases)

    selection_audit.to_csv(
        output_dir / "PET_Schaefer_multires_selection_audit.csv", index=False
    )
    processing_audit.to_csv(
        output_dir / "PET_Schaefer_multires_processing_audit.csv", index=False
    )
    atlas_audit.to_csv(
        output_dir / "PET_Schaefer_multires_atlas_alignment_audit.csv", index=False
    )
    weighting_audit.to_csv(
        output_dir / "PET_Schaefer_multires_weighting_audit.csv", index=False
    )
    for resolution in RESOLUTIONS:
        long_raw[resolution].to_csv(
            output_dir / f"PET_Schaefer{resolution}_long_raw_no_clipping.csv",
            index=False,
        )
        long_z[resolution].to_csv(
            output_dir / f"PET_Schaefer{resolution}_long_zscored.csv",
            index=False,
        )
        pre_final[resolution].to_csv(
            output_dir / f"PET_Schaefer{resolution}_Hansen_style_weighted_pre_final_z.csv",
            index=False,
        )
        final[resolution].to_csv(
            output_dir / f"PET_Schaefer{resolution}_Hansen_style_final_zscored.csv",
            index=False,
        )

    print("\nVerification passed")
    print(f"Input annotations: {len(metadata)}")
    print(f"Included independent maps: {len(selected)}")
    print(f"Excluded alternate-space duplicates: {len(metadata) - len(selected)}")
    print(
        "Negative vertices retained: "
        f"{processing_audit['negative_vertices_retained'].sum()}"
    )
    for resolution, specification in RESOLUTIONS.items():
        print(
            f"{specification['four_s']}: {resolution} cortical nodes, "
            f"{specification['edges']} unique undirected edges, 19 PET targets"
        )
    print(f"Output directory: {output_dir}")


if __name__ == "__main__":
    main()
