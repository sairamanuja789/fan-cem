# Protected baseline: the original fan

Recorded 2026-12-28 from the restored original design, before any new tool was added.

- `geometry.json`: every part's size, position, volume, mass and validity, measured on a fresh rebuild.
- `files.sha256`: hashes of all 181 project files, including the generated meshes that git leaves out.

`scripts/fan.py regress` rebuilds the original and compares it with this record. Do not edit these files to make a check pass.
