"""Build a DK68 PET receptor/transporter matrix using a Hansen-style pipeline.

Pipeline
--------
1. Prefer a provided fsaverage annotation when the same biological dataset is
   also available in MNI152; transform MNI152 only when no surface version exists.
2. Resample all cortical maps to fsaverage 10k density.
3. Parcellate to DK68 without clipping negative values.
4. Z-score every independent parcellated map across the 68 regions.
5. Combine maps for the same target with sample-size weights.
6. Z-score each final target map across regions for the analysis-ready matrix.

The default metadata snapshot is created from the earlier saved long-form PET
table on the first run, then reused locally for reproducibility.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil

import numpy as np
import pandas as pd
from scipy.stats import zscore
from neuromaps.datasets import fetch_annotation
from neuromaps import transforms
from enigmatoolbox.datasets import load_summary_stats
from enigmatoolbox.utils.parcellation import surface_to_parcel


SCRIPT_DIR = Path(__file__).resolve().parent
LOCAL_METADATA = SCRIPT_DIR / "pet_annotations_input.csv"
LEGACY_LONG = Path(
    r"E:\01_project\Structural_subtype_new\Cue_res\PET_analysis\PET_DK68_parcellated_long.csv"
)
PORTABLE_WORKBENCH_BIN = Path(
    r"E:\03_tools\ConnectomeWorkbench-v2.2.1\workbench\bin_windows64"
)

TARGET_ORDER = [
    "5-HT1a", "5-HT1b", "5-HT2a", "5-HT4", "5-HT6", "5-HTT",
    "a4b2", "CB1", "D1", "D2", "DAT", "GABAa", "H3", "KOR",
    "M1", "mGluR5", "MOR", "NET", "VAChT",
]

META_COLUMNS = ["Transmitter", "Source", "Desc", "Space", "Res", "total_n"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--metadata",
        type=Path,
        help="CSV with columns: Transmitter, Source, Desc, Space, Res, total_n",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=SCRIPT_DIR,
        help="Output directory (default: directory containing this script)",
    )
    return parser.parse_args()


def configure_workbench() -> None:
    """Make the portable wb_command available to neuromaps surface transforms."""
    if shutil.which("wb_command") is not None:
        return
    executable = PORTABLE_WORKBENCH_BIN / "wb_command.exe"
    if not executable.exists():
        raise FileNotFoundError(
            "Connectome Workbench is required for fsaverage surface resampling. "
            f"Expected portable executable: {executable}"
        )
    os.environ["PATH"] = f"{PORTABLE_WORKBENCH_BIN}{os.pathsep}{os.environ['PATH']}"


def load_metadata(path: Path | None, output_dir: Path) -> pd.DataFrame:
    if path is not None:
        source = path
    elif LOCAL_METADATA.exists():
        source = LOCAL_METADATA
    else:
        source = LEGACY_LONG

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

    snapshot = output_dir / LOCAL_METADATA.name
    metadata.to_csv(snapshot, index=False)
    return metadata


def select_annotations(metadata: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Prefer fsaverage over MNI152 for alternate representations of one dataset."""
    audit = metadata.copy()
    audit["Status"] = "included"
    audit["Reason"] = "only_available_representation"

    group_columns = ["Transmitter", "Source", "Desc"]
    for _, indices in audit.groupby(group_columns, sort=False).groups.items():
        indices = list(indices)
        spaces = set(audit.loc[indices, "Space"])
        if "fsaverage" in spaces and "MNI152" in spaces:
            surface_count = (audit.loc[indices, "Space"] == "fsaverage").sum()
            if surface_count != 1:
                raise ValueError(
                    "Expected exactly one fsaverage representation for "
                    f"{audit.loc[indices[0], group_columns].to_dict()}"
                )
            audit.loc[indices, "Reason"] = "preferred_native_surface_representation"
            drop_indices = [i for i in indices if audit.at[i, "Space"] == "MNI152"]
            audit.loc[drop_indices, "Status"] = "excluded"
            audit.loc[drop_indices, "Reason"] = (
                "alternate_MNI152_representation_excluded_fsaverage_available"
            )

    selected = audit.loc[audit["Status"] == "included", META_COLUMNS].reset_index(drop=True)
    return selected, audit


def get_region_names() -> list[str]:
    summary = load_summary_stats("22q")
    names = summary["CortThick_case_vs_controls"]["Structure"].astype(str).tolist()
    if len(names) != 68:
        raise ValueError(f"Expected 68 ENIGMA DK regions, found {len(names)}")
    return names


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


def parcellate_without_clipping(surface) -> tuple[np.ndarray, dict[str, float | int]]:
    left, right = surface
    left_values = np.asarray(left.agg_data(), dtype=float).squeeze()
    right_values = np.asarray(right.agg_data(), dtype=float).squeeze()
    vertices = np.concatenate([left_values, right_values])

    if vertices.size != 20_484:
        raise ValueError(f"Expected 20,484 fsaverage10k vertices, found {vertices.size}")

    parcel_values = surface_to_parcel(vertices, "aparc_fsa5")
    # ENIGMA aparc_fsa5 labels: unknown=0, left corpus callosum=4,
    # right corpus callosum=39. Removing them leaves the canonical DK68 order.
    parcel_values = np.delete(parcel_values, [0, 4, 39])
    if parcel_values.size != 68 or not np.isfinite(parcel_values).all():
        raise ValueError("DK68 parcellation produced non-finite values or the wrong size")

    diagnostics = {
        "negative_vertices_retained": int(np.sum(vertices < 0)),
        "vertex_min": float(np.min(vertices)),
        "vertex_max": float(np.max(vertices)),
        "parcel_min": float(np.min(parcel_values)),
        "parcel_max": float(np.max(parcel_values)),
    }
    return parcel_values, diagnostics


