# R1-DATA-RECOVERY-001 — Data Recovery Decision Package

**Task:** `R1-DATA-RECOVERY-001` · **Authorization:** `R1-DO-028` · **Phase:** `P02` · **Priority:** `P0`
**Status:** `DECISION_REQUIRED`
**Date:** 2026-12-15 (UTC)
**Repository:** `quan0604/ai_trading_copilot` · **Branch:** `research/r1-xauusd-quant-to-bot`
**Base HEAD:** `57a07fec24c2b59c24c6f09a968bb7697d79f61c`

## Decision summary

P02 is blocked by missing historical evidence and authority; it is not a tooling-only issue. The current evidence does not support a full DEV export or Data Readiness certification. Keep readiness at `DATA_PARTIAL` and the authority reports at `BLOCKED_DATA_AUTHORITY`. Do not start P03/P04, enable M1, or use DEV/HOLDOUT data until the listed authorities are resolved and independently reviewed.

**Recommended order:** (1) PO sends the broker request below and performs the bounded, read-only MT5 checks in the checklist; (2) Data/DO assess returned records against the evidence requirements, without inferring historical facts from current settings; (3) if critical history is unavailable, DO decides whether to close/park the current confirmatory R1 plan or authorize a separately preregistered prospective program. Alternate free feeds may be used only for a clearly isolated exploratory study with explicit limits and no current-gate claims.

No source survey is repeated here. Recovery judgments rely on the evidence already recorded in R1-DATA-003, R1-CAL-001, and R1-COST-001.

## Scope and evidence basis

This package consolidates:

- [`R1-DATA-003_ACQUISITION_REPORT.md`](R1-DATA-003_ACQUISITION_REPORT.md): OANDA Demo probe, incomplete tick coverage, M1 probe failures, timestamp/session uncertainty, and no full export.
- [`R1-CAL-001_AUTHORITY_REPORT.md`](R1-CAL-001_AUTHORITY_REPORT.md): no qualifying 2025 USD High calendar with historical point-in-time (`known_at_utc`) evidence; 365 days remain unassessed.
- [`R1-COST-001_AUTHORITY_REPORT.md`](R1-COST-001_AUTHORITY_REPORT.md): no 2025 OANDA `XAUUSD.sml` contract spec, commission/fee/swap authority; M1 spread evidence is also missing.
- [`R1_MASTER_IMPLEMENTATION_PLAN.md`](../research/R1_MASTER_IMPLEMENTATION_PLAN.md), [`R1_TASK_BREAKDOWN.md`](../research/R1_TASK_BREAKDOWN.md), and the locked [`R1_PREREGISTRATION.md`](../research/R1_PREREGISTRATION.md).

The reports were produced at earlier checkpoints; this task starts from the supplied base HEAD above. Their statements are treated as recorded evidence, not newly re-probed facts. No new external source survey, MT5 access, or data acquisition was performed for this decision package.

## P02 blocker matrix

