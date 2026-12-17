# Tests

Run from the repository root. GitHub Actions runs the offline checks on pushes and
pull requests using only the Python standard library.

```sh
python -m unittest discover -s tests -p test_registry.py -v
```

These checks cover the registry, checksums, node and feature order, hemisphere
labels, the right-only Hill maps, and a left and right Xu reference value per atlas.

For the full source comparison, install the build dependencies listed in
[config.json](../resources/development/cortical-expansion/build/config.json)
and SciPy. Put Connectome Workbench on PATH. Neuromaps may download missing
annotations and templates into its local cache.

```sh
python -m unittest discover -s tests -v
```

The source tests transform each hemisphere separately using explicit side labels.
For MNI152 inputs they sample the left and right registration-fusion coordinates
with SciPy, checking the sign of the median x coordinate for each side. They
compare all raw features and both reconstructed PET variants with the four
distributed tables per resource. An asymmetric synthetic surface checks the
shared parcellation step. These tests check routing and alignment relative to the
source labels. They cannot detect incorrect labels already present upstream.
