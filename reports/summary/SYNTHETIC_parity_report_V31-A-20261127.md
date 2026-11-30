> **SYNTHETIC - KHONG PHAI DU LIEU THAT.** Bao cao mau de kiem tra cong cu. Khong dung lam ket qua chien luoc.

# Bao cao parity - V31-A-20261127

- Cong cu: parity.py 0.2.0-GD0 (Pine 3.1.1 chinh thuc; EA 1.1)
- Cua so (thoi diem dong nen, UTC): tu 2026-11-03T09:55:00Z (bao gom) den 2026-11-03T11:30:00Z (loai tru)
- Cua so: tuy chinh (--from/--to), khong phai cua so mac dinh
- Pine: phien ban `3.1.1`, so dong AUDIT2: 24
- EA: RUN_ID `1793600000`, so file: 9

## 1. Ket luan ky thuat

**THRESHOLD_NOT_MET: Chua dat nguong ky thuat Jaccard >= 90% (day khong phai Gate FAIL)**. Day chi la ket luan ky thuat, khong tuyen bo Gate.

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

Mau so bang 0 hien thi N/A (khong coi la 100%). Nguong 90% la nguong ky thuat tam thoi cua Leader.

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

Dung sai: 0.125000 (0,5 x trung vi spread 0.250000)

| Chi tieu | Giai doan | So sanh | Trung vi | Lon nhat | Vuot dung sai | Thieu 1 ben | NA ca hai (bat buoc) | Khong ap dung |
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
| PINE | RESEARCH_SUMMARY | OK | 1 dong |
| PINE | SUMMARY | OK | 1 dong |
| PINE | GAP (thieu chi tiet leg) | OK | khong co |
| PINE | so dong NO_FILL | INFO | 3 |
| PINE | so dong SIZE_REJECT | INFO | 0 |
| PINE | so dong QTY_MISMATCH | INFO | 0 |
| PINE | so dong RECOVERY | INFO | 0 |
| PINE | LEG khong thuoc vi the (pKey=NA) | INFO | 0 |
| PINE | SUMMARY.closedPositions = so POSITION | OK | SUMMARY 3, log co 3 |
| PINE | SUMMARY.strategyClosedTrades = so LEG | OK | 6 = 6 |
| PINE | SUMMARY rejectedOrders vs SIZE_REJECT | OK | 0 = 0 |
| PINE | SUMMARY fillMismatches vs NO_FILL | OK | 3 = 3 |
| PINE | SUMMARY qtyMismatches vs QTY_MISMATCH | OK | 0 = 0 |
| EA | file bat buoc (9 KIND) | OK | du 9 KIND (ke ca file rong) |
| EA | META (ban, PAPER, CONFIG_ID, RUN_ID, bien dich) | OK | ea_version 1.1.1-GD0, PAPER, RUN_ID khop |
| EA | SUMMARY bo dem mat du lieu | OK | skipped/resets/write_errors/missing = 0 |
| EA | BAR phu cua so | OK | BAR phu tu dau den cuoi cua so |
| EA | BAR khoang trong > 1 M5 (thong tin) | INFO | 0 (cuoi tuan va nghi le la binh thuong; UNVERIFIED nguyen nhan) |
| EA | SUMMARY spread doi chieu BAR | OK | n=19, khop BAR |
| EA | so SIGNAL / POSITION / LEG | INFO | 5 / 3 / 6 |

## 8. Gioi han du lieu

- Spread: lay tu BAR cua EA (spread_pts x mt5_point), spread_unit = points.
- Pine v3.1 (neu co) khong co CONFIG_ID: ket qua la UNVERIFIED, khong duoc thay bang --config-id.
- Ket qua nay chi la so dem va chenh lech. Unit test PASS khong dong nghia du lieu thuc da duoc kiem chung.
- POSITION.TP1/runnerTP cuoi cua Pine khong co truong tuong duong trong EA 1.1; chua doi chieu.

## 9. Ke hoach dieu tra

Moi mismatch can bang chung rieng (vi du OHLC cua nen tu hai nguon, log ATR, log pivot). Ghi vao file `--evidence` voi cac cot: signal_close_utc_ms, dir, cause, status, evidence.

