# R1-FREE-DATA-001 — Alternative Free Data Feasibility

**Authorization:** R1-DO-030 · **Priority:** P0 · **Status:** DECISION_REQUIRED
**Date:** 2026-12-15 (UTC)
**Repository:** quan0604/ai_trading_copilot · **Branch:** research/r1-xauusd-quant-to-bot
**Base HEAD:** 9fccae009e371acb4bcefbd4b9b5a2f782cb6564
**Workspace:** repository root · **Environment:** Codex Cloud / Linux

## Executive assessment

Dukascopy is the stronger **data-quality candidate** for a separate XAUUSD research dataset: its historical export documentation describes Bid, Ask and volume, and its current archive guide documents UTC tick times. HistData is a plausible **fallback candidate**: its free site lists XAU/USD and tick/M1 archives; its FAQ says the Generic ASCII tick option contains Bid and Ask, but has no warranty and declares a fixed EST (UTC−5) clock without DST.

Neither source is yet a **verified operational source in this Cloud environment**. Four bounded requests for small 2024/2025 sample windows were denied at the Cloud egress proxy before either provider returned a response; no data bytes were received, and no schema, spread, timestamp, or coverage statistics could be measured. Provider documentation and request failures are different evidence types and are kept separate below.

The recommendation is **NO-GO for empirical dataset qualification from this run; conditional GO to a separate, small PO-run feasibility probe** if DO authorizes it and the provider terms/access path are acceptable. The Requester Pays S3 archive was not accessed. No alternate source can satisfy the current OANDA-specific R1 Data Gate or replace its 2025 PIT calendar, contract-cost authority, or preregistration. Any later use needs a new, separate protocol and decision; this report does not open one.

## Scope and evidence

Reviewed the R1 master plan and preregistration; the recovery, DATA-003, CAL-001 and COST-001 reports; and tools/r1_mt5_data_export.py plus tools/r1_data_validator.py. Current R1 requires OANDA Global Markets Limited / OANDA_Global-Demo-1 / XAUUSD.sml, a single approved mode, 2024-07-01 through 2025-12-31 UTC for data/warm-up, 2025 DEV, PIT USD High calendar authority, effective-dated contract and cost evidence, and independent validation. The existing exporter and validator are deliberately bound to that identity and authority contract.

Provider documentation was checked through web research on 2026-12-15. Shell download probes ran from the selected Cloud Linux environment. The Cloud network policy denied direct HTTPS connections to both providers. The resulting CONNECT tunnel failed, response 403 is a proxy-side denial; it is **not** an HTTP 403 from Dukascopy or HistData and does not establish provider-side unavailability.

No raw sample was downloaded or written into the repository. Dukascopy’s Requester Pays S3 route was not called because it can incur data-transfer/request charges and would violate the no-purchase boundary.

## Source comparison matrix