def standardize(values: np.ndarray) -> np.ndarray:
    standardized = zscore(np.asarray(values, dtype=float), ddof=0)
    if not np.isfinite(standardized).all():
        raise ValueError("Z-scoring produced non-finite values")
    return standardized


def build_outputs(
    selected: pd.DataFrame,
    region_names: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    raw_rows: list[dict] = []
    z_rows: list[dict] = []
    processing_rows: list[dict] = []

    for index, row in selected.iterrows():
        print(
            f"[{index + 1:02d}/{len(selected):02d}] "
            f"{row['Transmitter']} | {row['Source']} | {row['Desc']} | "
            f"{row['Space']} {row['Res']}"
        )
        surface = fetch_fsaverage10k(row)
        raw_values, diagnostics = parcellate_without_clipping(surface)
        z_values = standardize(raw_values)

        metadata = row[META_COLUMNS].to_dict()
        raw_rows.append(metadata | dict(zip(region_names, raw_values)))
        z_rows.append(metadata | dict(zip(region_names, z_values)))
        processing_rows.append(metadata | diagnostics)

    long_raw = pd.DataFrame(raw_rows)
    long_z = pd.DataFrame(z_rows)
    processing_audit = pd.DataFrame(processing_rows)

    observed_targets = set(long_z["Transmitter"])
    if observed_targets != set(TARGET_ORDER):
        raise ValueError(
            f"Expected targets {TARGET_ORDER}; observed {sorted(observed_targets)}"
        )

    weighted_pre_z = pd.DataFrame({"RegionName": region_names})
    final_z = pd.DataFrame({"RegionName": region_names})
    weight_rows: list[dict] = []

    for target in TARGET_ORDER:
        target_rows = long_z.loc[long_z["Transmitter"] == target]
        weights = target_rows["total_n"].to_numpy(dtype=float)
        values = target_rows[region_names].to_numpy(dtype=float)
        weighted_values = np.average(values, weights=weights, axis=0)

        weighted_pre_z[target] = weighted_values
        final_z[target] = standardize(weighted_values)
        weight_rows.append(
            {
                "Transmitter": target,
                "n_independent_maps": len(target_rows),
                "total_weight": float(weights.sum()),
                "included_datasets": "; ".join(
                    f"{r.Source}:{r.Desc}:{r.Space}:{r.Res}:N={r.total_n:g}"
                    for r in target_rows.itertuples(index=False)
                ),
            }
        )

    return long_raw, long_z, weighted_pre_z, final_z, pd.DataFrame(weight_rows).merge(
        processing_audit.groupby("Transmitter", as_index=False)["negative_vertices_retained"]
        .sum()
        .rename(columns={"negative_vertices_retained": "negative_vertices_retained_total"}),
        on="Transmitter",
        how="left",
    )


def verify(long_z: pd.DataFrame, final_z: pd.DataFrame, region_names: list[str]) -> None:
    if long_z.shape[0] != 37:
        raise ValueError(f"Expected 37 selected annotations, found {long_z.shape[0]}")
    if final_z.shape != (68, 20):
        raise ValueError(f"Expected final table shape (68, 20), found {final_z.shape}")

    study_values = long_z[region_names].to_numpy(dtype=float)
    if not np.allclose(study_values.mean(axis=1), 0, atol=1e-10):
        raise ValueError("At least one study-level map does not have mean zero")
    if not np.allclose(study_values.std(axis=1, ddof=0), 1, atol=1e-10):
        raise ValueError("At least one study-level map does not have unit variance")

    final_values = final_z[TARGET_ORDER].to_numpy(dtype=float)
    if not np.allclose(final_values.mean(axis=0), 0, atol=1e-10):
        raise ValueError("At least one final target map does not have mean zero")
    if not np.allclose(final_values.std(axis=0, ddof=0), 1, atol=1e-10):
        raise ValueError("At least one final target map does not have unit variance")


def main() -> None:
    args = parse_args()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    configure_workbench()

    metadata = load_metadata(args.metadata, output_dir)
    selected, selection_audit = select_annotations(metadata)
    region_names = get_region_names()
    long_raw, long_z, weighted_pre_z, final_z, weights = build_outputs(
        selected, region_names
    )
    verify(long_z, final_z, region_names)

    selection_audit.to_csv(output_dir / "PET_DK68_Hansen_style_selection_audit.csv", index=False)
    long_raw.to_csv(output_dir / "PET_DK68_Hansen_style_long_raw_no_clipping.csv", index=False)
    long_z.to_csv(output_dir / "PET_DK68_Hansen_style_long_zscored.csv", index=False)
    weighted_pre_z.to_csv(
        output_dir / "PET_DK68_Hansen_style_weighted_pre_final_z.csv", index=False
    )
    final_z.to_csv(output_dir / "PET_DK68_Hansen_style_final_zscored.csv", index=False)
    weights.to_csv(output_dir / "PET_DK68_Hansen_style_weighting_audit.csv", index=False)

    print("\nVerification passed")
    print(f"Input annotations: {len(metadata)}")
    print(f"Included independent maps: {len(selected)}")
    print(f"Excluded alternate-space duplicates: {len(metadata) - len(selected)}")
    print(f"Final matrix: {final_z.shape[0]} regions x {final_z.shape[1] - 1} targets")
    print(f"Output directory: {output_dir}")


if __name__ == "__main__":
    main()
