# GD0-DATA-005-R3 — handover

- **Status:** READY FOR FINAL CODE REVIEW R3
- **Workspace / branch / HEAD:** `gd0-data-005` / `claude/gd0-data-005` / `d0b3019ce9e57817ee072aa5bf141637b1cd8e50`
- **Scope:** F04 only; no baseline, Pine, EA, preset, parity, or spread behavior changes.

## F04

`feed_inspector.py` reuses `tick_inventory.validate_output_paths()` to validate `--m5-csv`, the selected reference CSV, and `--out` before reading any input. It rejects path aliases and existing destinations; JSON output uses exclusive creation (`x`). Four synthetic regressions check source/reference collisions, existing outputs, relative/absolute paths, hardlinks, symlinks, and Windows case aliases. Collision cases return code 2 and preserve input SHA-256.

## Evidence

- Full suite: **83/83 PASS** (79 carried forward plus four F04 regressions).
- Bundle CSV EOL audit: `.gitattributes` sets `* text=auto eol=lf`; the four R2 ZIP CSVs had CRLF, so R3 bundle copies normalize CRLF to LF only. CSV records match after newline normalization, and each R3 file byte-for-byte matches its Git diff postimage. `git apply --reverse --check` passed on the complete candidate diff.
- No real data is included or used. Spread verification remains `UNVERIFIED`; Gate 0 is not claimed.
- No commit, push, or merge.

| Synthetic CSV | R2 CRLF sequences | R3 LF sequences | R3 normalized SHA-256 |
|---|---:|---:|---|
| `pine_tv_csv_vi_SYNTHETIC.csv` | 27 | 27 | `a8c897576c11fa472006fcef97a682f199fb5e7297db5fe3991aef8227ef3fc6` |
| `pine_tv_csv_en_SYNTHETIC.csv` | 27 | 27 | `cdbe342597292df2163976288f69bc3f4a1d0a85df368ad8ac0bedf8ef893fda` |
| `feed_inspector_m5_SYNTHETIC.csv` | 8 | 8 | `161910a97e20050b5e9dd05a6dd9e1768f7409bd5c5b5da070a7810de49f3b61` |
| `tick_inventory_SYNTHETIC.csv` | 9 | 9 | `874a73a7a2ddfd2307124d4b1d1bc65f224a443543fb2816b2df69fbd127a1b2` |

## Review bundle

`C:\AI Trading Copilot-review\GD0-DATA-005_R3_final_review_bundle_20261201.zip`  
SHA-256 companion: `C:\AI Trading Copilot-review\GD0-DATA-005_R3_final_review_bundle_20261201.zip.sha256`
