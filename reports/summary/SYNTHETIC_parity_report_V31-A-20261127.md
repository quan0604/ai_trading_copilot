> **SYNTHETIC - KHONG PHAI DU LIEU THAT.** Bao cao mau de kiem tra cong cu. Khong dung lam ket qua chien luoc.

# Bao cao parity - V31-A-20261127

- Cong cu: parity.py 0.4.0-GD0-DATA-005 (Pine 3.1.1 chinh thuc; EA 1.1)
- Cua so (thoi diem dong nen, UTC): tu 2026-11-03T09:55:00Z (bao gom) den 2026-11-03T11:30:00Z (loai tru)
- Cua so: tuy chinh (--from/--to), khong phai cua so mac dinh
- Pine: phien ban `3.1.1`, so dong AUDIT2: 24
- EA: RUN_ID `1793600000`, so file: 9

## 1. Ket luan ky thuat

**UNVERIFIED: chua du dieu kien ket luan (xem ly do o muc 1)**. Day chi la ket luan ky thuat, khong tuyen bo Gate.

Ly do chua ket luan duoc:
- Pine Pine start state tai auditFrom: META/SUMMARY khong ghi snapshot vi the/equity tai auditFrom; can PO xac nhan vi the mo truoc cua so
- Pine Pine export completeness: SUMMARY la bo dem toan chart history, khong co sentinel/chot so dong de chung minh log export khong bi cat
- EA META warmup/start-state evidence: thieu warmup_requested_bars, warmup_received_bars, warmup_status, warmup_first_bar_server, warmup_first_bar_close_utc_ms, warmup_last_bar_server, warmup_last_bar_close_utc_ms, indicator_min_idx, ema_fast_seed_fraction_left, ema_slow_seed_fraction_left, ema_trend_seed_fraction_left, warmup_replay_mode, start_state_position, start_state_equity_tv, start_state_note
- Contract feed identity: Pine feed/provider=OANDA; EA META 1.1 khong ghi provider tuong duong. Can feed_compare tren OHLC that; khong tu xep broker.
- Contract risk percentage: thieu Pine riskPct hoac EA risk_pct
- Contract slippage ticks: thieu Pine modelSlipTicks hoac EA slip_ticks
- spread verification UNVERIFIED (UNVERIFIED: EA BAR estimate is provisional; independent evidence, provenance, and window coverage are not established); diagnostic tolerance is provisional only

## 2. So luong tin hieu

| Chi tieu | Gia tri |
|---|---|
| TV (ORDER trong cua so) | 5 |
| EA (SIGNAL trong cua so) | 5 |
| MATCHED | 3 |
| TV_ONLY (EA thieu) | 1 |
| EA_ONLY (EA thua) | 1 |
| WRONG_DIRECTION (cung khoa, nguoc huong; dem trong ca hai tong) | 1 |
| DUPLICATE_TV (trung lap phia TV, khong tang MATCHED) | 0 |
| DUPLICATE_EA (trung lap phia EA, khong tang MATCHED) | 0 |
| AMBIGUOUS (khoa co trung lap, ban ghi don chua giai quyet) | 0 |
| INVALID_DATA (khong dua vao so khop; liet ke o muc 5) | 0 |
| Ngoai cua so (TV / EA) | 1 / 0 |

## 3. Chi so

| Chi so | Cong thuc | Gia tri |
|---|---|---|
| Jaccard parity | M / (TV + EA - M) | 42.86% |
| Recall | M / TV | 60.00% |
| Precision | M / EA | 60.00% |

Mau so bang 0 hien thi N/A (khong coi la 100%). Nguong 90% la de xuat cua Leader, PO chua phe duyet; khong phai ket luan Gate.

## 4. Doi chieu bo sung: List of trades (chi dem entry)

Khong co file --tv-trades; muc nay khong duoc tinh.

## 5. Chi tiet mismatch va ban ghi khong hop le

