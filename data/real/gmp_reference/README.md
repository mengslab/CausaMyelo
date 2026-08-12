# Real GMP Reference Data Zone

Canonical accession: **GSE150344**.

The processed GEO H5 is intentionally not bundled. Use:

```bash
sh run.sh --fetch-reference
```

Then build the reference with explicit sample-map confirmation:

```bash
sh run.sh --build-reference --confirm-series-order-map
```

Generated local files such as the downloaded H5, source freeze, and reference model are runtime real-data artifacts and are not part of the immutable lightweight source archive.
