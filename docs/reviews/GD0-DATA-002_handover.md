# Handover GD0-DATA-002 — Contract Integration & Validation R2

> Du lieu trong tai lieu nay la SYNTHETIC hoac thong tin ky thuat cua repository. Khong chua du lieu giao dich,
> tai khoan, token hay duong dan ca nhan.

> **Errata GD0-DATA-003:** Mục 6.2 và mục 7 của bản R2 gán sai `rejectedOrders` cho `SIZE_REJECT` và `fillMismatches` cho `NO_FILL`. Đối chiếu Pine v3.1.1 source tại commit `560ea74d137fc272e0183ffc496a7d82e9b5dcb5`: `rejectedOrders=stRejected` (NO_FILL), `fillMismatches=stMismatch` (actual entry lệch planned entry), `qtyMismatches=stQtyMismatch`; SIZE_REJECT là record riêng. R3 thay thế mapping này; xem `GD0-DATA-003_handover.md`.

## 1. Thong tin chung

| Muc | Gia tri |
|---|---|
| Task ID | GD0-DATA-002 (Contract Integration & Validation R2) |
| Status | READY FOR REVIEW (xem muc 9 ve CI) |
| Workspace | Git worktree `gd0-data-parity`, ngoai thu muc repository chinh |
| Environment | Windows 11, Python 3.13.1 (cuc bo). CI: `ubuntu-latest`, Python 3.13 |
| Git remote | `origin` = `https://github.com/quan0604/ai_trading_copilot.git` (PUBLIC) |
| Branch | `feature/gd0-data-parity` (PR #3) |
| HEAD SHA | Xem muc 9 (sau commit) |
| Pham vi | Chi `tools/`, `tests/`, `.github/workflows/`, `docs/`, `reports/summary/` (SYNTHETIC), `.gitignore`, `.gitattributes`, `CHANGELOG.md` |
| Khong thay doi | Pine, EA (`baseline/mql5`), baseline Pine, `configs/02_CONFIG_PRESETS.json` |

## 2. Ket qua kiem thu

Lenh: `python -m unittest discover -s tests -v`

```
Ran 41 tests
OK
```

- 18 test goc (`tests/test_parity.py`), da cap nhat sang schema R2 (Pine v3.1.1, EA 1.1, duplicate-aware, NA-NA).
- 23 regression (`tests/test_parity_regression.py`) cho D01-D05, gom: v3.1.1 hop le, CONFIG_ID sai/thieu,
  nhieu META, tron A/B, thieu SUMMARY, log cat cut, log v3.1 legacy, SL exit khong phai TP, NA-NA o muc bat buoc,
  cua so audit khong phu, CLI usage error (ma thoat 2), spread am/thap phan/NaN/inf, header EA sai, LF thay CRLF,
  META trung khoa, median SUMMARY khong khop BAR, run khong hoan chinh, EA R2 day du hop le, thieu file SIGNAL,
  trung lap hai phia, trung lap mot phia.

Ket qua CLI tren fixture SYNTHETIC (cua so `--from 1793699700000 --to 1793705400000`):

| Phien ban Pine | TV | EA | MATCHED | TV_ONLY | EA_ONLY | WRONG_DIRECTION | Ket luan |
|---|---|---|---|---|---|---|---|
| v3.1.1 | 5 | 5 | 3 | 1 | 1 | 1 | `THRESHOLD_NOT_MET` (Jaccard 3/7 = 42.86%) |
| v3.1 (legacy) | 5 | 5 | 3 | 1 | 1 | 1 | `UNVERIFIED` |

Dung sai gia 0.125 (0.5 x trung vi spread 0.25). `sl_initial` vuot dung sai 1 lan (kich ban F, lech 0.50).

## 3. Baseline khong bi sua

- `sha256sum -c baseline/SHA256SUMS.txt`: ca 3 file OK (xem muc 9 cho ket qua CI).
- `git diff HEAD -- baseline configs`: khong co thay doi.

## 4. File thay doi

| File | Loai | Ghi chu |
|---|---|---|
| `tools/parity.py` | Sua (thin orchestrator, 0.2.0-GD0) | Tai xuat ten de test; in ket luan mot lan |
| `tools/parity_schema.py` | Moi | Hang so, schema Pine v3.1.1 / EA 1.1, bo phan tich o |
| `tools/parity_pine.py` | Moi | Doc log AUDIT2, META/POSITION, CONFIG_ID, completeness, doi chieu SUMMARY |
| `tools/parity_ea.py` | Moi | Tim file, doc 9 KIND, header 1.1, CRLF/ASCII, completeness |
| `tools/parity_match.py` | Moi | Khop duplicate-aware, muc gia, bang chung, List of trades |
| `tests/parity_helpers.py` | Moi | Bo tao du lieu test (khong phai test) |
| `tests/test_parity.py` | Sua (18 test goc, cap nhat) | |
| `tests/test_parity_regression.py` | Moi (23 test) | |
| `tests/fixtures/synthetic/make_fixtures.py` | Sua | Sinh 7 kich ban A, B, C, D, E, F, I |
| `tests/fixtures/synthetic/pine_audit_v311_SYNTHETIC.txt` | Moi | |
| `tests/fixtures/synthetic/pine_audit_v31_legacy_SYNTHETIC.log` | Moi | |
| `tests/fixtures/synthetic/ea_csv_SYNTHETIC/*.csv` | Moi (9 KIND) | CRLF, ASCII |
| `tests/fixtures/synthetic/evidence_SYNTHETIC.csv` | Sua | |
| `tests/fixtures/synthetic/README.md` | Sua (viet lai) | |
| `tests/fixtures/synthetic/pine_audit_SYNTHETIC.log`, `tv_list_of_trades_SYNTHETIC.csv` | Xoa | Thay the bang fixture v3.1.1 / legacy |
| `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.{md,csv}` | Sua (tao lai) | Khong co duong dan tuyet doi |
| `.gitignore` | Sua (D06) | Thu hep: chi `tests/fixtures/synthetic/**` va `reports/summary/SYNTHETIC_*` |
| `.gitattributes` | Sua | Them `tests/fixtures/synthetic/ea_csv_SYNTHETIC/*.csv -text` (xem muc 7) |
| `.github/workflows/parity-tests.yml` | Moi | SHA-256 baseline + unit test; khong secret, khong upload |
| `docs/guides/GD0-DATA-002_parity_cli.md` | Moi | Huong dan CLI |
| `docs/reviews/GD0-DATA-002_handover.md` | Moi | File nay |
| `CHANGELOG.md` | Sua | Muc GD0-DATA-002 |

## 5. Doi chieu D01-D06

| Yeu cau | Noi dung | Thuc hien | Kiem thu | Trang thai |
|---|---|---|---|---|
| D01 | Pine v3.1.1 | META 18 token, POSITION 32 token, CONFIG_ID kiem tra khop; mot META; khong tron A/B; khong thay CONFIG_ID bang tham so; kiem tra timeframe, phien ban, cua so audit; v3.1 chi UNVERIFIED | `test_r01`-`r09`, `r13`, `test_06` | PASS (tren fixture) |
| D02 | Khop theo khoa co trung lap | Trung lap khong tang MATCHED/Jaccard; DUPLICATE_TV/EA, AMBIGUOUS; khong dat nguong khi con chua giai quyet | `test_05`, `r22`, `r23` | PASS |
| D03 | Day du Pine va EA | Thieu du lieu -> INVALID_DATA hoac UNVERIFIED; van tao bao cao chan doan | `test_r07`, `r08`, `r21`, `test_14`, `test_15` | PASS |
| D04 | Ngu nghia gia | SL ban dau, TP du kien, TP sau fill, TP thuc te, SL cuoi; SL exit khong doc la TP; NA-NA o muc bat buoc khong la PASS | `test_09`, `test_10`, `test_11`, `r11`, `r12` | PASS |
| D05 | Kiem tra so, CSV | spread nguyen khong am; point huu han duong; tu choi NaN/inf/cat; trung lap BAR/META/SUMMARY/LEG; so truong; doi chieu spread BAR; header EA 1.1; CRLF/ASCII | `r10`, `r15`-`r20`, `test_15` | PASS |
| D06 | .gitignore | Thu hep exception; `git add --dry-run -A` chi con fixture SYNTHETIC va bao cao SYNTHETIC | Kiem tra bang `git check-ignore` va `git add --dry-run` (muc 8) | PASS |

Ghi chu: "PASS" o day nghia la cong cu xu ly dung cac tinh huong trong test. Khong chung minh du lieu that da khop.

## 6. Diem can Tech Lead xem

1. **Ket luan tren fixture la `THRESHOLD_NOT_MET`**: day la ket qua cua du lieu gia, khong phai ket qua chien luoc.
2. **NO_FILL = 3 (C, E, I)**: I nam ngoai cua so nhung van duoc tinh trong `rejectedOrders` theo source. Ban R2 da gan nham bo dem; xem errata dau tai lieu va handover GD0-DATA-003.
3. **Thay doi `.gitattributes` ngoai danh sach D06**: `* text=auto eol=lf` lam fixture EA mat CRLF khi commit/checkout
   (da kiem tra: index luu LF, cong tac luu CRLF). Them `-text` cho `tests/fixtures/synthetic/ea_csv_SYNTHETIC/*.csv`
   de CI doc dung hop dong CRLF. Neu Tech Lead muon cach khac, can sua lai test CLI.
4. **Dinh dang output CLI**: da bo lap ma ket luan (vi du `UNVERIFIED: UNVERIFIED: ...`).

## 7. Gia dinh chua xac minh (UNVERIFIED)

- Dinh dang cot `CANDIDATE` cua EA chua co mau that. Hien doc nhu van ban; khong kiem tra kieu.
- Mapping SUMMARY ghi trong R2 ban dau da sai; xem errata dau tai lieu. Mapping da duoc doi chieu voi source trong R3.
- `POSITION.TP1` va `runnerTP` cuoi cua Pine khong co truong tuong duong trong EA 1.1, nen khong doi chieu.
- Kiem tra CRLF/ASCII cua EA la INVALID_DATA theo hop dong PR #2.
- Bang chung nguyen nhan (`--evidence`) chi la gan nhan, khong suy ra tu phan loai.
- Cot `List of trades` cua TradingView (`--tv-trades`) la gia dinh; chi dem entry, khong dung de ket luan.

## 8. Git status va kiem tra .gitignore

- `git check-ignore -q --no-index` tren cac duong dan kiem tra (phai dung `--no-index`: khi khong co no, file da track bi bao "khong ignore" sai):
  - duoc giu (khong bi ignore): `tests/fixtures/synthetic/**/*.csv`, `*.log`, `*.txt`; `reports/summary/SYNTHETIC_*.md|csv`.
  - bi ignore: `tests/fixtures/real_export.csv`, `tests/fixtures/real_export.log`, `reports/summary/real_agg.csv`,
    `reports/summary/notes.md`, `data/tv_export.csv`.
- `git add --dry-run -A` chi liet ke fixture SYNTHETIC, bao cao SYNTHETIC, tools, tests, docs va cau hinh.
  Khong co `data/`, `reports/` (ngoai SYNTHETIC), `.ex4`/`.ex5`, log hay CSV du lieu that.

## 9. Trang thai CI va commit

- Commit noi dung: `0b78696` (feat(gd0-data): contract integration and validation R2), da push len `feature/gd0-data-parity`
  (fast-forward tu `9af2373`, khong force push).
- CI run (pull_request): https://github.com/quan0604/ai_trading_copilot/actions/runs/46372803821
- CI run (push): https://github.com/quan0604/ai_trading_copilot/actions/runs/46372803701
- Ket qua CI: `success` tren `ubuntu-latest`, Python 3.13. Buoc `sha256sum -c baseline/SHA256SUMS.txt` OK (3 file);
  buoc unit test: `Ran 41 tests`, thanh cong.

## 10. Buoc tiep theo

1. Tech Lead xem diff va xac nhan thay doi `.gitattributes` (muc 6.3).
2. Tech Lead quyet dinh ve gia dinh muc 7 truoc khi tinh chinh thanh Gate.
3. PO chay doi chieu tren file that tren may PO (khong thuoc pham vi task nay). Ket qua bao cao phai luu trong `reports/`, khong commit.
