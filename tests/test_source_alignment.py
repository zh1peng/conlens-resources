"""Reconstruct the published tables from independently identified hemispheres."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

import nibabel as nib
import numpy as np
from neuromaps import transforms
from neuromaps.datasets import fetch_annotation, fetch_regfusion
from scipy.ndimage import map_coordinates
from scipy.stats import zscore

from tools import build_neuromaps_raw_resources as build

ROOT = Path(__file__).resolve().parents[1]
PET = ROOT / "resources/pet"


def reference_surface(source, desc, space, resolution, right_only=False):
    """Use explicit single-hemisphere transforms, independent of tuple position."""
    volume = space == "MNI152"
    files = fetch_annotation(source=source, desc=desc, space=space, verbose=0,
                             **{"res" if volume else "den": resolution})
    result = {}
    if volume:
        image = nib.load(files)
        ras = fetch_regfusion("fsaverage")["10k"]
        for side, path in (("lh", ras.L), ("rh", ras.R)):
            points = np.loadtxt(path)
            assert (np.median(points[:, 0]) < 0) == (side == "lh")
            voxels = nib.affines.apply_affine(np.linalg.inv(image.affine), points)
            values = map_coordinates(image.get_fdata().squeeze(), voxels.T, order=1)
            result[side] = values.astype(np.float32).astype(float)
    else:
        paths = [Path(files)] if isinstance(files, (str, Path)) else list(map(Path, files))
        for path in paths:
            side = path.name.split("_hemi-")[1].split("_")[0]
            assert side in ("L", "R") and side.lower() + "h" not in result
            image = nib.load(path)
            for meta in (image.meta, image.darrays[0].meta):
                structure = meta.get("AnatomicalStructurePrimary")
                if structure:
                    assert structure == {"L": "CortexLeft", "R": "CortexRight"}[side], path
            if (space, resolution) != ("fsaverage", "10k"):
                transform = getattr(transforms, space.lower() + "_to_fsaverage")
                image, = transform(str(path), "10k", hemi=side, method="linear")
            result[side.lower() + "h"] = np.asarray(image.agg_data(), dtype=float)
    assert set(result) == ({"rh"} if right_only else {"lh", "rh"})
    result["available_hemis"] = set(result)
    if right_only:
        result["lh"] = np.full(10242, np.nan)
    return result


def column(rows, name):
    return np.array([float(row[name] or "nan") for row in rows])


class HemisphereRouting(unittest.TestCase):
    def test_reversed_xu_fetch(self):
        paths = [f"xu_hemi-{h}_feature.func.gii" for h in "RL"]
        spec = next(f for r in build.RESOURCES for f in r["features"]
                    if f["feature_id"] == "xu_evoexp")
        with (
            patch.object(build, "fetch_annotation", return_value=paths),
            patch.object(nib, "load", return_value=nib.gifti.GiftiImage()),
            patch.object(build, "image_values", side_effect=lambda p: np.full(
                10242, 1. if "hemi-L" in str(p) else 2.)),
            patch.object(transforms, "fslr_to_fsaverage", side_effect=lambda pair, *a, **kw: pair)
            as transform,
        ):
            result, files, *_ = build.fetch_and_transform(spec, None)
        self.assertEqual(list(map(str, files)), paths[::-1])
        transform.assert_called_once_with(tuple(paths[::-1]), "10k", hemi=("L", "R"), method="linear")
        self.assertTrue(np.all(result["lh"] == 1.))
        self.assertTrue(np.all(result["rh"] == 2.))

    def test_filename_and_header(self):
        left, right = (Path(f"map_hemi-{h}_feature.func.gii") for h in "LR")
        with patch.object(nib, "load", return_value=nib.gifti.GiftiImage()) as load:
            order = build.ordered_surfaces
            self.assertEqual(order([right, left], ("L", "R")), [left, right])
            self.assertEqual(order([right], ("R",)), [right])
            for paths in ([left], [right, right], [left, Path("unknown.gii")],
                          [left, Path("map_hemi-L_hemi-R_feature.func.gii")]):
                with self.assertRaises(ValueError):
                    order(paths, ("L", "R"))
            with self.assertRaises(ValueError):
                order([left], ("R",))
            load.return_value.meta["AnatomicalStructurePrimary"] = "CortexLeft"
            with self.assertRaisesRegex(ValueError, "conflicts"):
                order([right], ("R",))

    def test_asymmetric_vertices(self):
        surface = {"lh": np.full(10242, -2.), "rh": np.full(10242, 3.),
                   "available_hemis": {"lh", "rh"}}
        for atlas in build.load_atlases(ROOT).values():
            expected = [-2 if node.startswith("L") else 3 for node in atlas["node_ids"]]
            np.testing.assert_array_equal(build.parcellate(surface, atlas), expected)


class SourceAlignment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.configure_workbench()
        cls.atlases = build.load_atlases(ROOT)

    def test_raw_maps(self):
        for config in sorted(ROOT.glob("resources/*/*/build/config.json")):
            tables = {a: build.read_table(config.parents[1] / f"data/{a}.node_features.csv", ",")
                      for a in self.atlases}
            for entry in json.loads(config.read_text(encoding="utf-8"))["features"]:
                name = entry["feature_id"]
                surface = reference_surface(*build.annotation_tuple(entry),
                                            right_only=name in {"hill_devexp", "hill_evoexp"})
                for atlas_id, atlas in self.atlases.items():
                    with self.subTest(feature=name, atlas=atlas_id):
                        np.testing.assert_allclose(column(tables[atlas_id], name),
                                                   build.parcellate(surface, atlas),
                                                   rtol=1e-7, atol=1e-8)

    def test_receptor_maps(self):
        def selected(variant):
            path = PET / variant / "provenance/selection_audit.csv"
            return [r for r in build.read_table(path, ",") if r["Status"] == "included"]

        rows = selected("receptor-hansen")
        self.assertEqual(rows, selected("receptor-react"))
        self.assertEqual(len(rows), 37)
        studies = {}
        for row in rows:
            surface = reference_surface(row["Source"], row["Desc"], row["Space"], row["Res"])
            clipped = dict(surface, lh=surface["lh"].clip(min=0), rh=surface["rh"].clip(min=0))
            for atlas_id, atlas in self.atlases.items():
                raw = build.parcellate(surface, atlas)
                positive = build.parcellate(clipped, atlas)
                key = (atlas_id, row["Transmitter"])
                studies.setdefault(key, []).append(
                    (float(row["total_n"]), raw, (positive - positive.min()) / np.ptp(positive))
                )
        for atlas_id, atlas in self.atlases.items():
            filename = f"data/{atlas_id}.node_features.csv"
            hansen = build.read_table(PET / "receptor-hansen" / filename, ",")
            react = build.read_table(PET / "receptor-react" / filename, ",")
            self.assertEqual(list(hansen[0]), list(react[0]))
            for target in list(hansen[0])[1:]:
                weights, raw, scaled = zip(*studies[atlas_id, target])
                with self.subTest(target=target, atlas=atlas_id):
                    combined = np.average(zscore(raw, axis=1), axis=0, weights=weights)
                    np.testing.assert_allclose(column(hansen, target), zscore(combined),
                                               rtol=1e-7, atol=1e-8)
                    np.testing.assert_allclose(column(react, target),
                                               np.average(scaled, axis=0, weights=weights),
                                               rtol=1e-7, atol=1e-8)