| Dimension | Dukascopy | HistData | R1 implication |
|---|---|---|---|
| Public/free access evidence | Official historical-export page describes downloadable quotes. Current official Historical Price Data guide points to an S3 bucket using Requester Pays, requires AWS credentials, and describes request/transfer charges. Public direct-feed hourly URLs are widely used by independent tools, but I could not verify that route against a provider response here. | Official site offers free browser downloads; paid FTP/SFTP is a separate convenience service and was not used. Official FAQ lists XAU/USD and says data is organized by pair/year/month as ZIP. | Dukascopy should not be called unconditionally free: distinguish its interactive download route, unverified public direct feed, and billable Requester Pays archive. HistData browser downloads appear free, but the archive was not fetched in this environment. |
| Tick granularity / schema | Official historical-export page: Bid, Ask and trading volumes. Current archive guide describes .bi5 compressed ticks, 20-byte records, ask/bid price fields and UTC millisecond offsets; the guide warns that commodity scaling varies and must be verified per instrument. Community hourly URL pattern: {symbol}/{year}/{zero-based-month}/{day}/{hour}h_ticks.bi5; this exact endpoint was not verified by a successful request. | Official FAQ: ordered tick and M1 data; Generic ASCII tick fields are DateTime,Bid,Ask,Volume. Ask is available only in Generic ASCII tick data; M1 bars are based on Bid and do not provide a per-bar Ask. HistData says it removes volume information because it is broker-specific. | Dukascopy has richer quote metadata if access and point scale are verified. HistData tick can represent per-quote spread; its M1 and platform-specific formats cannot. Preserve original row order as a local sequence key, not as a provider-supplied exchange sequence. |
| Timestamp / timezone | Current official archive guide states UTC millisecond offsets. Price-time encoding/legacy layout and scaling still require sample verification. | Official FAQ declares “EST without daylight savings,” i.e. fixed UTC−5. A third-party decoder project reports evidence of differing underlying source/time rules in some periods; this conflicts with the vendor FAQ and is not sufficient authority. | Do not infer DST-aware New York time from HistData’s label. Verify a real sample against known session opens/closes and an independent UTC reference before converting; keep raw timestamp and conversion rule. If ambiguity remains, fail closed. |
| Spread / quote quality | Bid and Ask in historical quotes make observed feed spread calculable (ask − bid) after price-scale validation. This is Dukascopy’s quote stream, not OANDA executable spread or a guarantee of fill quality. | Generic ASCII ticks include Bid and Ask. HistData provides file status information including gaps/average tick interval and says gaps can be normal; it explicitly gives no warranty/certification. | Both could support feed-specific spread diagnostics. Neither proves OANDA spread, broker execution, or slippage. |
| Coverage available for 2024/2025 | The guide gives archive structure but no measured coverage for our selected sample dates. | Official public page lists XAU/USD but the accessible text did not provide a complete per-month inventory. A third-party project reports XAUUSD coverage from 2009-03; this is a lead, not independently verified availability. | No 2024/2025 coverage claim is certified by this task. Require per-day/hour inventory from actual downloaded samples before any full acquisition. |
| Contract / costs | Underlying provider stream does not by itself establish any chosen research venue’s CFD contract size, fees, commission, financing/swap, or execution policy. | Same limitation; XAU/USD quotes are not the R1 OANDA XAUUSD.sml contract. | Obtain cost/spec authority for the new selected execution venue or label results as quote-feed diagnostics. Never transplant OANDA 2026 or 2025 values to either feed. |
| Terms / redistribution | Dukascopy terms restrict website use to personal, non-commercial use absent written agreement, and restrict redistribution and database construction. Confirm current terms and intended research/publication use before acquisition. | HistData says downloads on its site are free, paid FTP/SFTP is optional, and its free data has no warranty. Its site terms and redistribution conditions must be reviewed before use. | Keep all raw data out of Git. Public report may record metadata and aggregate diagnostics only if terms permit. |
| Operational result here | Direct hourly GET attempts for one hour on 2024-08-15 and 2025-10-15 yielded no HTTP response from the provider: Cloud proxy denied CONNECT, 0 bytes. | Bounded GET attempts for 2024-08 and 2025-09 download routes yielded no HTTP response from HistData: Cloud proxy denied CONNECT, 0 bytes. | Empirical feasibility remains unverified. Do not convert proxy denial into a source failure or success. |

### Source documentation

