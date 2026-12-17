# Provenance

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
