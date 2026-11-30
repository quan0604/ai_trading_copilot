> **SYNTHETIC - KHONG PHAI DU LIEU THAT.** Bao cao mau de kiem tra cong cu. Khong dung lam ket qua chien luoc.

# Bao cao parity - V31-A-20261127

- Cong cu: parity.py 0.1.0-GD0
- Cua so (thoi diem dong nen, UTC): tu 2026-11-01T17:00:00Z (bao gom) den 2026-11-27T17:00:00Z (loai tru)
- Mac dinh tuong ung 02/11/2026 00:00 den 28/11/2026 00:00 gio Viet Nam (UTC+7).
- Pine log: `pine_audit_SYNTHETIC.log`, so dong AUDIT2: 40
- EA: RUN_ID `1793600000`, so file: 6

## 1. Ket luan ky thuat

**KHONG KET LUAN: co 1 ban ghi INVALID_DATA (xem muc 5).** Day chi la chi so ky thuat, khong tuyen bo Gate.

## 2. So luong tin hieu

| Chi tieu | Gia tri |
|---|---|
| TV (ORDER trong cua so) | 9 |
| EA (SIGNAL trong cua so) | 8 |
| MATCHED | 5 |
| TV_ONLY (EA thieu) | 2 |
| EA_ONLY (EA thua) | 1 |
| WRONG_DIRECTION (cung khoa, nguoc huong; dem trong ca hai tong) | 1 |
| DUPLICATE_TV | 1 |
| DUPLICATE_EA | 1 |
| INVALID_DATA (khong dua vao so khop; liet ke o muc 5) | 1 |
| Ngoai cua so (TV / EA) | 1 / 1 |

## 3. Chi so

| Chi so | Cong thuc | Gia tri |
|---|---|---|
| Jaccard parity | M / (TV + EA - M) | 41.67% |
| Recall | M / TV | 55.56% |
| Precision | M / EA | 62.50% |

Mau so bang 0 hien thi N/A (khong coi la 100%). Nguong 90% la nguong ky thuat tam thoi cua Leader.

## 4. Doi chieu bo sung: List of trades (chi dem entry)

- Entry trong cua so: 8 (long 6, short 2).
- ORDER TV trong cua so: 9. Chenh lech chi de tham khao; dinh dang cot la gia dinh.

## 5. Chi tiet mismatch va ban ghi khong hop le

| Phan loai | Thoi diem dong nen (UTC) | Huong TV | Huong EA | Nguyen nhan | Trang thai | Tham chieu |
|---|---|---|---|---|---|---|
| TV_ONLY | 2026-11-09T08:00:00Z | 1 | - | FILL | HYPOTHESIS | pine_audit_SYNTHETIC.log:14 |
| EA_ONLY | 2026-11-12T16:00:00Z | - | -1 | UNKNOWN | OPEN | EMA920_v11_V31-A-20261127_1793600000_SIGNAL.csv:4 |
| WRONG_DIRECTION | 2026-11-15T09:00:00Z | 1 | -1 | UNKNOWN | OPEN | pine_audit_SYNTHETIC.log:16 |
| DUPLICATE_EA | 2026-11-20T13:00:00Z | - | 1 | - | - | EMA920_v11_V31-A-20261127_1793600000_SIGNAL.csv:8 |
| DUPLICATE_TV | 2026-11-24T10:00:00Z | -1 | - | - | - | pine_audit_SYNTHETIC.log:29 |
| TV_ONLY | 2026-11-26T15:00:00Z | 1 | - | UNKNOWN | OPEN | pine_audit_SYNTHETIC.log:39 |
| INVALID_DATA | - | - | - | - | - | EMA920_v11_V31-A-20261127_1793600000_SIGNAL.csv:11: dong SIGNAL co 23 truong, can 24 |

Chi gan nguyen nhan khi co bang chung (file --evidence). Mac dinh la UNKNOWN / OPEN.

## 6. Chenh gia SL/TP (chi cap MATCHED)

Dung sai: 0.145000 (0,5 x trung vi spread 0.290000)

| Chi tieu | Giai doan | So cap | Trung vi | Lon nhat | Vuot dung sai | Thieu du lieu | NA ca hai ben |
|---|---|---|---|---|---|---|---|
| entry_expected | du kien | 5 | 0.0000 | 0.0000 | 0 | 0 | 0 |
| sl_initial | du kien | 5 | 0.0000 | 5.0000 | 1 | 0 | 0 |
| tp1_expected | du kien | 5 | 0.0000 | 0.0500 | 0 | 0 | 0 |
| tp2_expected | du kien | 5 | 0.0000 | 0.0000 | 0 | 0 | 0 |
| entry_fill | sau fill | 5 | 0.0000 | 0.0000 | 0 | 0 | 0 |
| tp1_fill | sau fill | 2 | 0.0250 | 0.0500 | 0 | 0 | 3 |
| tp2_fill | sau fill | 2 | 0.0000 | 0.0000 | 0 | 0 | 3 |
| sl_final | sau fill | 5 | 0.0000 | 5.0000 | 1 | 0 | 0 |

SL: so SL ban dau voi SL ban dau. SL cuoi (sau fill) chi so voi SL cuoi cua EA, khong so voi SL ban dau.
Gia sau fill tach rieng khoi gia du kien. TP1/RUN duoc tinh tren tung leg, khong gop doi.

## 7. Kiem tra completeness va CONFIG_ID

- CONFIG_ID dang kiem tra: `V31-A-20261127`
- Pine META co CONFIG_ID: khong
- Pine META: co
- EA META: co; EA SUMMARY: co
- Pine GAP: 1; NO_FILL: 2; canh bao khac: {'QTY_MISMATCH': 1}
- Pine kind khac (khong dung trong doi chieu): {}
- TV khoa dau/cuoi (tat ca ORDER, ke ca ngoai cua so): 2026-11-03T10:00:00Z / 2026-11-28T10:00:00Z
- EA khoa dau/cuoi (tat ca SIGNAL hop le, ke ca ngoai cua so): 2026-11-03T10:00:00Z / 2026-11-28T10:00:00Z
- UNVERIFIED: Pine AUDIT2 META khong co CONFIG_ID (task 0.1 chua xong); lay CONFIG_ID tu --config-id

## 8. Gioi han du lieu

- Spread: lay tu BAR cua EA (points x point), kiem tra spread_unit = points.
- Pine khong ghi spread. Pine META khong co CONFIG_ID (theo baseline v3.1).
- Ket qua nay chi la so dem va chenh lech. Unit test PASS khong dong nghia du lieu thuc da duoc kiem chung.

## 9. Ke hoach dieu tra

Moi mismatch can bang chung rieng (vi du OHLC cua nen tu hai nguon, log ATR, log pivot). Ghi vao file `--evidence` voi cac cot: signal_close_utc_ms, dir, cause, status, evidence.