- [Dukascopy historical-data export](https://www.dukascopy.com/api/data/get/historical-data-export) — says historical quotes include Bid/Ask and trading volumes.
- [Dukascopy Historical Price Data guide](https://wiki.dukascopy.com/en/development/data-export/) — current S3 cfg-public-proper-wallaby route, Requester Pays, AWS credentials, UTC daily archive structure and .bi5 record/scaling warnings.
- [Dukascopy Terms of Use](https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/) — personal/non-commercial use and restrictions on redistribution/database construction absent written agreement.
- [HistData free download page](https://www.histdata.com/download-free-forex-data/) and [FAQ](https://www.histdata.com/f-a-q/) — available formats, XAU/USD listing, Bid/Ask availability, gap status, volume absence, free browser download and declared timezone.
- [Forex Factory archive/downloader thread](https://www.forexfactory.com/thread/549773-plot-news-downloader-version-400) — free retrospective event files, event/group IDs, impact, UTC export and actual/revised values; latest archive update described through 2026-12-12, with some 2025 monthly files posted after their event months.
- [BEA calendar subscription](https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics) — calendar events include UID/DTSTAMP/SEQUENCE, but current ICS is a snapshot, not a complete historical schedule-change stream; returned records include a common 2025 DTSTAMP.
- [ALFRED documentation](https://fred.stlouisfed.org/docs/api/fred/alfred.html) — vintages of published economic observations; this is not a point-in-time archive of the full FX calendar’s scheduled events and impact labels.
- [Independent Dukascopy/HistData decoder reference](https://github.com/radiusred/tradedesk-marketdata) — useful secondary evidence about archive shapes and timezone conversion hazards; not provider authority. Its HistData time-rule findings differ from HistData’s published fixed-EST statement and need direct sample validation.

## Bounded sample-download evidence

The intended windows were deliberately small and did not include the 2026 HOLDOUT. Dukascopy GET requests used one hourly file; HistData requests targeted one month route (the official browser form normally requires selecting platform, format, symbol, year and month). All files were directed to /tmp, not the repository.

| Provider | Requested window | Probe | Observed result | Bytes / parse result |
|---|---|---|---|---|
| Dukascopy | 2024-08-15 00:00–01:00 UTC | https://datafeed.dukascopy.com/datafeed/XAUUSD/2024/07/15/00h_ticks.bi5 | curl reported CONNECT tunnel failed, response 403; transfer code http=000 | 0 bytes; no .bi5 to decompress |
| Dukascopy | 2025-10-15 00:00–01:00 UTC | https://datafeed.dukascopy.com/datafeed/XAUUSD/2025/09/15/00h_ticks.bi5 | Same Cloud proxy CONNECT denial; http=000 | 0 bytes; no schema/UTC/spread/coverage checks possible |
| HistData | 2024-08 (one selected monthly tick route) | https://www.histdata.com/download-free-forex-data/?/ascii/tick/XAUUSD/2024/8 | Cloud proxy CONNECT denial before provider response; http=000 | 0 bytes; no ZIP/CSV to inspect |
| HistData | 2025-09 (one selected monthly tick route) | https://www.histdata.com/download-free-forex-data/?/ascii/tick/XAUUSD/2025/9 | Same Cloud proxy CONNECT denial; http=000 | 0 bytes; no ZIP/CSV to inspect |

**Data-quality summary:** ticks=not measured; Ask/Bid validity=not measured; negative/zero spread=not measured; duplicate/out-of-order timestamps=not measured; UTC conversion=not measured; daily/hourly coverage=not measured; provider error vs empty market hour=not distinguishable. No zero-row result from the provider was observed. The probe is a verified network-path failure in Cloud, not a verified source-data failure.

A successful follow-up probe must save, privately and outside Git, the exact raw file, source URL, acquisition UTC, file size/hash, parser/version, decoded row count, first/last UTC, per-row validity checks, timestamp duplicates/order, spread quantiles, and expected-session coverage. For Dukascopy, additionally document the XAUUSD price divisor with independent price-point checks. For HistData, preserve its unmodified timestamp string and test the vendor timezone statement against the actual 2024 and 2025 samples, including US/EU DST crossover weeks.

## Calendar feasibility: retrospective is not PIT

A new search found a free Forex Factory community archive with currency, impact, description, event/group IDs, UTC exports and actual/revised values. The archive is useful for **retrospective descriptive event lists** and likely calendar sensitivity work. Its present-day aggregate and monthly files posted after event months do not show what an operator knew at each historical London Open or H2 signal/entry cutoff, nor when each event was first added, rescheduled, downgraded, cancelled, or changed. Actual/previous revisions are revisions to released values, not proof of schedule-history timestamps. It cannot supply known_at_utc merely by assigning the event time or archive download time.

Official BEA/BLS release schedules can corroborate selected agencies’ planned release dates/times, but do not provide the complete “USD High” taxonomy or all relevant event types. The BEA subscription’s DTSTAMP and SEQUENCE fields are useful metadata, but a single current subscription snapshot is not a full change log. ALFRED preserves vintages of published economic values, not the complete advance calendar schedule. MQL5’s current calendar export limitation remains as documented in CAL-001. Therefore:

- A retrospective calendar can support a separately labeled exploratory analysis or event-window descriptive check, with exclusions and missing days explicit.
- It does **not** meet the present R1 PIT authority, does not certify “no event” days, and cannot unlock current preregistered H1/H2 DEV.
- A new prospective program can capture timestamped, hashed calendar snapshots before every relevant decision cutoff, with event identity, taxonomy mapping, source timezone and explicit change/cancellation state. It must define source, cadence, outage handling and USD-impact mapping before signals are examined.

## Conservative cost model for a new source

A replacement quote feed has its own spread and does not reveal the execution costs of OANDA or any unselected broker. A defensible model for a **new, separately approved research protocol** would:

1. Use each source’s observed Bid/Ask for fills on the correct side (long entry at Ask, long exit at Bid; short entry at Bid, short exit at Ask). This realizes the source’s recorded spread once; do not subtract modeled spread a second time.
2. Calculate spread distribution by UTC/session and market state from verified raw ticks (at least median and upper-tail quantiles such as p90/p99), with outliers and daily/weekly reopen windows reported. Freeze any chosen percentile/scenario before examining strategy PnL.
3. Keep additional slippage as a distinct stress sensitivity. The source’s quotes are not execution or fill evidence; without a matched executable broker record, label slippage as an assumption and do not claim it is measured. Set the stress values and any stop-fill rule in a new preregistration, not after seeing outcomes.
4. Include commission, fees and financing only from effective-dated terms for the chosen execution venue and instrument. Do not assume zero. If the research design forces flat closure before that venue’s documented rollover and verifies all positions close before it, overnight financing may be out of scope by design; otherwise historical financing evidence is required. The selected feed alone cannot determine the rule.
5. Report gross quote-feed results separately from net results under each predeclared cost scenario. If verdicts change under plausible stress cases or missing fees cannot be bounded, declare cost validity unresolved and do not issue a net-of-cost conclusion.

This is a protocol recommendation, not an executable current R1 cost manifest. No spread observations or cost rates were available from the failed download probes.

## P01 module reuse and required adaptation

| Existing module | Reusable parts | Adaptation required before a new source can be validated |
|---|---|---|
| tools/r1_data_validator.py | Numeric finite/positive quote checks; Ask >= Bid; monotonicity and duplicate-row handling; partition bounds/hash/count/readback checks; coverage, sessions, warm-up/ATR seed checks; fail-closed missing authority behavior. | Identity is locked to DATASET_ID=R1-DEV-XAUUSD-SML-2025, OANDA company/server, XAUUSD.sml, USD, and OANDA’s expected symbol spec/timezone. Add a separately named dataset identity and source-specific adapter/manifest; do not bypass or weaken R1 registries. Replace source-specific timezone/session/cost/spec evidence and calendar provenance. |
| tools/r1_mt5_data_export.py | Half-open UTC partitions, safe paths, no-overwrite/resume protection, bounded chunk export pattern, manifest hashing and fetch/filter/write accounting. | It calls the MetaTrader5 client and enforces OANDA Demo identity; it cannot fetch .bi5 or HistData ZIPs. A new source adapter must implement restrained HTTP/browser acquisition, response status distinctions, raw-byte hash, decode, UTC mapping, stable file-row sequence and explicit provider errors vs empty hours. Keep raw files outside Git. |
| tools/mql5/R1_ExportEconomicCalendar.mq5 and current calendar exporter | Existing CSV/authority validation concepts and explicit account guard. | It queries terminal calendar state; it does not export archived PIT schedule history. It is not a substitute for prospective snapshot collection or a retrospective revision log. |
| Existing manifests and preregistration | Schema concepts: instrument identity, timestamp basis, single source mode, partitions, hashes, sessions, costs, calendar, warm-up and independent review. | Create new, versioned source manifests and protocol outside the current preregistration. Separate quote_source from execution_venue; record licensing/terms, source version, price scale, timezone rule, coverage inventory, cost assumptions and limitations. Current manifest constants must not be repurposed to claim equivalence. |

Existing modules are quality/integrity building blocks, not proof the alternative feed passes. No production code was changed in this task.

## Proposed separate research protocol and GO/NO-GO

### Protocol outline (requires a new DO authorization)

1. **Select and authorize source/terms.** Prefer Dukascopy only if DO confirms permitted use, a no-charge retrieval route is operational, XAUUSD coverage and price scaling are demonstrated, and terms permit the intended private analysis. Otherwise consider HistData’s free browser files after a successful sample and timezone test. No paid feed or Requester Pays request is implied.
2. **Pilot data only.** Retrieve bounded 2024 and 2025 samples across DST regimes, normal sessions, reopening and quiet hours. Verify source schema, both sides, price scale, raw timestamps, row order, UTC mapping, duplicate timestamps, bad quotes, spread distribution, gaps, and expected trading-session calendar. Compare overlapping timestamps/prices between providers where possible; differences are diagnostics, not grounds to blend the feeds.
3. **Freeze a distinct data contract.** Use new dataset/source IDs; define timestamp basis, price units, session schedule, source hashes, partition conventions, explicit missing-data states, warm-up rules, cost method, and whether the purpose is descriptive/exploratory or confirmatory. Preserve one feed per run; no stitching provider gaps with the other feed.
4. **Build prospective PIT calendar if filtering is retained.** Capture immutable calendar snapshots before every relevant decision time, store capture_utc, provider/version, event and occurrence IDs, currency/impact taxonomy, scheduled time/time mode, cancellations/changes, and SHA-256. Test missed captures and feed outages as fail-closed. Do not backfill historical known_at_utc from a retrospective calendar.
5. **Only after data and authority review, propose new dates and preregistration.** Define new development/holdout boundaries, sample-length rationale, hypotheses, cost stress cases, gates, and exclusions before viewing strategy results. Current R1 2025 DEV and 2026 HOLDOUT are not inherited, reopened, or shifted by this proposal.

### GO conditions

- Provider endpoints or manual workflow return real sample files from both 2024 and 2025; acquisition is permitted and repeatable without charge under the chosen terms.
- Two-sided quote schema, XAUUSD price scale, UTC mapping, row order, spread validity and session coverage pass documented independent checks across DST boundaries.
- Gaps are distinguishable from provider errors and market closures; a small sample is not represented as year-round completeness.
- The new venue/instrument/cost semantics are explicit, and a predeclared cost model bounds spread, slippage, commission/fee and rollover financing.
- Any news filter used in a confirmatory test has prospective, timestamped PIT snapshots and a frozen taxonomy; otherwise the program is explicitly non-confirmatory and calendar-dependent claims are excluded.
- DO approves source use/terms, new research scope and a separate preregistration; an independent reviewer signs off data readiness before any strategy run.

### NO-GO conditions

- Cloud/PO cannot retrieve even bounded real files; either source has missing years/windows or unresolvable timestamp, scaling or quote semantics; meaningful gaps cannot be distinguished from missing requests; intended use conflicts with source terms; the test requires OANDA-specific inference; historical costs cannot be bounded; or a confirmatory calendar filter lacks contemporaneous PIT snapshots.
- Any result would need to reuse current OANDA authority registries, current 2025 preregistration or current gate names to imply equivalent evidence.

**Current verdict:** `NO-GO — sample data not empirically verified in Cloud; no alternate-source Data Readiness authority established.` **Next decision:** DO may authorize a PO-run bounded sample-download task or stop the free-source path. This report does not authorize that follow-up.

## Acceptance criteria and boundaries

| Requirement | Result |
|---|---|
| Compare Dukascopy and HistData as main/fallback candidates | PASS_WITH_LIMITS — source documentation and limitations reviewed; empirical source quality remains unknown |
| Attempt 2024 and 2025 small windows; no 2026 HOLDOUT download | BLOCKED_BY_CLOUD_EGRESS — four bounded provider GETs, all denied by proxy before provider response; no data downloaded |
| Verify Bid/Ask, UTC, schema, spread, coverage from sample bytes | NOT_VERIFIED — zero sample bytes; no provider quality result asserted |
| Assess free calendar vs PIT | PASS — retrospective FF archive and official snapshots do not prove historical schedule state at each cutoff; new prospective snapshots are feasible in principle |
| Cost model, P01 reuse and new protocol | PASS_WITH_LIMITS — design proposal only; no source cost/contract evidence generated |
| Keep boundaries | PASS — no OANDA contact, purchase, current preregistration change, strategy backtest, DEV/HOLDOUT, code change, or raw-data commit |

## Change and Git evidence

This report is intended to be committed with a matching CHANGELOG.md entry. Base 9fccae009e371acb4bcefbd4b9b5a2f782cb6564; branch research/r1-xauusd-quant-to-bot; requested repository remote origin (https://github.com/quan0604/ai_trading_copilot.git). Commit/push and remote-ref verification are recorded in the task handoff after completion.