| ID | Blocker / evidence gap | Current evidence | Dependency / owner | What closes it | Gate effect |
|---|---|---|---|---|---|
| B1 | Real tick coverage and warm-up for OANDA `XAUUSD.sml`, `[2024-07-01, 2026-01-01)` UTC | Probe found rows in 16/26 sampled windows (7,270 ticks); 10 sampled windows empty; sampled 2024 windows empty. This is a bounded probe, not a coverage inventory proving complete sessions. | PO gathers bounded MT5 evidence; Data reconciles broker response; DO decides permitted acquisition mode. | Broker-side historical tick availability/retention evidence plus approved, identity-guarded export and partition/session coverage, including ≥100 complete D1 and ≥200 complete M15 warm-up bars, timestamped and hashed. | Cannot certify real-tick mode or run full export. M1 is not an automatic substitute. |
| B2 | Historical timestamp basis, UTC mapping, session calendar, holidays and early closes | Current epoch interpretation differs from UTC by about two hours; historical basis/DST and session/holiday evidence are unverified. Empty probes cannot be labeled holidays. | PO can capture current server/UTC pairs and MT5-observable settings; OANDA must supply historical server-time/DST/session evidence or a reliable archive; Data/DO review. | Effective-dated timezone/offset history, simultaneous time references covering DST boundaries, official session/holiday/early-close schedule, and evidence that maps every included bar/tick to UTC. | Invalidates coverage and session construction if unresolved; blocks data readiness and downstream ATR/session calculations. |
| B3 | 2025 calendar authority with cutoff-time PIT | No acquired CSV qualifies. 365/365 days are `NOT_ASSESSED_SOURCE_DATA_NOT_ACQUIRED`; no verified no-event days. Current MQL5 calendar API/export cannot recreate historical schedule edits or `known_at_utc`. | PO may provide archived source snapshots; broker may confirm whether it retains dated calendar snapshots/change logs. Data/DO assess taxonomy, IDs, timestamps and completeness. | Hash-verified, dated snapshots/change log proving schedule state known at H1/H2 decision cutoffs, event/occurrence IDs, USD High taxonomy mapping, UTC/time-mode, and explicit verified no-event days covering the required year/windows. | Prereg requires fail-closed calendar handling. Without this, no DEV result can be valid under current preregistration. |
| B4 | Historical costs and `XAUUSD.sml` contract specification effective in 2025 | Public pages and 2026 probe/deal records do not establish 2025 terms. 2026 values cannot be carried backward. | PO requests effective-dated records from OANDA; DO reviews provenance and scope; independent QA validates hashes and fields. | Evidence tied to entity/server/account currency/symbol and `[2025-01-01, 2026-01-01)` for commission, fees, swap long/short and contract fields (digits, point, size, volume min/step, stops level, calculation mode); provenance and SHA-256. | Blocks both tick and M1 cost accounting and position sizing/valuation. Never assume zero or infer from current values. |
| B5 | M1 fallback authority and representative spread table (conditional path) | No M1 decision approval; registries are empty. Existing table is Nov 2026 aggregated M5, not raw bid/ask and outside required Jan–Oct 2026 window. | DO must separately decide whether M1 may be considered; PO can only probe/export if authorized; Data validates source sequence and samples. | Explicit DO approval plus contract-compliant raw bid/ask evidence for required months/hours, ≥30 valid samples per required UTC hour as specified by validator/prereg, provenance/hash, and compatible parity mode. | M1 remains locked. Passing spread checks would not cure B1–B4 or grant permission by itself. |
| B6 | Authority registries, partition manifest, full export and independent readiness review | Export manifest has no partitions; required broker probe/session/M1 decision/spread registries are empty; full export was correctly not run. | Requires B1–B5 as applicable, then R1-DATA-004 independent review and R1-DATA-GATE-001 decision by TL. | Complete evidence-bound manifests, matching fetch/filter/write/readback counts and hashes; independent coverage/seed/cost/calendar review; TL signed Data Gate. | P03 stays closed; P04 engine work cannot start. |

### Dependency order

`Broker identity and historical availability (B1)` + `timestamp/session authority (B2)` + `calendar PIT authority (B3)` + `2025 costs/spec (B4)` → one permitted acquisition mode and immutable manifests → conditional M1 approval/spread evidence only if selected (B5) → full export/readback → independent `R1-DATA-004` → `R1-DATA-GATE-001` → P03/P04 consideration. A current MT5 verification can inform acquisition but cannot substitute for a missing historical archive. A pass on one row does not waive another.

## Recovery options

| Option | Authority fit for current R1 | Direct cost | Effort / feasibility | Research validity and limits | Assessment |
|---|---|---|---|---|---|
| A. Recover from OANDA: historical tick/M1 availability, server/session history, effective-dated 2025 costs/spec and any archived calendar records | Highest potential fit if source records explicitly cover the correct legal entity, Demo server, symbol, dates, and PIT needs. Broker data still requires independent verification. Calendar authority may remain unavailable if OANDA does not retain snapshots. | No data purchase proposed; possible staff/broker response delay or fees are unknown and must not be assumed. | PO prepares/sends request; wait for broker response; Data audits completeness. Tick retention may be unavailable or incomplete. | Best chance to preserve original broker/symbol/mode and current 2025 DEV design. A response saying records are unavailable is useful evidence but does not itself make the dataset valid. | **Priority 1.** Ask for specific artifacts and a written statement of unavailable items. |
| B. Use a free alternate historical price feed (for example, public/free XAUUSD archives) | Does not establish OANDA `XAUUSD.sml` identity, CFD contract, broker spread, execution quotes, or session mapping. Third-party economic calendars also do not establish historical PIT `known_at_utc` unless preserved snapshots are supplied. | Nominally free; acquisition, cleaning, storage, and review still cost time. Licensing/redistribution terms need checking before use. | Medium to high: map symbol/units/timezones, audit gaps/outliers, harmonize sessions and quote semantics. | Changes the data generating process. Cannot be pooled with OANDA or represented as confirmatory DEV/HOLDOUT evidence under current preregistration. May test pipeline behavior or support a separately labeled exploratory robustness exercise. | Not a recovery of current authority. Use only under explicit isolated exploratory scope or a new DO-approved program. |
| C. Isolated exploratory analysis, without changing preregistration | No authority to clear current gates; can use a clearly labeled alternate feed or incomplete current evidence only for descriptive questions that do not masquerade as a preregistered test. | Low to medium depending on source and analysis. | Medium: define an isolated dataset, freeze its source/version, document exclusions, and keep artifacts separate from confirmatory ledgers. | Useful for learning about data sensitivity, pipeline mechanics, or whether results appear feed-dependent. Selection/data-quality bias and lack of preregistered authority prevent claims about H1/H2 success or failure. | Available only as a separately authorized exploratory task; never changes current verdict. |
| D. Start a new prospective data program | Can create strong prospective provenance if broker and collection are approved, clocks are recorded, calendar snapshots are captured at decision time, and fees/spec are archived as effective-dated records. | Unknown; could require platform/broker setup and sustained monitoring. No purchase authorized. | High and calendar-time dependent. Requires collection controls, monitoring, a new sample window, and independent QA. | Does not recreate 2025 or restore the locked DEV/HOLDOUT. Existing preregistration cannot be silently shifted; new dates, holdout boundaries, and protocol require a new preregistration/DO authorization. | Contingency if retrospective recovery fails and the research question remains worth pursuing. |

