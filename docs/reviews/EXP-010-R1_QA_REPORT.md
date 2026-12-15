# EXP-010-R1-QA — HistData Adapter Independent Review

**Authorization:** R1-DO-038 · **Candidate reviewed:** `7aad8b655e35a66404a042ceffc0e89d8fbcfa0e` · **Branch:** `research/r1-xauusd-quant-to-bot`

## Verdict

**REMEDIATION_REQUIRED.** Synthetic QA confirms meaningful adapter gaps. No raw pilot ZIP was present; no data was downloaded. Findings are limited to offline adapter contract review and do not authorize acquisition or backtesting.

## Findings

| Severity | Finding | Expected | Actual / reproduction |
|---|---|---|---|
| High | Blank-only CSV accepted | Reject archive with no tick rows | `test_blank_only_csv_is_accepted_as_zero_rows`: whitespace lines yield an empty iterator; `file_size` is nonzero so archive passes. |
| Medium | Resume compatibility does not bind implementation version | Reject stale/future parser or schema identity | `test_resume_missing_version_keys_can_pass`: fields are only compared between two caller-provided manifests. Matching arbitrary values (`parser_version='v'`, `schema_version='v'`) pass; constants are not enforced. |
| Medium | Redirect target policy is unchecked | Restrict redirects to approved HTTPS HistData host | `test_redirect_is_followed_without_revalidating_final_host`: downloader delegates to urllib redirect behavior; this mock confirms the final response is accepted without final URL provenance/host validation. Real redirect-chain behavior was not network exercised. |
| Low | Non-adjacent duplicate limitation | If duplicate means identical timestamp+quote, state clearly that only adjacent duplicate records are detected, or enforce the defined policy | `test_nonadjacent_same_timestamp_different_tick_is_accepted`: repeated identical tick separated by a distinct quote sharing the timestamp passes. Whether it is a duplicate depends on contract definition. |
| Low | Download error emits ResourceWarning | Close temporary-file read handle on invalid ZIP body | Existing tests pass but produce repeated unclosed-file ResourceWarnings at adapter.py:118. |

## Reviewed contract areas

- F01 raw timestamp format/calendar and Decimal quote checks: covered by existing synthetic tests; no defect observed in reviewed paths.
- F02 ordering is enforced using previous timestamp only (bounded memory); exact duplicate detection is adjacent-only. This is bounded-memory as claimed.
- F03 temporary same-directory file, no-overwrite hard-link publication and cleanup on mocked invalid-body failure: passed. Parent symlink resolves to its target; whether this violates the external-storage policy depends on whether path containment is a contract requirement.
- F04 manifest archive hash and byte-count binding: existing positive and mismatch tests pass. ZIP CRC is checked with `testzip`; CSV hashing streams in 1 MiB blocks. Status member is read whole into memory, so memory is bounded by status-file size rather than a fixed ceiling.
- F05 required keys and equality checks pass on partial/changed fields. Compatibility with current implementation constants is not checked (finding above).
- F06 POST form flow and host/protocol input checks pass existing mocks. Redirect policy and final response URL are not validated.
- F07 member naming/source month, timestamp-month check, required status member and zero-byte CSV checks are covered. Whitespace-only CSV bypasses the empty check.
- Download validation parses the entire tick stream before publishing. Mocked bad-body failure leaves no destination or temp file. No real HTTP or filesystem crash/power-loss test was performed.

## Evidence

- `python -m unittest discover -s tests -p 'test_exp010*.py' -q`: **16 passed**.
- `python -m pytest ...`: unavailable (`No module named pytest`).
- `python -m unittest discover -s tests -q`: full regression **blocked**; 8 test modules failed import because they require pytest. The unittest-compatible subset executed 24 tests, but this is not a full regression pass.
- Candidate source SHA reviewed: `7aad8b655e35a66404a042ceffc0e89d8fbcfa0e`.
- Raw pilot ZIP: unavailable in workspace; deliberately not downloaded.

Independent QA tests are synthetic and demonstrate current behavior. Implementation, protocol, and P01/R1 tooling were not modified.
