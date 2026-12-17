# Build

`package_resource.py` validates and converts the frozen final analysis matrices into
the canonical ConLens tables, updates atlas node tables and manifests, calculates
checksums, and registers the draft resource.

Run it from the repository root:

```powershell
python resources/pet/receptor-react/build/package_resource.py `
  --source-dir <path-to-react_minmax_weighted>
```

This packager begins with the final matrices and audits. The upstream neuromaps
extraction scripts and their software environment remain in the analysis repository;
their frozen inputs and audit outputs are captured under `provenance/`.