## Recommended decision and decision gates

1. **Authorize PO recovery actions only:** send the draft request below; on MT5 Windows, perform the bounded checks in the PO checklist. Keep all raw data, account identifiers, credentials, and unredacted statements off Git.
2. **Triage the response:** inventory received artifacts, effective periods, identity, timezone, source, completeness, and hashes. Record missing evidence as missing; do not infer holidays, zero cost, or historical settings.
3. **Proceed with current R1 only if all applicable blockers close:**
   - **GO to acquisition review (not to DEV):** broker tick coverage/identity and UTC/session mapping are evidenced; calendar PIT and 2025 cost/spec authority meet their contracts; the DO has selected and documented a single permitted mode; applicable manifests/registries are complete. Then complete full export, readback, independent `R1-DATA-004`, and a separate TL Data Gate.
   - **NO-GO for current confirmatory R1:** any required historical authority remains unavailable, ambiguous, or unverifiable; the feed cannot meet required coverage/warm-up; PIT calendar evidence is absent; cost/spec evidence is not effective-dated; or the only proposed remedy is an unapproved alternate feed/M1 mode. Keep P02 blocked and do not enter P03/P04.
4. **If NO-GO:** DO chooses to park/close the current research path or authorize (a) an isolated exploratory question with no current gate claim, or (b) a distinct prospective program with a new preregistration and date windows. Those are separate decisions; neither is implied by this package.

**Decision requested:** select `A — pursue broker recovery and return for evidence review` (recommended), `B — park/close current R1 if broker cannot recover the evidence`, or `C — authorize a separately scoped exploratory/prospective proposal`. No option here grants data purchase, M1, DEV, HOLDOUT, or a preregistration change.

## Draft request to broker (English; for PO to send)

**Subject:** Request for historical MT5 data, instrument terms and server-session records — XAUUSD.sml / OANDA Global Markets Limited

Dear OANDA Support,

I am reviewing historical data and instrument terms for the MetaTrader 5 demo environment associated with OANDA Global Markets Limited. Could you please confirm whether you can provide the records below, or direct me to the team that can? This is a records request only; please do not make any changes to my account or trading settings.

**Requested scope**

- MT5 server: `OANDA_Global-Demo-1`
- Instrument: `XAUUSD.sml` (please identify any historical symbol-name changes or mapping to another instrument)
- Account currency: USD
- Historical market-data interval: `[2024-07-01 00:00:00 UTC, 2026-01-01 00:00:00 UTC)`
- Instrument terms and trading costs effective during: `[2025-01-01 00:00:00 UTC, 2026-01-01 00:00:00 UTC)`

**1. Historical quote and bar availability**

Please confirm whether server-side historical real ticks (bid/ask, timestamps, and available flags/sequence information) are retained for the requested interval and symbol. If possible, please provide the available date ranges, known gaps, timestamp basis/timezone, and any restrictions or retention limits. Please also confirm M1 bar availability for the same interval, separately from tick availability, and explain whether an empty response for a requested interval means no retained data, a market closure, or another condition.

**2. Server time and trading sessions**