| Phan loai | Thoi diem dong nen (UTC) | Huong TV | Huong EA | Nguyen nhan | Trang thai | Tham chieu |
|---|---|---|---|---|---|---|
| TV_ONLY | 2026-11-03T10:30:00Z | 1 | - | FILL | HYPOTHESIS | pine_audit_v311_SYNTHETIC.txt:13 |
| EA_ONLY | 2026-11-03T10:45:00Z | - | 1 | UNKNOWN | OPEN | EMA920_v11_V31-A-20261127_1793600000_SIGNAL.csv:4 |
| WRONG_DIRECTION | 2026-11-03T11:00:00Z | 1 | -1 | UNKNOWN | OPEN | pine_audit_v311_SYNTHETIC.txt:15 |

Chi gan nguyen nhan khi co bang chung (file --evidence). Mac dinh la UNKNOWN / OPEN.

## 6. Chenh gia (chi cap MATCHED)

Dung sai: 0.125000 (0,5 x median spread 0.250000; PROVISIONAL / UNVERIFIED)

| Chi tieu | Giai doan | So sanh | Trung vi | Lon nhat | Vuot dung sai (provisional neu unverified) | Thieu 1 ben | NA ca hai (bat buoc) | Khong ap dung |
|---|---|---|---|---|---|---|---|---|
| entry_expected | du kien | 3 | 0.0000 | 0.0000 | 0 | 0 | 0 | 0 |
| sl_initial | du kien | 3 | 0.0000 | 0.5000 | 1 | 0 | 0 | 0 |
| tp1_expected | du kien | 3 | 0.0000 | 0.0000 | 0 | 0 | 0 | 0 |
| tp2_expected | du kien | 3 | 0.0000 | 0.0000 | 0 | 0 | 0 | 0 |
| entry_fill | sau fill | 3 | 0.0000 | 0.0000 | 0 | 0 | 0 | 0 |
| sl_initial_fill | sau fill | 3 | 0.0000 | 0.0000 | 0 | 0 | 0 | 0 |
| tp1_post_fill | sau fill | 3 | 0.0000 | 0.0000 | 0 | 0 | 0 | 0 |
| tp2_post_fill | sau fill | 3 | 0.0000 | 0.0000 | 0 | 0 | 0 | 0 |
| tp1_fill | thoat TP | 1 | 0.0000 | 0.0000 | 0 | 0 | 0 | 2 |
| tp2_fill | thoat TP | 1 | 0.0000 | 0.0000 | 0 | 0 | 0 | 2 |
| sl_final | sau fill | 3 | 0.0000 | 0.0000 | 0 | 0 | 0 | 0 |

Quy uoc: initial SL so voi initial SL; TP du kien so voi TP du kien; TP sau fill so voi FILL/POSITION;
thoat TP chi so khi ca hai ben co TP khop; SL cuoi so voi SL cuoi. Khong so SL exit voi TP.
NA ca hai ben o muc bat buoc se chan PASS (khong duoc coi la khop).

## 7. Kiem tra completeness va CONFIG_ID

