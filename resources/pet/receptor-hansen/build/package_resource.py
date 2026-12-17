"""Package frozen Hansen-style DK68 and Schaefer PET matrices."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil


FEATURES = [
    ("5-HT1a", "5-HT1A receptor", "receptor"),
    ("5-HT1b", "5-HT1B receptor", "receptor"),
    ("5-HT2a", "5-HT2A receptor", "receptor"),
    ("5-HT4", "5-HT4 receptor", "receptor"),
    ("5-HT6", "5-HT6 receptor", "receptor"),
    ("5-HTT", "Serotonin transporter", "transporter"),
    ("a4b2", "Nicotinic alpha4 beta2 receptor", "receptor"),
    ("CB1", "Cannabinoid CB1 receptor", "receptor"),
    ("D1", "Dopamine D1 receptor", "receptor"),
    ("D2", "Dopamine D2 receptor", "receptor"),
    ("DAT", "Dopamine transporter", "transporter"),
    ("GABAa", "GABA-A receptor", "receptor"),
    ("H3", "Histamine H3 receptor", "receptor"),
    ("KOR", "Kappa-opioid receptor", "receptor"),
    ("M1", "Muscarinic M1 receptor", "receptor"),
    ("mGluR5", "Metabotropic glutamate receptor 5", "receptor"),
    ("MOR", "Mu-opioid receptor", "receptor"),
    ("NET", "Norepinephrine transporter", "transporter"),
    ("VAChT", "Vesicular acetylcholine transporter", "transporter"),
]
FEATURE_IDS = [feature_id for feature_id, _, _ in FEATURES]
META_COLUMNS = ["Transmitter", "Source", "Desc", "Space", "Res", "total_n"]
RESOURCE_ID = "pet/receptor-hansen"
RESOURCE_VERSION = "0.2.0-draft.1"
SCHAEFER_RESOLUTIONS = (100, 200, 300)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        required=True,
        help="hansen_style_zscore analysis output directory",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[4],
    )
    return parser.parse_args()


def read_csv(path: Path, delimiter: str = ",") -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def write_table(
    path: Path,
    header: list[str],
    rows: list[list[str]],
    delimiter: str,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=delimiter, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def write_json(path: Path, value: object) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def population_z(values: list[float]) -> list[float]:
    mean = sum(values) / len(values)
    sd = math.sqrt(sum((value - mean) ** 2 for value in values) / len(values))
    if sd == 0:
        raise ValueError("Cannot z-standardize a constant map")
    return [(value - mean) / sd for value in values]


def assert_close(actual: list[float], expected: list[float], label: str) -> float:
    error = max(abs(a - b) for a, b in zip(actual, expected, strict=True))
    if error > 1e-12:
        raise ValueError(f"{label} differs by {error:.3g}")
    return error


def validate_dk68_and_package(source: Path, repo: Path, resource: Path) -> float:
    final = read_csv(source / "PET_DK68_Hansen_style_final_zscored.csv")
    long_z = read_csv(source / "PET_DK68_Hansen_style_long_zscored.csv")
    pre_final = read_csv(source / "PET_DK68_Hansen_style_weighted_pre_final_z.csv")
    metadata = read_csv(source / "pet_annotations_input.csv")
    selection = read_csv(source / "PET_DK68_Hansen_style_selection_audit.csv")
    weights = read_csv(source / "PET_DK68_Hansen_style_weighting_audit.csv")
    atlas_nodes = read_csv(repo / "atlases/dk68/nodes.tsv", delimiter="\t")

    expected_final_header = ["RegionName", *FEATURE_IDS]
    if len(final) != 68 or not final or list(final[0]) != expected_final_header:
        raise ValueError("Unexpected Hansen-style final DK68 table")
    node_ids = [row["RegionName"] for row in final]
    if node_ids != [row["node_id"] for row in atlas_nodes]:
        raise ValueError("Hansen-style DK68 rows do not match the atlas node order")
    if len(set(node_ids)) != 68:
        raise ValueError("DK68 node identifiers are not unique")

    if len(metadata) != 43 or len(selection) != 43:
        raise ValueError("Expected a frozen 43-row PET inventory")
    if sum(row["Status"] == "included" for row in selection) != 37:
        raise ValueError("Expected 37 included PET annotations")
    if sum(row["Status"] == "excluded" for row in selection) != 6:
        raise ValueError("Expected 6 excluded alternate-space annotations")
    if len(long_z) != 37 or list(long_z[0]) != [*META_COLUMNS, *node_ids]:
        raise ValueError("Unexpected independent-map z-score table")
    if len(pre_final) != 68 or list(pre_final[0]) != expected_final_header:
        raise ValueError("Unexpected weighted pre-final table")
    if [row["RegionName"] for row in pre_final] != node_ids:
        raise ValueError("Weighted pre-final rows do not match DK68 order")
    if [row["Transmitter"] for row in weights] != FEATURE_IDS:
        raise ValueError("Weighting audit target order does not match features")

    for row in long_z:
        values = [float(row[node_id]) for node_id in node_ids]
        assert_close(population_z(values), values, "Independent z-scored map")

    max_reconstruction_error = 0.0
    for feature_id in FEATURE_IDS:
        target_rows = [row for row in long_z if row["Transmitter"] == feature_id]
        if not target_rows:
            raise ValueError(f"No independent maps found for {feature_id}")
        total_weight = sum(float(row["total_n"]) for row in target_rows)
        weighted = [
            sum(float(row[node_id]) * float(row["total_n"]) for row in target_rows)
            / total_weight
            for node_id in node_ids
        ]
        expected_pre = [float(row[feature_id]) for row in pre_final]
        expected_final = [float(row[feature_id]) for row in final]
        max_reconstruction_error = max(
            max_reconstruction_error,
            assert_close(weighted, expected_pre, f"{feature_id} weighted map"),
            assert_close(population_z(weighted), expected_final, f"{feature_id} final map"),
        )

    data_rows: list[list[str]] = []
    for row in final:
        values = [float(row[feature_id]) for feature_id in FEATURE_IDS]
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Final Hansen-style table contains non-finite values")
        data_rows.append([row["RegionName"], *[row[key] for key in FEATURE_IDS]])
    write_table(
        resource / "data/dk68.node_features.csv",
        ["node_id", *FEATURE_IDS],
        data_rows,
        ",",
    )
    return max_reconstruction_error


def validate_schaefer_and_package(source: Path, repo: Path, resource: Path) -> float:
    schaefer_source = source / "schaefer_multires"
    dk_selection = read_csv(source / "PET_DK68_Hansen_style_selection_audit.csv")
    schaefer_selection = read_csv(
        schaefer_source / "PET_Schaefer_multires_selection_audit.csv"
    )
    if dk_selection != schaefer_selection:
        raise ValueError("DK68 and Schaefer annotation selection audits differ")

    dk_weights = read_csv(source / "PET_DK68_Hansen_style_weighting_audit.csv")
    schaefer_weights = read_csv(
        schaefer_source / "PET_Schaefer_multires_weighting_audit.csv"
    )
    weighting_keys = (
        "Transmitter",
        "n_independent_maps",
        "total_weight",
        "included_datasets",
        "negative_vertices_retained_total",
    )
    if [
        {key: row[key] for key in weighting_keys} for row in dk_weights
    ] != [
        {key: row[key] for key in weighting_keys} for row in schaefer_weights
    ]:
        raise ValueError("DK68 and Schaefer weighting audits differ")

    max_reconstruction_error = 0.0
    node_metadata = [
        "MatrixIndex",
        "NodeName",
        "Label7Network",
        "Hemisphere",
        "Network",
    ]
    for resolution in SCHAEFER_RESOLUTIONS:
        atlas_id = f"schaefer{resolution}-7net"
        final = read_csv(
            schaefer_source
            / f"PET_Schaefer{resolution}_Hansen_style_final_zscored.csv"
        )
        long_z = read_csv(
            schaefer_source / f"PET_Schaefer{resolution}_long_zscored.csv"
        )
        pre_final = read_csv(
            schaefer_source
            / f"PET_Schaefer{resolution}_Hansen_style_weighted_pre_final_z.csv"
        )
        atlas_nodes = read_csv(
            repo / f"atlases/{atlas_id}/nodes.tsv", delimiter="\t"
        )

        expected_final_header = [*node_metadata, *FEATURE_IDS]
        if len(final) != resolution or list(final[0]) != expected_final_header:
            raise ValueError(f"Unexpected Hansen-style Schaefer{resolution} table")
        if [int(row["MatrixIndex"]) for row in final] != list(
            range(1, resolution + 1)
        ):
            raise ValueError(f"Schaefer{resolution} MatrixIndex is not consecutive")
        node_ids = [row["NodeName"] for row in final]
        if node_ids != [row["node_id"] for row in atlas_nodes]:
            raise ValueError(
                f"Hansen-style Schaefer{resolution} rows do not match atlas order"
            )
        if len(set(node_ids)) != resolution:
            raise ValueError(f"Schaefer{resolution} node identifiers are not unique")
        if len(long_z) != 37 or list(long_z[0]) != [*META_COLUMNS, *node_ids]:
            raise ValueError(f"Unexpected Schaefer{resolution} independent-map table")
        if len(pre_final) != resolution or list(pre_final[0]) != expected_final_header:
            raise ValueError(f"Unexpected Schaefer{resolution} pre-final table")
        if [row["NodeName"] for row in pre_final] != node_ids:
            raise ValueError(f"Schaefer{resolution} pre-final node order mismatch")

        for row in long_z:
            values = [float(row[node_id]) for node_id in node_ids]
            assert_close(
                population_z(values),
                values,
                f"Schaefer{resolution} independent z-scored map",
            )

        for feature_id in FEATURE_IDS:
            target_rows = [
                row for row in long_z if row["Transmitter"] == feature_id
            ]
            total_weight = sum(float(row["total_n"]) for row in target_rows)
            weighted = [
                sum(
                    float(row[node_id]) * float(row["total_n"])
                    for row in target_rows
                )
                / total_weight
                for node_id in node_ids
            ]
            expected_pre = [float(row[feature_id]) for row in pre_final]
            expected_final = [float(row[feature_id]) for row in final]
            max_reconstruction_error = max(
                max_reconstruction_error,
                assert_close(
                    weighted,
                    expected_pre,
                    f"Schaefer{resolution} {feature_id} weighted map",
                ),
                assert_close(
                    population_z(weighted),
                    expected_final,
                    f"Schaefer{resolution} {feature_id} final map",
                ),
            )

        data_rows = []
        for row in final:
            values = [float(row[feature_id]) for feature_id in FEATURE_IDS]
            if not all(math.isfinite(value) for value in values):
                raise ValueError(
                    f"Final Schaefer{resolution} table contains non-finite values"
                )
            data_rows.append([row["NodeName"], *[row[key] for key in FEATURE_IDS]])
        write_table(
            resource / f"data/{atlas_id}.node_features.csv",
            ["node_id", *FEATURE_IDS],
            data_rows,
            ",",
        )
    return max_reconstruction_error


def copy_provenance(source: Path, resource: Path) -> None:
    copies = {
        "pet_annotations_input.csv": "input_annotations.csv",
        "PET_DK68_Hansen_style_selection_audit.csv": "selection_audit.csv",
        "PET_DK68_Hansen_style_weighting_audit.csv": "weighting_audit.csv",
        "PET_DK68_Hansen_style_long_raw_no_clipping.csv": "dk68_long_raw_no_clipping.csv",
        "PET_DK68_Hansen_style_long_zscored.csv": "dk68_long_zscored.csv",
        "PET_DK68_Hansen_style_weighted_pre_final_z.csv": "dk68_weighted_pre_final_z.csv",
    }
    for source_name, destination_name in copies.items():
        table_path = source / source_name
        with table_path.open(encoding="utf-8-sig", newline="") as handle:
            table = list(csv.reader(handle))
        write_table(resource / "provenance" / destination_name, table[0], table[1:], ",")
    shutil.copyfile(
        source / "extract_pet_dk68_hansen.py",
        resource / "provenance/extract_pet_dk68_hansen.py",
    )
    schaefer_source = source / "schaefer_multires"
    schaefer_copies = {
        "PET_Schaefer_multires_selection_audit.csv": "schaefer_selection_audit.csv",
        "PET_Schaefer_multires_weighting_audit.csv": "schaefer_weighting_audit.csv",
        "PET_Schaefer_multires_processing_audit.csv": "schaefer_processing_audit.csv",
        "PET_Schaefer_multires_atlas_alignment_audit.csv": "schaefer_atlas_alignment_audit.csv",
    }
    for resolution in SCHAEFER_RESOLUTIONS:
        schaefer_copies.update(
            {
                f"PET_Schaefer{resolution}_long_raw_no_clipping.csv": (
                    f"schaefer{resolution}_long_raw_no_clipping.csv"
                ),
                f"PET_Schaefer{resolution}_long_zscored.csv": (
                    f"schaefer{resolution}_long_zscored.csv"
                ),
                f"PET_Schaefer{resolution}_Hansen_style_weighted_pre_final_z.csv": (
                    f"schaefer{resolution}_weighted_pre_final_z.csv"
                ),
            }
        )
    for source_name, destination_name in schaefer_copies.items():
        table_path = schaefer_source / source_name
        with table_path.open(encoding="utf-8-sig", newline="") as handle:
            table = list(csv.reader(handle))
        write_table(
            resource / "provenance" / destination_name,
            table[0],
            table[1:],
            ",",
        )
    shutil.copyfile(
        schaefer_source / "extract_pet_schaefer_multires_hansen.py",
        resource / "provenance/extract_pet_schaefer_multires_hansen.py",
    )


def write_manifest(repo: Path, resource: Path) -> None:
    checksum_paths = [
        "features.tsv",
        "data/dk68.node_features.csv",
        "provenance/input_annotations.csv",
        "provenance/selection_audit.csv",
        "provenance/weighting_audit.csv",
        "provenance/dk68_long_raw_no_clipping.csv",
        "provenance/dk68_long_zscored.csv",
        "provenance/dk68_weighted_pre_final_z.csv",
        "provenance/extract_pet_dk68_hansen.py",
        "build/package_resource.py",
    ]
    checksum_paths.extend(
        [
            "data/schaefer100-7net.node_features.csv",
            "data/schaefer200-7net.node_features.csv",
            "data/schaefer300-7net.node_features.csv",
            "provenance/schaefer_selection_audit.csv",
            "provenance/schaefer_weighting_audit.csv",
            "provenance/schaefer_processing_audit.csv",
            "provenance/schaefer_atlas_alignment_audit.csv",
            "provenance/extract_pet_schaefer_multires_hansen.py",
        ]
    )
    for resolution in SCHAEFER_RESOLUTIONS:
        checksum_paths.extend(
            [
                f"provenance/schaefer{resolution}_long_raw_no_clipping.csv",
                f"provenance/schaefer{resolution}_long_zscored.csv",
                f"provenance/schaefer{resolution}_weighted_pre_final_z.csv",
            ]
        )
    manifest = {
        "$schema": "../../../schemas/resource.schema.json",
        "schema_version": "1.0.0",
        "resource_id": RESOURCE_ID,
        "resource_version": RESOURCE_VERSION,
        "kind": "node_features",
        "title": "PET receptor/transporter abundance, Hansen-style z-score processing",
        "description": "Sample-size-weighted cortical PET receptor and transporter spatial profiles after study-level and final target z-standardization.",
        "features_file": "features.tsv",
        "atlases": {
            "dk68": "data/dk68.node_features.csv",
            "schaefer100-7net": "data/schaefer100-7net.node_features.csv",
            "schaefer200-7net": "data/schaefer200-7net.node_features.csv",
            "schaefer300-7net": "data/schaefer300-7net.node_features.csv",
        },
        "license": "Draft: upstream dataset-specific redistribution terms require review; see provenance/README.md",
        "citations": "See provenance/README.md",
        "checksums": {name: file_hash(resource / name) for name in checksum_paths},
    }
    write_json(resource / "resource.json", manifest)

    registry_path = repo / "registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    entry = {
        "resource_id": RESOURCE_ID,
        "resource_version": RESOURCE_VERSION,
        "kind": "node_features",
        "path": "resources/pet/receptor-hansen/resource.json",
        "atlases": list(manifest["atlases"]),
        "tags": ["draft", "hansen-style", "pet", "receptors", "transporters"],
    }
    registry["resources"] = [
        item for item in registry["resources"] if item["resource_id"] != RESOURCE_ID
    ]
    registry["resources"].append(entry)
    registry["resources"].sort(key=lambda item: item["resource_id"])
    write_json(registry_path, registry)


def main() -> None:
    args = parse_args()
    repo = args.repo_root.resolve()
    source = args.source_dir.resolve()
    resource = repo / "resources/pet/receptor-hansen"
    resource.mkdir(parents=True, exist_ok=True)
    dk68_error = validate_dk68_and_package(source, repo, resource)
    schaefer_error = validate_schaefer_and_package(source, repo, resource)
    write_table(
        resource / "features.tsv",
        ["feature_id", "display_name", "target_class"],
        [list(row) for row in FEATURES],
        "\t",
    )
    copy_provenance(source, resource)
    write_manifest(repo, resource)
    print(
        "Packaged 4 atlases, 19 Hansen-style PET features, and 668 aligned "
        "node rows; maximum reconstruction error "
        f"{max(dk68_error, schaefer_error):.3g}."
    )


if __name__ == "__main__":
    main()
