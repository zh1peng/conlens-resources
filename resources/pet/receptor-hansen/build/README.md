# Build

`package_resource.py` validates the frozen Hansen-style DK68 and Schaefer100/200/300
analyses, reconstructs the weighted target maps from the independent z-scored maps,
writes canonical ConLens node-feature tables, copies the auditable intermediates,
calculates checksums, and registers the draft resource.

Run it from the repository root:

```powershell
python resources/pet/receptor-hansen/build/package_resource.py `
  --source-dir <path-to-hansen_style_zscore>
```

The upstream scientific extraction requires neuromaps, ENIGMA Toolbox, SciPy,
Nibabel, and Connectome Workbench. Its frozen scripts are copied into `provenance/`;
the packaging step itself uses only the Python standard library.