| Pham vi | Kiem tra | Trang thai | Chi tiet |
|---|---|---|---|
| PINE | phien ban | OK | 3.1.1 (chinh thuc) |
| PINE | META duy nhat | OK | 1 dong |
| PINE | CONFIG_ID trong META | OK | V31-A-20261127 |
| PINE | timeframe | OK | META timeframe = 5 (can 5) |
| PINE | audit window | OK | cua so phan tich nam trong audit window |
| PINE | Pine start state tai auditFrom | UNVERIFIED | META/SUMMARY khong ghi snapshot vi the/equity tai auditFrom; can PO xac nhan vi the mo truoc cua so |
| PINE | Pine export completeness | UNVERIFIED | SUMMARY la bo dem toan chart history, khong co sentinel/chot so dong de chung minh log export khong bi cat |
| PINE | RESEARCH_SUMMARY | OK | 1 dong |
| PINE | SUMMARY | OK | 1 dong |
| PINE | GAP (thieu chi tiet leg) | OK | khong co canh bao GAP |
| PINE | so dong NO_FILL | INFO | 3 |
| PINE | so dong SIZE_REJECT | INFO | 0 |
| PINE | so dong QTY_MISMATCH | INFO | 0 |
| PINE | so dong RECOVERY | INFO | 0 |
| PINE | LEG khong thuoc vi the (pKey=NA) | INFO | 0 |
| PINE | SUMMARY scope | INFO | closedPositions=3 va strategyClosedTrades=6 la toan chart history; POSITION/LEG co pKey trong audit window lan luot 3/6; khong doi chieu bang nhau |
| PINE | POSITION dong sau auditTo | INFO | 0 POSITION co pKey trong audit window nhung exitTime >= auditTo |
| PINE | vi the mo truoc auditFrom | UNVERIFIED | khong the dem tu META/SUMMARY; Pine khong phat snapshot state tai auditFrom |
| PINE | SUMMARY.rejectedOrders ↔ NO_FILL | INFO | stRejected=3, NO_FILL rows=3; same all-history scope, equality is not export-completeness proof |
| PINE | SUMMARY.fillMismatches / FILL delta | INFO | stMismatch=0 toan history; 0 FILL audit-window co |fillDelta| > 0.1*mintick; khac scope |
| PINE | SUMMARY.qtyMismatches ↔ QTY_MISMATCH | INFO | stQtyMismatch=0, warning rows=0; same all-history scope, equality is not export-completeness proof |
| PINE | SIZE_REJECT record | INFO | 0 record rieng theo audit window; khong gan vao rejectedOrders/fillMismatches/qtyMismatches |
| EA | file bat buoc (9 KIND) | OK | du 9 KIND (ke ca file rong) |
| EA | META (ban, PAPER, CONFIG_ID, RUN_ID, bien dich) | OK | ea_version 1.1.1-GD0, PAPER, RUN_ID khop |
| EA | SUMMARY bo dem mat du lieu | OK | skipped/resets/write_errors/missing = 0 |
| EA | SUMMARY end state | INFO | FLAT luc dung run |
| EA | BAR phu cua so | OK | BAR phu tu dau den cuoi cua so |
| EA | BAR gap > 1 M5 | INFO | 0; vi du close UTC ms: khong co. Gap khi thi truong dong/nghi le khong phai loi; can lich giao dich broker de phan loai gap trong gio mo cua. |
| EA | SUMMARY moc dau vs BAR | INFO | SUMMARY bao gom warmup truoc MinIdx; first BAR co the muon hon |
| EA | SUMMARY moc cuoi vs BAR | OK | SUMMARY va BAR cung moc cuoi |
| EA | SUMMARY processed_bars vs BAR | INFO | processed_bars=19 bao gom warmup; BAR=19 tu MinIdx |
| EA | SUMMARY spread sample count vs BAR | OK | 19 = 19 |
| EA | SUMMARY spread doi chieu BAR | OK | median/min/max khop 19 BAR |
| EA | SUMMARY data gaps vs BAR | INFO | SUMMARY full-history=0; BAR subset tu MinIdx co 0 gap > 1 M5 |
| EA | META warmup/start-state evidence | UNVERIFIED | thieu warmup_requested_bars, warmup_received_bars, warmup_status, warmup_first_bar_server, warmup_first_bar_close_utc_ms, warmup_last_bar_server, warmup_last_bar_close_utc_ms, indicator_min_idx, ema_fast_seed_fraction_left, ema_slow_seed_fraction_left, ema_trend_seed_fraction_left, warmup_replay_mode, start_state_position, start_state_equity_tv, start_state_note |
| EA | so SIGNAL / POSITION / LEG | INFO | 5 / 3 / 6 |
| CONTRACT | CONFIG_ID Pine/EA | OK | V31-A-20261127 |
| CONTRACT | symbol compatibility | OK | Pine tickerid=OANDA:XAUUSD; EA symbol=XAUUSD; symbol token matches |
| CONTRACT | feed identity | UNVERIFIED | Pine feed/provider=OANDA; EA META 1.1 khong ghi provider tuong duong. Can feed_compare tren OHLC that; khong tu xep broker. |
| CONTRACT | timeframe compatibility | OK | Pine=5, EA=M5 (M5) |
| CONTRACT | EA PAPER Strategy Tester | OK | tester=1, mode=PAPER |
| CONTRACT | TV tick size | OK | Pine 0.01 = EA 0.01 |
| CONTRACT | TV quantity step | OK | Pine 0.01 = EA 0.01 |
| CONTRACT | TV point value | OK | Pine 1 = EA 1 |
| CONTRACT | initial capital | OK | Pine 2500 = EA 2500 |
| CONTRACT | risk percentage | UNVERIFIED | thieu Pine riskPct hoac EA risk_pct |
| CONTRACT | slippage ticks | UNVERIFIED | thieu Pine modelSlipTicks hoac EA slip_ticks |
| CONTRACT | FX rate | OK | Pine FXRate=1; EA tv_fx_rate=1 |

