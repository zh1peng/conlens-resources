"""Package the frozen PET analysis matrices as a ConLens node-feature resource."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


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
RESOURCE_VERSION = "0.1.0-draft.1"
ATLAS_VERSION = "0.1.0-draft.1"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        required=True,
        help="react_minmax_weighted analysis output directory",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[4],
    )
    return parser.parse_args()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_table(path: Path, header: list[str], rows: list[list[str]], delimiter: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=delimiter, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def write_json(path: Path, value: object) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def normalized_number(value: str) -> str:
    number = float(value)
    if not 0 <= number <= 1:
        raise ValueError(f"PET value outside [0, 1]: {value}")
    if number == 0:
        return "0"
    if number == 1:
        return "1"
    return value


def node_order_hash(node_ids: list[str]) -> str:
    payload = ("\n".join(node_ids) + "\n").encode()
    return hashlib.sha256(payload).hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package_dk68(source: Path, repo: Path, resource: Path) -> list[str]:
    source_path = source / "PET_DK68_REACT_minmax_weighted.csv"
    rows = read_csv(source_path)
    if len(rows) != 68 or list(rows[0]) != ["RegionName", *FEATURE_IDS]:
        raise ValueError(f"Unexpected DK68 table: {source_path}")
    node_ids = [row["RegionName"] for row in rows]
    data = [[node_id, *[normalized_number(row[key]) for key in FEATURE_IDS]] for node_id, row in zip(node_ids, rows)]
    nodes = [
        [node_id, node_id, "LH" if node_id.startswith("L_") else "RH", "not_applicable"]
        for node_id in node_ids
    ]
    write_table(resource / "data/dk68.node_features.csv", ["node_id", *FEATURE_IDS], data, ",")
    write_table(repo / "atlases/dk68/nodes.tsv", ["node_id", "label", "hemisphere", "network"], nodes, "\t")
    return node_ids


def package_schaefer(resolution: int, source: Path, repo: Path, resource: Path) -> list[str]:
    source_path = source / "schaefer_multires" / f"PET_Schaefer{resolution}_REACT_minmax_weighted.csv"
    rows = read_csv(source_path)
    metadata = ["MatrixIndex", "NodeName", "Label7Network", "Hemisphere", "Network"]
    if len(rows) != resolution or list(rows[0]) != [*metadata, *FEATURE_IDS]:
        raise ValueError(f"Unexpected Schaefer{resolution} table: {source_path}")
    if [int(row["MatrixIndex"]) for row in rows] != list(range(1, resolution + 1)):
        raise ValueError(f"Non-consecutive MatrixIndex values: {source_path}")
    node_ids = [row["NodeName"] for row in rows]
    data = [[node_id, *[normalized_number(row[key]) for key in FEATURE_IDS]] for node_id, row in zip(node_ids, rows)]
    nodes = [[row["NodeName"], row["Label7Network"], row["Hemisphere"], row["Network"]] for row in rows]
    atlas_id = f"schaefer{resolution}-7net"
    write_table(resource / f"data/{atlas_id}.node_features.csv", ["node_id", *FEATURE_IDS], data, ",")
    write_table(repo / f"atlases/{atlas_id}/nodes.tsv", ["node_id", "label", "hemisphere", "network"], nodes, "\t")
    return node_ids


def copy_provenance(source: Path, resource: Path) -> None:
    copies = {
        "pet_annotations_input.csv": "input_annotations.csv",
        "PET_DK68_REACT_selection_audit.csv": "selection_audit.csv",
        "PET_DK68_REACT_weighting_audit.csv": "weighting_audit.csv",
        "PET_DK68_REACT_processing_audit.csv": "dk68_processing_audit.csv",
        "schaefer_multires/PET_Schaefer_multires_processing_audit.csv": "schaefer_processing_audit.csv",
        "schaefer_multires/PET_Schaefer_multires_atlas_alignment_audit.csv": "schaefer_atlas_alignment_audit.csv",
    }
    for source_name, destination_name in copies.items():
        source_path = source / source_name
        with source_path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            table = list(reader)
        write_table(resource / "provenance" / destination_name, table[0], table[1:], ",")


def write_atlas_manifests(repo: Path, atlas_nodes: dict[str, list[str]]) -> None:
    titles = {
        "dk68": "Desikan-Killiany 68 cortical atlas",
        "schaefer100-7net": "Schaefer 100-parcel 7-network cortical atlas",
        "schaefer200-7net": "Schaefer 200-parcel 7-network cortical atlas",
        "schaefer300-7net": "Schaefer 300-parcel 7-network cortical atlas",
    }
    references = {
        "dk68": ["https://doi.org/10.1016/j.neuroimage.2006.01.021"],
        "schaefer100-7net": ["https://doi.org/10.1093/cercor/bhx179"],
        "schaefer200-7net": ["https://doi.org/10.1093/cercor/bhx179"],
        "schaefer300-7net": ["https://doi.org/10.1093/cercor/bhx179"],
    }
    for atlas_id, node_ids in atlas_nodes.items():
        manifest = {
            "$schema": "../../schemas/atlas.schema.json",
            "schema_version": "1.0.0",
            "atlas_id": atlas_id,
            "atlas_version": ATLAS_VERSION,
            "title": titles[atlas_id],
            "n_nodes": len(node_ids),
            "nodes_file": "nodes.tsv",
            "node_order_sha256": node_order_hash(node_ids),
            "default_edge_universe": {
                "construction": "complete",
                "directed": False,
                "diagonal": False,
            },
            "references": references[atlas_id],
        }
        write_json(repo / "atlases" / atlas_id / "atlas.json", manifest)


def write_resource_manifest(repo: Path, resource: Path) -> None:
    checksum_paths = [
        "features.tsv",
        "data/dk68.node_features.csv",
        "data/schaefer100-7net.node_features.csv",
        "data/schaefer200-7net.node_features.csv",
        "data/schaefer300-7net.node_features.csv",
        "provenance/input_annotations.csv",
        "provenance/selection_audit.csv",
        "provenance/weighting_audit.csv",
        "provenance/dk68_processing_audit.csv",
        "provenance/schaefer_processing_audit.csv",
        "provenance/schaefer_atlas_alignment_audit.csv",
        "build/package_resource.py",
    ]
    manifest = {
        "$schema": "../../../schemas/resource.schema.json",
        "schema_version": "1.0.0",
        "resource_id": "pet/receptor-react",
        "resource_version": RESOURCE_VERSION,
        "kind": "node_features",
        "title": "PET receptor/transporter abundance, REACT-inspired processing",
        "description": "Sample-size-weighted cortical PET receptor and transporter abundance maps after per-map clipping and min-max scaling.",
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
        "resource_id": manifest["resource_id"],
        "resource_version": RESOURCE_VERSION,
        "kind": "node_features",
        "path": "resources/pet/receptor-react/resource.json",
        "atlases": list(manifest["atlases"]),
        "tags": ["draft", "pet", "receptors", "transporters"],
    }
    registry["resources"] = [
        item for item in registry["resources"] if item["resource_id"] != entry["resource_id"]
    ]
    registry["resources"].append(entry)
    registry["resources"].sort(key=lambda item: item["resource_id"])
    write_json(registry_path, registry)


def main() -> None:
    args = parse_args()
    repo = args.repo_root.resolve()
    source = args.source_dir.resolve()
    resource = repo / "resources/pet/receptor-react"
    atlas_nodes = {"dk68": package_dk68(source, repo, resource)}
    for resolution in (100, 200, 300):
        atlas_nodes[f"schaefer{resolution}-7net"] = package_schaefer(resolution, source, repo, resource)
    if any(len(set(node_ids)) != len(node_ids) for node_ids in atlas_nodes.values()):
        raise ValueError("Atlas contains duplicate node identifiers")
    write_table(resource / "features.tsv", ["feature_id", "display_name", "target_class"], [list(row) for row in FEATURES], "\t")
    copy_provenance(source, resource)
    write_atlas_manifests(repo, atlas_nodes)
    write_resource_manifest(repo, resource)
    print("Packaged 4 atlases, 19 PET features, and 668 aligned node rows.")


if __name__ == "__main__":
    main()
