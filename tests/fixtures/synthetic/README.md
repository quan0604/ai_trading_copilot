# Fixture SYNTHETIC cho tools/parity.py

> **SYNTHETIC - KHONG PHAI DU LIEU THAT.** Toan bo gia, thoi diem, RUN_ID va log trong thu muc nay do `make_fixtures.py` tao ra de kiem tra cong cu. Khong dung de ket luan ve chien luoc hay du lieu thuc.

## Noi dung

| File | Vai tro |
|---|---|
| `make_fixtures.py` | Sinh lai toan bo fixture (xac dinh, lap lai duoc) |
| `pine_audit_SYNTHETIC.log` | Mo phong log Pine Logs (dong AUDIT2 theo so truong cua baseline v3.1) |
| `ea_csv_SYNTHETIC/EMA920_v11_V31-A-20261127_1793600000_<KIND>.csv` | Mo phong file EA v1.1 theo `docs/contracts/mt5_audit_v11.md`. RUN_ID gia lap |
| `tv_list_of_trades_SYNTHETIC.csv` | Mo phong List of trades. Dinh dang cot la gia dinh, chua xac minh voi file xuat that |
| `evidence_SYNTHETIC.csv` | Mot dong bang chung gia (HYPOTHESIS, khong phai CONFIRMED) |

## Tinh huong gia lap

| Ma | Tinh huong | Ket qua mong doi |
|---|---|---|
| A | Khop, TP1 va RUN deu cham TP | MATCHED |
| B | Khop, hai leg cham SL | MATCHED |
| C | Chi co TV, co NO_FILL | TV_ONLY |
| D | Chi co EA | EA_ONLY |
| E | Cung khoa, nguoc huong | WRONG_DIRECTION |
| F | Khop, SL lech 5.00 (vuot dung sai), TP1 lech 0.05 | MATCHED, 1 vuot dung sai |
| G | EA co hai SIGNAL cung khoa | MATCHED + DUPLICATE_EA |
| H | TV co hai ORDER cung khoa | MATCHED + DUPLICATE_TV |
| I | Ngoai cua so (sau 27/11/2026 17:00 UTC) | Loai khoi so khop, duoc dem o "Ngoai cua so" |
| J | TV co, dong SIGNAL cua EA bi hong | TV_ONLY + INVALID_DATA |

Pine log con co mot dong GAP va mot canh bao QTY_MISMATCH (khong bat dau bang AUDIT2) de kiem tra viec dem canh bao.

## Chay lai

```powershell
python tests\fixtures\synthetic\make_fixtures.py
```
