# Huong dan CLI doi chieu parity (GD0-DATA-002)

Cong cu: `tools/parity.py` (phien ban `0.2.0-GD0`). Chi dung thu vien chuan Python 3.13.
Tai lieu nay dung duong dan tuong doi tu thu muc goc repository. Khong dua duong dan tuyet doi
hay du lieu PO vao repository.

## 1. Chay unit test (mot lenh)

```powershell
python -m unittest discover -s tests -v
```

CI (`.github/workflows/parity-tests.yml`) chay cung lenh nay sau buoc kiem tra SHA-256 baseline.

## 2. Doi chieu mot lan chay

```powershell
python tools\parity.py --config-id V31-A-20261127 --pine-log <file_log_pine> --ea-dir <thu_muc_ea> --from <epoch_ms_hoac_ISO> --to <epoch_ms_hoac_ISO> --out-dir reports\<ten_thu_muc> --ea-run-id <RUN_ID>
```

| Tham so | Bat buoc | Y nghia |
|---|---|---|
| `--config-id` | Co | `V31-A-YYYYMMDD`, `V31-B-YYYYMMDD` hoac `CUSTOM`. Phai khop CONFIG_ID trong META Pine va trong ten file EA. Khong duoc thay bang gia tri khac. |
| `--pine-log` | Co | File log Pine Logs co dong `AUDIT2`. Ho tro UTF-8 va UTF-16 (Windows). |
| `--ea-dir` | Khong | Thu muc chua file `EMA920_v11_<CONFIG_ID>_<RUN_ID>_<KIND>.csv`. |
| `--ea-file` | Khong | Mot file EA (lap lai duoc). |
| `--ea-run-id` | Khi can | Chon mot RUN_ID khi thu muc co nhieu lan chay. Khong tron cac lan chay. |
| `--from` | Khong | Mac dinh 2026-11-01T17:00:00Z (02/11/2026 00:00, Asia/Ho_Chi_Minh). Bao gom. |
| `--to` | Khong | Mac dinh 2026-11-27T17:00:00Z (28/11/2026 00:00, Asia/Ho_Chi_Minh). Loai tru. |
| `--evidence` | Khong | CSV bang chung: `signal_close_utc_ms,dir,cause,status,evidence`. |
| `--tv-trades` | Khong | List of trades TradingView (.csv, .xlsx). Chi de dem, dinh dang cot la gia dinh. |
| `--tv-trades-utc-offset` | Neu co `--tv-trades` | Mui gio xuat, tinh bang gio (vi du 7). |
| `--out-dir` | Khong | Thu muc ket qua (mac dinh `reports`). Dat trong `reports/`, khong commit. |
| `--synthetic` | Khong | Danh dau bao cao la SYNTHETIC (them banner). |

`--from` va `--to` nhan epoch mili giay (vi du `1793699700000`) hoac ISO 8601 co `Z` hoac offset.
Gia tri giay (vi du `1793552400`) bi tu choi.

## 3. Ket qua

- `<ten>_parity_report_<CONFIG_ID>.md`: bao cao tieng Viet, 9 muc (ket luan, so luong, chi so,
  mismatch, chenh gia, completeness, gioi han, ke hoach dieu tra).
- `<ten>_parity_report_<CONFIG_ID>.csv`: cung noi dung o dang bang, mot dong moi cap khop.
- Man hinh in: dong dem (`TV=... EA=... MATCHED=...`) va dong ket luan.

Ma thoat: `0` khi da tao bao cao (ke ca khi ket luan la INVALID_DATA hoac UNVERIFIED).
`2` khi sai tham so hoac thieu file dau vao.

## 4. Y nghia cac ket luan ky thuat

| Ma | Y nghia |
|---|---|
| `INVALID_DATA` | Co ban ghi khong hop le (sai so truong, sai CONFIG_ID, sai CRLF, spread khong hop le, ...). Khong ket luan. |
| `UNVERIFIED` | Chua du dieu kien (vi du log v3.1, thieu SUMMARY/file EA, dung sai gia khong xac dinh, trung lap chua giai quyet, NA-NA o muc bat buoc). |
| `N/A` | Khong co tin hieu trong cua so (mau so bang 0). |
| `THRESHOLD_NOT_MET` | Jaccard < 90%. Day la nguong ky thuat, KHONG phai Gate FAIL. |
| `THRESHOLD_MET` | Jaccard >= 90%. Khong phai Gate PASS. |
| `THRESHOLD_MET_PRICE_EXCEEDS` | Jaccard >= 90% nhung co chenh gia vuot dung sai. Khong phai Gate PASS. |

Cong cu khong tuyen bo Gate PASS/FAIL. Quyet dinh Gate thuoc Tech Lead.

## 5. Quy tac doi chieu chinh

- **Khop**: cung khoa `signal_close_utc_ms` (moc dong nen M5, UTC) va cung huong. Huong nguoc: `WRONG_DIRECTION`.
- **Trung lap**: neu mot khoa co hai ban ghi tro len o mot ben, moi ban ghi cua khoa do la
  `DUPLICATE_TV` / `DUPLICATE_EA` (hoac `AMBIGUOUS` khi chi mot ben trung). Khong ghep 1-1, khong tang MATCHED.
- **Chi so**: Jaccard = M / (TV + EA - M); recall = M / TV; precision = M / EA. Mau so bang 0 hien thi N/A.
- **Dung sai gia**: 0.5 x trung vi spread BAR (points x `mt5_point`). Thieu spread hoac don vi khac `points` -> UNVERIFIED.
- **SL exit khong phai TP**: `tp1_fill` chi co khi leg TP1 ket thuc bang TP1; `tp2_fill` chi khi leg RUN ket thuc bang TP2.
- **NA-NA o muc bat buoc**: khong duoc coi la khop; ket luan UNVERIFIED.

## 6. Gioi han

- Cong cu chi doi chieu so dem va chenh lech. Unit test PASS khong chung minh du lieu that da khop.
- Vi tri TP1/runnerTP cuoi cua Pine chua co truong tuong duong trong EA 1.1; chua duoc doi chieu.
- Cac gia dinh chua xac minh voi file that duoc ghi trong handover (`docs/reviews/GD0-DATA-002_handover.md`).