Please provide the MT5 trade-server timezone and UTC offset history applicable to this server over the requested interval, including daylight-saving transitions. Please provide the effective-dated XAUUSD.sml trading sessions, weekly closures, holidays, and early closes for 2024–2025, if available. If the historical timezone/session records are not retained, please confirm that limitation.

**3. 2025 contract specification and charges**

For `XAUUSD.sml` on the named server, please provide effective-dated 2025 MT5 specifications, including digits, point/tick size and value, contract size, minimum/maximum volume and volume step, stops/freeze levels, calculation mode, and any symbol changes. Please also provide the applicable commission, fees, and long/short financing or swap schedule, including rollover timing and any changes during 2025. If demo terms differ from live terms, please identify which terms applied to this demo server.

**4. Historical economic-calendar records (if available)**

If OANDA or MT5 retains dated calendar snapshots or schedule-change history for 2025, please confirm whether it can be provided with event/occurrence identifiers, impact/currency classifications, scheduled UTC time or source timezone/time mode, and timestamps showing when each schedule version became available or changed. A current calendar export alone would not establish the historical schedule state at earlier decision times, so please identify whether such point-in-time records exist. If they do not, please confirm that they are unavailable.

For any files or statements, please include the source, applicable server/instrument and effective dates, generation/export time, and a checksum or other way to verify integrity. Redacted documentation is acceptable. I will not send passwords, account numbers, tokens, or other credentials by email.

Thank you,
[PO name]

## PO_ACTION_REQUIRED — MT5 Windows checklist

Perform only in the authorized Demo terminal. Do not change terminal configuration, request a paid product, run full export, or send account credentials. Keep unredacted outputs local; redact account number, login, personal paths, and unrelated history before sharing.

### A. Checks PO can perform and evidence now

- [ ] Confirm the terminal is the intended OANDA Global Markets Limited Demo server `OANDA_Global-Demo-1`, account currency USD, and symbol `XAUUSD.sml`. Share a redacted screenshot or text summary of company/server/currency/symbol and terminal build; do not share login/account number.
- [ ] Record current symbol specification shown by MT5 (digits, point/tick size/value, contract size, min/max/step, stops/freeze level and calculation mode where exposed). Label it **current observation only**, with UTC capture time and SHA-256 if exported. It cannot establish 2025 values.
- [ ] Record simultaneous broker/server clock and an independent UTC clock at capture; repeat around a DST boundary if a future authorized collection spans one. Label it **current mapping only**; do not apply an offset retroactively.
- [ ] Using only read-only, bounded queries permitted by existing instructions, record availability outcomes for the already identified empty/affected windows and a few known-positive windows. Include requested bounds, API/result status, row counts, timestamp interpretation and terminal build. Do not label an empty query as a holiday or server deletion without broker evidence.
- [ ] If already available in the terminal, export/redact 2025 demo statements or deal history that show commission, fee and swap fields, plus any dated specification/charge notices already held. Preserve original locally; share only minimized, redacted evidence and its hash. A 2026 statement or current spec is not a 2025 substitute.
- [ ] If MT5 exposes dated calendar files/snapshots already stored locally, preserve capture/source timestamps and hashes and report their exact date range. A calendar export generated today only verifies current database content and does not establish historical `known_at_utc`.

### B. Historical records that require broker archive or independent contemporaneous archive

- [ ] Obtain broker confirmation/records for tick retention and the specific gaps, session hours, holidays/early closes, historical server timezone/UTC offsets, and 2025 contract/cost terms.
- [ ] Obtain calendar snapshots/change logs with trustworthy capture times before the relevant H1/H2 cutoffs, if they exist. Neither a present-day MT5 calendar export nor an ordinary archived event list proves `known_at_utc`.
- [ ] If the broker cannot provide an item, request an explicit written statement of unavailability and retention policy. This documents the blocker; it does not satisfy the authority requirement.

### C. Return package to Data/DO

- [ ] Send the broker response and selected redacted evidence through the approved private channel, with file names, source, effective period, capture time, SHA-256, and any redactions.
- [ ] Do not send raw tick/bar CSVs, credentials, account identifiers, or unredacted statements through Git. Do not populate authority registries or change a status to `APPROVED` yourself.
- [ ] Wait for Data reconciliation, independent review and written DO/TL decision before any full export or phase transition.

## Stop point

This task stops at `DECISION_REQUIRED`. No broker request was sent, no MT5/Windows action was performed, no data was bought or acquired, no production or preregistration file was changed, and no M1/DEV/HOLDOUT permission was granted.