## 8. Gioi han du lieu

- Spread source: EA BAR spread_pts x mt5_point.
- Spread structural validation: EA BAR parsed; 19 in-window BAR rows.
- Spread provenance: EA CSV origin is not authenticated by this tool.
- Spread coverage: NOT_ESTABLISHED: export completeness and quote-window coverage are unverified.
- Spread samples: 19; in-window UTC range: 2026-11-03T09:55:00Z to 2026-11-03T11:25:00Z.
- Spread verification: UNVERIFIED: EA BAR estimate is provisional; independent evidence, provenance, and window coverage are not established; formal tolerance remains UNVERIFIED and diagnostic tolerance is provisional.
- Diagnostic tolerance: 0.125000; source is provisional and cannot accept SL/TP parity.
- Pine v3.1 (neu co) khong co CONFIG_ID: ket qua la UNVERIFIED, khong duoc thay bang --config-id.
- Ket qua nay chi la so dem va chenh lech. Unit test PASS khong dong nghia du lieu thuc da duoc kiem chung.
- POSITION.TP1/runnerTP cuoi cua Pine khong co truong tuong duong trong EA 1.1; chua doi chieu.

## 9. Ke hoach dieu tra

Moi mismatch can bang chung rieng (vi du OHLC cua nen tu hai nguon, log ATR, log pivot). Ghi vao file `--evidence` voi cac cot: signal_close_utc_ms, dir, cause, status, evidence.

## 10. Bang tong hop evidence cho Gate review

**Gate 0: NOT CLAIMED.** Bao cao nay khong tu dong ket luan Gate PASS; nguong Jaccard 90% chua duoc PO phe duyet.

| Evidence | Trang thai / gia tri |
|---|---|
| Precision | 60.00% |
| Recall | 60.00% |
| Jaccard | 42.86% |
| Matched / TV-only / EA-only | 3 / 1 / 1 |
| Absolute price differences | entry_expected: median=0.0000, max=0.0000; sl_initial: median=0.0000, max=0.5000; tp1_expected: median=0.0000, max=0.0000; tp2_expected: median=0.0000, max=0.0000; entry_fill: median=0.0000, max=0.0000; sl_initial_fill: median=0.0000, max=0.0000; tp1_post_fill: median=0.0000, max=0.0000; tp2_post_fill: median=0.0000, max=0.0000; tp1_fill: median=0.0000, max=0.0000; tp2_fill: median=0.0000, max=0.0000; sl_final: median=0.0000, max=0.0000 (calculated even if tolerance is unverified) |
| Spread structural validation | EA BAR parsed; 19 in-window BAR rows |
| Spread provenance | EA CSV origin is not authenticated by this tool |
| Spread coverage | NOT_ESTABLISHED: export completeness and quote-window coverage are unverified; samples=19; first/last UTC ms=1793699700000/1793705100000 |
| Spread verification | UNVERIFIED: UNVERIFIED: EA BAR estimate is provisional; independent evidence, provenance, and window coverage are not established; source=EA BAR spread_pts x mt5_point; any tolerance is provisional and cannot establish formal price parity |
| Warmup | UNVERIFIED: thieu warmup_requested_bars, warmup_received_bars, warmup_status, warmup_first_bar_server, warmup_first_bar_close_utc_ms, warmup_last_bar_server, warmup_last_bar_close_utc_ms, indicator_min_idx, ema_fast_seed_fraction_left, ema_slow_seed_fraction_left, ema_trend_seed_fraction_left, warmup_replay_mode, start_state_position, start_state_equity_tv, start_state_note |
| State synchronization | UNVERIFIED: Pine state snapshot unavailable; META/SUMMARY khong ghi snapshot vi the/equity tai auditFrom; can PO xac nhan vi the mo truoc cua so |
| Export completeness | PINE UNVERIFIED: SUMMARY la bo dem toan chart history, khong co sentinel/chot so dong de chung minh log export khong bi cat |
| Tick coverage | UNVERIFIED: tick inventory summary not supplied |

