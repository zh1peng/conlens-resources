"""Offline checks for every registered table, including hemisphere regressions."""

import csv
import hashlib
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t" if path.suffix == ".tsv" else ","))


class Registry(unittest.TestCase):
    def test_registered_tables(self):
        registry = json.loads((ROOT / "registry.json").read_text(encoding="utf-8"))
        entries = registry["resources"]
        self.assertEqual(len({e["resource_id"] for e in entries}), len(entries))
        self.assertEqual({ROOT / e["path"] for e in entries},
                         set(ROOT.glob("resources/*/*/resource.json")))
        for entry in entries:
            manifest = ROOT / entry["path"]
            base = manifest.parent
            resource = json.loads(manifest.read_text(encoding="utf-8"))
            for key in ("resource_id", "resource_version", "kind"):
                self.assertEqual(resource[key], entry[key])
            for path, digest in resource["checksums"].items():
                self.assertEqual(hashlib.sha256((base / path).read_bytes()).hexdigest(),
                                 digest, str(base / path))
            features = read_rows(base / resource["features_file"])
            names = [r["feature_id"] for r in features]
            self.assertEqual(len(names), len(set(names)))
            self.assertEqual(list(resource["atlases"]), entry["atlases"])
            for atlas, path in resource["atlases"].items():
                with self.subTest(resource=entry["resource_id"], atlas=atlas):
                    nodes = read_rows(ROOT / "atlases" / atlas / "nodes.tsv")
                    data = read_rows(base / path)
                    ids = [r["node_id"] for r in nodes]
                    self.assertEqual(len(ids), len(set(ids)))
                    self.assertEqual([r["node_id"] for r in data], ids)
                    self.assertEqual(list(data[0]), ["node_id", *names])
                    for node, row in zip(nodes, data):
                        self.assertEqual(node["hemisphere"], node["node_id"][0] + "H")
                        for name in names:
                            if name in ("hill_devexp", "hill_evoexp") and node["hemisphere"] == "LH":
                                self.assertEqual(row[name], "")
                            else:
                                self.assertTrue(math.isfinite(float(row[name])))

    def test_xu_hemisphere_landmarks(self):
        # First LH and RH parcels, verified with separate single-side transforms.
        reference = {
            "dk68": (19.7763839146, 13.7960972302),
            "schaefer100-7net": (4.5313603091, 9.2565604854),
            "schaefer200-7net": (6.8528983694, 15.7864099443),
            "schaefer300-7net": (18.5341496574, 16.8927659255),
        }
        base = ROOT / "resources/development/cortical-expansion"
        for atlas, pair in reference.items():
            rows = read_rows(base / "data" / f"{atlas}.node_features.csv")
            for side, expected in zip("LR", pair):
                row = next(r for r in rows if r["node_id"].startswith(side))
                self.assertAlmostEqual(float(row["xu_evoexp"]), expected, places=6)

    def test_surface_file_order(self):
        for path in ROOT.glob("resources/*/*/provenance/source_annotations.csv"):
            for row in read_rows(path):
                if row["space"] == "MNI152":
                    continue
                names = row["source_files"].split("; ")
                expected = ["R"] if row["source"] == "hill2010" else ["L", "R"]
                self.assertEqual([n.split("_hemi-")[1].split("_")[0] for n in names],
                                 expected, row["feature_id"])
