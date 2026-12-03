# Báo cáo rút kinh nghiệm GĐ1 — AI Trading Copilot

Ngày 03/12/2026. PO quyết định **DỪNG**, đóng GĐ1, không chọn A/B/C và không mở GĐ2. Báo cáo chỉ sử dụng các lượt và log đã có. [Quyết định PO](../DECISIONS.md#gd1-dec-003--po-quyết-định-dừng-và-đóng-gđ1) · [Báo cáo Cổng 1](GD1_GATE_1.md)

**K1 — Không có lợi thế theo ngưỡng hậu kiểm của PO.** Trên cùng tập lệnh 01–10, cận trên expectancy trước chi phí theo midpoint lần lượt là **+0,03179R (A), +0,03968R (B), −0,02459R (C)**, đều ≤ +0,05R. Kiểm độ nhạy dùng mức kích hoạt SL/TP cũng giữ cả ba dưới ngưỡng. Kết luận áp dụng cho các preset nguyên trạng và log đã quan sát.

## 1. Profit Factor và expectancy trước/sau chi phí

Kỳ chính là 01–10/2026, dùng A/B/C lần lượt RUN_ID `202612030113/114/115`. Đối chiếu tháng 11 dùng `202612030108/107/109` cùng build `ac86e68`, vốn đầu 2.500 USD, XAUUSD.sml M5, AUTO và tick thật trong Strategy Tester. Cửa sổ tháng 11 là CORE, ngày Tester 01/11 đến 28/11 theo giờ server. Hồ sơ GD0 PAPER dùng để đối chiếu kỹ thuật, còn so sánh hiệu suất sử dụng AUTO tháng 11 vì giá khớp và hạch toán cùng phương pháp với 01–10. Tổng cộng 884 vị thế và 3.536 deal. [Đối soát kỳ chính](../reviews/GD1-BACKTEST-001_TechLead_review.md) · [Đối soát tháng 11](../reviews/GD1-QUOTE-004_TechLead_review.md)

Một vị thế gộp PART và RUN theo CONFIG_ID, RUN_ID và nến tín hiệu UTC. 1R là khoảng cách từ giá vào thực tế bình quân theo lot đến SL ban đầu, nhân khối lượng và kích thước hợp đồng. PF tính theo USD của vị thế. Expectancy là trung bình R của vị thế. Ròng bằng tổng DEAL_PROFIT tại giá khớp cộng commission, swap và fee có dấu. “Trước phí hạch toán” giữ nguyên giá khớp. “Trước chi phí theo midpoint” cộng hoàn chênh lệch có dấu từ giá khớp về midpoint trong cùng mili giây và loại phí hạch toán. Giữ nguyên lệnh, lot, thời điểm và mẫu số 1R.

| Kỳ | Preset | Vị thế | PnL USD sau phí | PF / E sau phí | PF / E trước phí hạch toán | PF / E trước chi phí theo midpoint |
|---|---|---|---|---|---|---|
| 01–10 | A | 237 | −259,20 | 0,8803 / −0,04029R | 0,8800 / −0,04044R | 0,9650 đến 1,0255 / 0,00303 đến 0,03179R |
| 01–10 | B | 380 | −370,10 | 0,9073 / −0,03714R | 0,9073 / −0,03714R | 1,0024 đến 1,0629 / 0,01077 đến 0,03968R |
| 01–10 | C | 210 | −421,52 | 0,8085 / −0,10178R | 0,8080 / −0,10199R | 0,8921 đến 0,9478 / −0,05364 đến −0,02459R |
| 11 CORE | A | 17 | 187,47 | 3,5103 / +0,57461R | 3,5103 / +0,57461R | 3,7057 đến 3,9023 / 0,59851 đến 0,62864R |
| 11 CORE | B | 24 | 325,00 | 3,7730 / +0,63942R | 3,7805 / +0,64124R | 4,0457 đến 4,2669 / 0,66918 đến 0,70072R |
| 11 CORE | C | 16 | 332,22 | 10,0375 / +0,98194R | 10,0375 / +0,98194R | 10,4780 đến 10,7123 / 1,00064 đến 1,02567R |

Mỗi deal có ít nhất một ứng viên đúng phía bằng giá khớp. Cả 3.536 deal có đa tập Bid/Ask ứng viên cùng mili giây khớp nguồn OnTick. Với giá mua, chênh do spread và slippage so với quote là `fill − midpoint`. Với giá bán, chênh là `midpoint − fill`. Tính trực tiếp từng ứng viên để giữ tương quan giữa spread và slippage. Cận không xác nhận quote thực thi duy nhất, thời gian từ quyết định đến khớp hoặc tác động khi spread thay đổi điều kiện kích hoạt. Mẫu quote trạng thái OK kỳ chính là 376/948, 575/1.520 và 318/840. Tháng 11 là 20/68, 25/96 và 23/64.

**Kiểm độ nhạy theo giá kích hoạt SL/TP.** Cả 1.654 deal thoát kỳ 01–10 có mức trong comment broker khớp `expected_px`. Giữ midpoint cho deal vào. Với deal thoát, thay điều chỉnh midpoint bằng chênh lệch có dấu giữa fill và mức kích hoạt, cộng nửa spread của ứng viên đúng một lần. Với cách thuận lợi hơn, chỉ hoàn phần chênh lệch bất lợi của deal thoát. Phép thử dùng spread tại mili giây khớp làm xấp xỉ cho spread tại mức kích hoạt. Kết quả không định danh slippage do độ trễ giữa các mốc.

| Preset | E trước chi phí với chênh kích hoạt có dấu (R) | E trước chi phí khi chỉ hoàn chênh thoát bất lợi (R) |
|---|---:|---:|
| A | +0,01386 đến +0,02099 | +0,02045 đến +0,02759 |
| B | +0,02289 đến +0,03083 | +0,02967 đến +0,03761 |
| C | −0,04403 đến −0,03593 | −0,03830 đến −0,03020 |

Giá vào dự kiến của EA là giá đóng nến tín hiệu cộng slippage mô hình. Nó không đại diện cho quote có thể thực thi khi gửi lệnh, nên không cộng lại `adverse_px` của deal vào. Cả 1.654 deal vào có cùng mili giây với tick căn cứ của ORDERS, trong khi khoảng cách từ nến đóng đến deal vào dài tới 5.429 ms. Quy tắc K1 áp dụng lên từng preset nguyên trạng, gồm cả Long và Short.

## 2. Phân phối chi phí mỗi vị thế

Mỗi ô theo thứ tự **bình quân / trung vị / p90**. p90 dùng nearest rank. Đo USD theo lot thực khớp và quy về 1R của từng vị thế trước khi tổng hợp. Chi phí dương là khoản trả, âm là khoản được lợi hoặc ghi có. Mỗi cận được cộng theo deal thành vị thế trước khi tính thống kê. Cận của từng thành phần được tính riêng, nên không cộng các đầu cận của bảng thành phần để suy ra tổng. Tổng chi phí dùng trực tiếp midpoint cùng ứng viên cộng phí hạch toán.

### Tổng chi phí theo midpoint và hạch toán

| Kỳ | Preset | USD/vị thế | R/vị thế |
|---|---|---|---|
| 01–10 | A | 0,7921 đến 1,3076 / 0,7070 đến 1,1375 / 1,5200 đến 2,1760 | 0,0433 đến 0,0721 / 0,0406 đến 0,0640 / 0,0846 đến 0,1156 |
| 01–10 | B | 0,9979 đến 1,5766 / 0,9115 đến 1,3610 / 1,9760 đến 2,8420 | 0,0479 đến 0,0768 / 0,0442 đến 0,0665 / 0,0912 đến 0,1342 |
| 01–10 | C | 0,9430 đến 1,5070 / 0,8525 đến 1,2930 / 1,8000 đến 2,7200 | 0,0481 đến 0,0772 / 0,0439 đến 0,0673 / 0,0871 đến 0,1335 |
| 11 CORE | A | 0,4526 đến 1,0395 / 0,5110 đến 0,9200 / 0,9600 đến 1,5600 | 0,0239 đến 0,0540 / 0,0285 đến 0,0492 / 0,0509 đến 0,0775 |
| 11 CORE | B | 0,6096 đến 1,2584 / 0,5457 đến 0,9653 / 1,1960 đến 2,8305 | 0,0298 đến 0,0613 / 0,0279 đến 0,0473 / 0,0605 đến 0,1335 |
| 11 CORE | C | 0,3834 đến 0,8960 / 0,4960 đến 0,9205 / 0,9450 đến 1,3910 | 0,0187 đến 0,0437 / 0,0249 đến 0,0426 / 0,0453 đến 0,0671 |

### Spread theo ứng viên cùng mili giây

| Kỳ | Preset | USD/vị thế | R/vị thế |
|---|---|---|---|
| 01–10 | A | 0,9561 đến 1,0560 / 0,7910 đến 0,9120 / 1,6500 đến 1,7400 | 0,0527 đến 0,0583 / 0,0446 đến 0,0512 / 0,0864 đến 0,0935 |
| 01–10 | B | 1,1640 đến 1,2816 / 0,9942 đến 1,1102 / 2,0800 đến 2,1640 | 0,0564 đến 0,0622 / 0,0490 đến 0,0547 / 0,0980 đến 0,1033 |
| 01–10 | C | 1,0866 đến 1,2028 / 0,9150 đến 1,0300 / 1,9125 đến 2,0475 | 0,0554 đến 0,0614 / 0,0471 đến 0,0539 / 0,0950 đến 0,1011 |
| 11 CORE | A | 0,7082 đến 0,8393 / 0,7095 đến 0,8900 / 0,9600 đến 1,3910 | 0,0372 đến 0,0440 / 0,0363 đến 0,0447 / 0,0532 đến 0,0710 |
| 11 CORE | B | 0,8511 đến 1,0111 / 0,7185 đến 0,9445 / 1,2960 đến 1,6080 | 0,0415 đến 0,0494 / 0,0358 đến 0,0450 / 0,0572 đến 0,0744 |
| 11 CORE | C | 0,7244 đến 0,8609 / 0,7185 đến 0,9415 / 0,9790 đến 1,0640 | 0,0353 đến 0,0421 / 0,0358 đến 0,0450 / 0,0490 đến 0,0536 |

### Slippage theo giá cùng phía của ứng viên

| Kỳ | Preset | USD/vị thế | R/vị thế |
|---|---|---|---|
| 01–10 | A | −0,2283 đến 0,3225 / −0,0100 đến 0,1520 / 0,0000 đến 0,8200 | −0,0130 đến 0,0177 / −0,0006 đến 0,0085 / 0,0000 đến 0,0425 |
| 01–10 | B | −0,2455 đến 0,3738 / 0,0000 đến 0,1325 / 0,0000 đến 0,9660 | −0,0124 đến 0,0185 / 0,0000 đến 0,0067 / 0,0000 đến 0,0464 |
| 01–10 | C | −0,2153 đến 0,3839 / 0,0000 đến 0,1530 / 0,0000 đến 0,9100 | −0,0110 đến 0,0199 / 0,0000 đến 0,0081 / 0,0000 đến 0,0479 |
| 11 CORE | A | −0,3102 đến 0,2549 / −0,2160 đến 0,1100 / 0,0000 đến 1,0800 | −0,0161 đến 0,0129 / −0,0113 đến 0,0056 / 0,0000 đến 0,0536 |
| 11 CORE | B | −0,3427 đến 0,2752 / −0,2495 đến 0,0360 / 0,0000 đến 1,0360 | −0,0167 đến 0,0132 / −0,0120 đến 0,0018 / 0,0000 đến 0,0481 |
| 11 CORE | C | −0,3937 đến 0,0877 / −0,2495 đến 0,0170 / 0,0000 đến 0,3000 | −0,0191 đến 0,0042 / −0,0126 đến 0,0008 / 0,0000 đến 0,0140 |

Commission và fee bằng **0 USD / 0R** ở mọi vị thế. Swap có trung vị và p90 đều bằng 0 ở từng preset và từng kỳ. Chi phí swap bình quân ở 01–10 là A **−0,003165 USD / −0,000154R**, B **+0,000289 USD / +0,000004R**, C **−0,004429 USD / −0,000210R**. Tháng 11, A và C bằng 0, B **+0,036667 USD / +0,001821R**. Slippage trong bảng là độ lệch so với Ask/Bid cùng mili giây có điều kiện, chưa đo riêng được phần lệch từ lúc gửi hoặc từ mức kích hoạt đến tick khớp.

## 3. Rủi ro ban đầu mỗi vị thế

Khoảng cách Entry–SL theo đơn vị giá XAUUSD, không nhân lot. Cột “theo ATR” là trung bình của tỷ số tính riêng cho từng vị thế theo ATR nến tín hiệu. Ghép 884/884 với SIGNAL và BAR đúng khóa UTC, ATR hai nguồn trùng khớp.

| Kỳ | Preset | Entry–SL TB (giá) | Entry–SL TB theo ATR |
|---|---|---|---|
| 01–10 | A | 13,26683 | 2,11431 |
| 01–10 | B | 12,55226 | 1,93132 |
| 01–10 | C | 12,45335 | 1,92495 |
| 11 CORE | A | 9,15559 | 2,02439 |
| 11 CORE | B | 9,40542 | 1,84651 |
| 11 CORE | C | 9,52594 | 1,97720 |

## 4. Tỷ lệ thắng và lý do thoát vị thế

Tỷ lệ thắng dùng PnL ròng theo vị thế. Không có vị thế hòa vốn ròng trong sáu lượt. Cột **BE** mô tả lý do thoát chân RUN, vì vậy một vị thế BE vẫn có thể lãi nhờ PART đã chốt tại TP1.

| Kỳ | Preset | Thắng / tổng | Winrate | R TB vị thế thắng | R TB vị thế thua |
|---|---|---:|---:|---:|---:|
| 01–10 | A | 119/237 | 50,21% | +0,926 | −1,014 |
| 01–10 | B | 188/380 | 49,47% | +0,966 | −1,019 |
| 01–10 | C | 97/210 | 46,19% | +0,961 | −1,014 |
| Tháng 11 | A | 13/17 | 76,47% | +1,062 | −1,010 |
| Tháng 11 | B | 18/24 | 75,00% | +1,191 | −1,014 |
| Tháng 11 | C | 14/16 | 87,50% | +1,267 | −1,011 |

| Kỳ | Preset | SL ban đầu | BE | TP1 + trailing | TP2 |
|---|---|---:|---:|---:|---:|
| 01–10 | A | 118 (49,79%) | 54 (22,78%) | 14 (5,91%) | 51 (21,52%) |
| 01–10 | B | 192 (50,53%) | 77 (20,26%) | 22 (5,79%) | 89 (23,42%) |
| 01–10 | C | 113 (53,81%) | 41 (19,52%) | 10 (4,76%) | 46 (21,90%) |
| Tháng 11 | A | 4 (23,53%) | 5 (29,41%) | 3 (17,65%) | 5 (29,41%) |
| Tháng 11 | B | 6 (25,00%) | 5 (20,83%) | 4 (16,67%) | 9 (37,50%) |
| Tháng 11 | C | 2 (12,50%) | 3 (18,75%) | 3 (18,75%) | 8 (50,00%) |

SL là hai chân thoát tại stop khởi tạo. Ba nhóm còn lại có PART đã khớp TP1. RUN thoát tại stop BE của EA (entry kế hoạch ±0,05R kế hoạch theo hướng) được tính là BE. RUN thoát tại stop đã dời ít nhất một bậc R-Step được tính là TP1 + trailing. RUN khớp TP được tính là TP2. Mỗi tín hiệu thuộc đúng một nhóm. Đối chiếu reason của deal, mức kích hoạt stop, `MODIFY_SL`, `SLMOVE` và `POSITION.sl_final`. Không có vị thế END, lý do khác hoặc chưa phân loại trong tập đã đối chiếu.

## 5. Kết quả theo tháng sau chi phí

Tháng xác định theo thời điểm đóng nến tín hiệu ở giờ Việt Nam. Vị thế giữ qua mốc tháng được tính toàn bộ vào tháng phát tín hiệu. Các tháng 01–10 là lát cắt của cùng một lượt liên tục và dùng đường vốn của lượt đó. Mỗi ô có thứ tự **số vị thế / PnL USD / PF / E (R)**.

| Tháng 2026 | A | B | C |
|---|---|---|---|
| 01 | 28 / −28,12 / 0,882 / −0,034 | 39 / −50,75 / 0,866 / −0,058 | 23 / +51,05 / 1,277 / +0,110 |
| 02 | 24 / −76,72 / 0,687 / −0,142 | 36 / −79,43 / 0,779 / −0,112 | 22 / −67,42 / 0,727 / −0,123 |
| 03 | 33 / +145,83 / 1,640 / +0,308 | 57 / +305,95 / 1,738 / +0,293 | 29 / +101,29 / 1,383 / +0,176 |
| 04 | 28 / −81,27 / 0,699 / −0,144 | 45 / +47,84 / 1,100 / +0,066 | 28 / −134,00 / 0,592 / −0,230 |
| 05 | 24 / −69,60 / 0,720 / −0,147 | 36 / −146,14 / 0,685 / −0,165 | 23 / −64,48 / 0,737 / −0,123 |
| 06 | 25 / −3,94 / 0,980 / −0,010 | 39 / −135,47 / 0,699 / −0,152 | 22 / −74,77 / 0,681 / −0,160 |
| 07 | 22 / −149,33 / 0,447 / −0,383 | 41 / −114,49 / 0,754 / −0,136 | 20 / −46,07 / 0,755 / −0,138 |
| 08 | 11 / +82,25 / 2,165 / +0,408 | 18 / +44,04 / 1,214 / +0,113 | 8 / +68,95 / 1,922 / +0,444 |
| 09 | 21 / −92,17 / 0,604 / −0,234 | 35 / −186,60 / 0,569 / −0,273 | 18 / −183,25 / 0,299 / −0,566 |
| 10 | 21 / +13,87 / 1,085 / +0,062 | 34 / −55,05 / 0,838 / −0,077 | 17 / −72,82 / 0,580 / −0,244 |
| **Tổng 01–10** | **237 / −259,20 / 0,880 / −0,040** | **380 / −370,10 / 0,907 / −0,037** | **210 / −421,52 / 0,809 / −0,102** |
| **11, CORE** | **17 / +187,47 / 3,510 / +0,575** | **24 / +325,00 / 3,773 / +0,639** | **16 / +332,22 / 10,038 / +0,982** |

Từng preset có 3/10 tháng dương và 7/10 tháng âm trong kỳ cố định. Tháng 03 và 08 dương ở cả ba. Các lượt tháng 11 độc lập, khởi động lại từ 2.500 USD, dùng ngày Tester 01/11 đến 28/11 theo giờ server. Kết quả CORE của cả ba tốt hơn bất kỳ tháng nào trong kỳ 01–10 theo expectancy, với 16–24 vị thế mỗi preset. PF 10,038 của C tháng 11 dựa trên 14 vị thế thắng và 2 vị thế thua. Cỡ mẫu và cửa sổ ngắn làm các kết quả tháng 11 phù hợp để mô tả chênh lệch giữa hai kỳ. [Phạm vi và đối soát tháng 11](../reviews/GD1-QUOTE-004_TechLead_review.md)

| Preset | E 01–10 bình quân đều theo tháng | E 01–10 theo số vị thế | E tháng 11 CORE |
|---|---|---|---|
| A | −0,03155R | −0,04029R | +0,57461R |
| B | −0,04987R | −0,03714R | +0,63942R |
| C | −0,08524R | −0,10178R | +0,98194R |

## 6. Long so với Short sau chi phí

| Kỳ | Preset | Hướng | Vị thế | PnL USD | PF | E (R) | Winrate |
|---|---|---|---|---|---|---|---|
| 01–10 | A | Long | 110 | −232,11 | 0,7853 | −0,10347 | 46,36% |
| 01–10 | A | Short | 127 | −27,09 | 0,9750 | +0,01444 | 53,54% |
| 01–10 | B | Long | 179 | −63,37 | 0,9664 | −0,01169 | 49,16% |
| 01–10 | B | Short | 201 | −306,73 | 0,8543 | −0,05981 | 49,75% |
| 01–10 | C | Long | 82 | −103,63 | 0,8824 | −0,06429 | 45,12% |
| 01–10 | C | Short | 128 | −317,89 | 0,7591 | −0,12580 | 46,88% |
| 11 CORE | A | Long | 5 | −37,01 | 0,3431 | −0,41077 | 40,00% |
| 11 CORE | A | Short | 12 | 224,48 | 13,2399 | +0,98519 | 91,67% |
| 11 CORE | B | Long | 9 | −40,20 | 0,5934 | −0,24417 | 44,44% |
| 11 CORE | B | Short | 15 | 365,20 | 20,9128 | +1,16957 | 93,33% |
| 11 CORE | C | Long | 1 | −18,42 | 0,0000 | −1,00033 | 0,00% |
| 11 CORE | C | Short | 15 | 350,64 | 20,1189 | +1,11409 | 93,33% |

Mọi nhóm hướng đều âm USD trong 01–10. Tháng 11, PnL Long âm ở A/B/C, phần lãi đến từ Short. C chỉ có một vị thế Long tháng 11. Khi tách riêng nhóm, cận E trước chi phí theo midpoint của Short A là +0,05535 đến +0,08576R và của Long B là +0,03783 đến +0,06829R. Đây là phép mô tả theo hướng. Ngưỡng K1 áp dụng cho từng preset đầy đủ theo yêu cầu PO.

## 7. Độ nhạy với 17 khoảng trống tick

Có 17 khoảng duy nhất với chân vị thế mở, trong đó 3 khoảng trong phiên chưa xác minh được tác động. Không có deal nằm trong các khoảng. Kiểm độ nhạy loại cả vị thế gắn cờ và giữ nguyên đường vốn đã thực thi. [Chi tiết các khoảng trống](GD1_GATE_1.md#giới-hạn-tick-và-độ-nhạy)

| Preset | Số vị thế gắn cờ | Đủ mẫu: vị thế / PnL USD / PF / E | Loại gắn cờ: vị thế / PnL USD / PF / E |
|---|---:|---|---|
| A | 7 | 237 / −259,20 / 0,880 / −0,0403R | 230 / −359,84 / 0,833 / −0,0696R |
| B | 12 | 380 / −370,10 / 0,907 / −0,0371R | 368 / −474,46 / 0,879 / −0,0527R |
| C | 7 | 210 / −421,52 / 0,809 / −0,1018R | 203 / −442,54 / 0,794 / −0,1121R |

## 8. Lưu trữ hồ sơ local

- Dữ liệu MT5 ở `%APPDATA%/MetaQuotes/Terminal/Common/Files/`, gồm DEALS, ORDERS, TICKGAP, META, SUMMARY, BAR, SIGNAL, POSITION, LEG và SLMOVE theo RUN_ID. Nhật ký Terminal và Tester gốc giữ dưới thư mục dữ liệu MT5. Thư mục `data/mt5/` và `data/tradingview/` giữ các bản xuất đã thu thập.
- `reports/GD1-BACKTEST-001/` giữ audit, bảng vị thế và kết quả chấm. `reports/GD0-GATE0/` và `reports/GD0-DATA-004/` giữ bằng chứng cổng và kiểm kê feed/tick. `reports/build/` giữ gói build, manifest và ảnh đã lưu. Dữ liệu thô, log và EX5 giữ local ngoài Git.
- Hồ sơ tổng hợp kiểm lại bằng đối soát khóa vị thế, tổng số deal, PnL tới cent, số liệu theo tháng và đối chiếu độc lập phân phối chi phí từ cùng dữ liệu. Các lượt tháng 11 lặp lại được đối chiếu mà không cộng trùng vào mẫu.

## 9. Tài sản tái sử dụng

| Tài sản | Trạng thái và cách dùng lại |
|---|---|
| Khung EA MT5 | Build `ac86e68` đã chạy Tester. Dùng phần kiểm đặc tả, làm tròn lot, vòng đời PART/RUN và audit. Bản AUTO hiện có giới hạn Strategy Tester. PR #2 vẫn Draft. |
| Pine audit | Pine v3.1 là baseline đóng băng. Mã audit v3.1.1 và C có ở các ref và worktree đã kiểm thử. Dùng Pine Logs để xuất trạng thái theo nến, tín hiệu, chân lệnh và vị thế. PR #1 vẫn Draft. |
| Parity | `tools/parity.py` và adapter Pine/EA đã tích hợp qua PR #3. Ghép theo nến tín hiệu UTC và hướng, đối chiếu feed, warmup, mức giá và H4. |
| Feed và tick | Feed Inspector, `tools/tick_inventory.py`, bộ retry R5D ở `db246ca` và `tools/gd1_audit.py` ở `ac86e68`. Dùng để kiểm độ phủ tick, so quote và phân loại khoảng trống. |
| Bộ chấm vị thế | Bộ scorer và report trong worktree review GĐ1 tại `20891f4` cùng cập nhật local đã nghiệm thu. Dùng lại phép ghép chân và chuẩn hóa R sau chi phí. |
| Quy trình cổng và CI | Dùng lại checklist khóa SHA/build/SET, đối soát Journal, tiêu chí định trước và quyết định PO bằng văn bản. Workflow `.github/workflows/parity-tests.yml` tại `b433394` có hai lượt kiểm được xác nhận PASS trên PR #3. |

## 10. Bài học quy trình

- Khóa tiêu chí trước khi chạy và dừng khi trượt các điều kiện bắt buộc. Tháng 11 thuận lợi nhưng kỳ 10 tháng cho kết luận khác.
- Giữ build, SET và RUN_ID có SHA. Đối chiếu từng deal và tổng ròng với Journal giúp bắt lỗi cấu hình ngày trước khi dùng số liệu.
- Nếu có dự án nghiên cứu khác, định nghĩa giá tham chiếu slippage trước khi thu dữ liệu. Lưu quote lúc gửi, mức kích hoạt của broker và thứ tự tick cùng mili giây.
- Xác nhận độ phủ tick trong phiên và bằng chứng warmup theo đúng schema trước khi chấm. Giữ kết quả chính và bảng độ nhạy song song.
