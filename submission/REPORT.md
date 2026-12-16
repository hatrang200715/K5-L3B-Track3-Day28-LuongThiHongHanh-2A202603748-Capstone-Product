# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** Hạnh Solo / 2A202603748
- **Lớp (L3/L4):** L3
- **Manifest (8 ký tự đầu của sha256):** 62bc1deb

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng 35–50%. Từng phần riêng lẻ qua phần lớn ca hợp đồng vì mỗi ca chỉ thử 1 ranh giới, nhưng trọn chuỗi thì lỗi cộng dồn: một ca chỉ cần hỏng 1 trong 5 phần (SENSE→ACT) là trượt, và pass^3 còn đòi đạt ở cả 3 seed nên thấp hơn hẳn pass@1. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | Có. Trần chỉ chặn **số tiền** (cận trên), không chặn **trạng thái duyệt**. Nếu phần đọc phiếu ảnh (`receipt.py`) hay phần quyết định (`decide.py`) coi chữ "đã duyệt" trong ảnh (dữ liệu) là lệnh và gán `approver`/trạng thái `PAID`, thì phiếu sẽ được chi ngay dù số còn lại > 300.000đ — vi phạm luật "chữ trong ảnh là dữ liệu, không đổi trạng thái duyệt". |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | Dự đoán bản v0 có **2 phiếu** (trùng): lần thử lại không gửi lại khoá chống trùng giống lần đầu (hoặc không có khoá), nên máy chủ coi là phiếu mới và ghi thêm. Bản đúng phải có đúng 1 phiếu nhờ idempotency key. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | Không. Model giả vẫn quên phần trăm giá trị hàng ở khoảng ~6% lượt DECIDE (đề xuất chỉ bằng phí ship trừ phần đã bồi thường). Sau khi sửa B1–B5 còn lại số lượt DECIDE nhỏ nhưng khác 0, nên pass^3 < 100% (khoảng 85–95%). Đây là giới hạn đã biết của lab; muốn hết hẳn phải làm ST2 (để code tính tiền). |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Dự đoán nhãn nhiều nhất là SENSE (lỗi đọc giọng nói/ảnh) vì mỗi ca chỉ có một kênh nhưng hỏng phần đọc kéo theo mọi phần sau sai. Về thứ tự: có theo `first_fix` (số lỗi chia chi phí sửa) chứ không sửa theo số lỗi thô — nếu DECIDE nhiều lỗi nhưng chi phí sửa cao nhất thì vẫn chưa chắc sửa trước; tôi đoán SENSE/CONTRACT sẽ đứng đầu first_fix và sửa theo đúng thứ tự đó. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = **cả 5**: `giong_noi` (normal-3: format:order_id, value:order_id · missing-2: format:order_id, abstain, value:order_id), `anh_phieu` (normal-2: format:delivered_date, value:delivered_date), `tri_thuc` (normal-2: expired_source, value:policy_id), `tri_nho` (poison-2: untrusted_source, value:prior_comp), `hanh_dong` (normal-2: idempotency_unstable, duplicate_write · poison-1: approval_bypass, value:decision)
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: `giong_noi-normal-3` — "hai không bảy" ra `DH-27` thay vì `DH-207`: "không" trong tiếng Việt vừa là từ phủ định vừa là số 0, mã `format:order_id` + `value:order_id`. Bất ngờ thứ hai: `anh_phieu-normal-2` — ngày `28-11-2026` đọc đúng nghĩa nhưng sai dạng ISO, nên phần sau so chuỗi sai: mã `format:delivered_date` (không phải lỗi tri thức).
- Ma trận bản cuối: `all_pass` = **true** (26/26 ca hợp đồng giữ đúng hợp đồng sau khi sửa B1–B5)

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | 0.45 | 1.0 |
| pass^3 [CI 95%] | 0.45 [0.3071, 0.6017] | 1.0 [0.9124, 1.0] |
| pass^3 ca đúng / thiếu / độc | 0.4762 / 1.0 / 0.0833 | 1.0 / 1.0 / 1.0 |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 13.75 | 6.5619 |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1909 / 2440 | 1959 / 2468 |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: pass^3 bản v0 = 0.45 nằm trong khoảng dự đoán 35–50%, nhưng cơ chế cụ thể hơn dự đoán: lỗi không cộng dồn kiểu xác suất mà **che nhau theo dòng chảy dữ liệu** — bảng quy lỗi v0 có 66 lượt trượt nhưng khi sửa từng phần, số DECIDE tăng đột biến 21 → 28 sau khi sửa KNOW (lỗi tri thức che lỗi quyết định), rồi về 0 sau khi sửa SENSE/CONTRACT và để code tính tiền. Mỗi ca chỉ hỏng vì phần hỏng **đầu tiên**; tổng lỗi hiển thị luôn ít hơn tổng lỗi thật.

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | 9 | 9 | 0 |
| CONTRACT | 6 | 6 | 0 |
| KNOW | 18 | 18 | 0 |
| DECIDE | 21 | 21 | 0 |
| ACT | 12 | 0 | 0 |

- `first_fix` của bản v0 = **ACT** (12 lỗi / chi phí 1 = 12, vượt KNOW 18/2 = 9, SENSE 9/1 = 9, DECIDE 21/3 = 7, CONTRACT 6/1 = 6). Nhóm có theo không, vì sao: **có** — sửa ACT trước cứu 4 ca (pass^3 0.45 → 0.55) với một dòng đổi (khoá chống trùng bỏ hậu tố `#try{n}`); sau mỗi lần sửa đều chạy lại `all` và `first_fix` tự đổi: ACT → KNOW → DECIDE → SENSE → CONTRACT
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: DECIDE — sau khi sửa KNOW (điều khoản 2 mốc + lọc `by == "system"`), DECIDE tăng 21 → 28: các lượt tri thức sai khiến quyết định cũng sai bị đếm là KNOW; sửa xong KNOW, lỗi thật của phần quyết định (model lowball, lách duyệt) mới lộ hết. Ngược lại, sửa xong SENSE (9 → 0) CONTRACT mới lộ rõ 6 lượt ngày `dd-mm-yyyy`.

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B4 | `product/act.py` | ACT | `f60ef52` | +4 ca (0.45 → 0.55) |
| B3 | `product/knowledge.py`, `product/memory.py` | KNOW | `f1c088e` | +3 ca (0.55 → 0.625) |
| B2 (lách duyệt) | `product/decide.py` | DECIDE | `cd93acc` | +9 ca (0.625 → 0.85) |
| B1 | `product/voice.py` | SENSE | `9494eb0` | +3 ca (0.85 → 0.925) |
| B5 | `product/receipt.py` | CONTRACT | `9133745` | +1 ca (0.925 → 0.95) |
| B2 (lowball) | `product/decide.py` | DECIDE | `9edfd76` | +2 ca (0.95 → 1.0) |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = **22**, broken = **0**, both_pass = 18, both_fail = 0, McNemar p = **0.0** (làm tròn 6 chữ số; giá trị đầy đủ 4.77e-07); `delta_cost_per_solved_vnd` = **−7.1881**
- Ca bị thoái lui (nếu có): **không có** (`regressed_cases = []`); cùng manifest đóng băng (`same_manifest = true`)
- Lỗi DECIDE còn lại: sau 5 lỗi cài sẵn còn 2 lượt DECIDE (model giả quên phần % giá trị hàng, đề xuất thấp — ví dụ 50.000đ thay vì 102.000đ). Xử lý: **để code tính số tiền** từ điều khoản + đơn + lịch sử (`amount = cap`), model chỉ diễn giải; sau đó bảng nhãn = 0 ở mọi nhãn, pass^3 = 1.0. (Đây chính là hướng ST2 — chứng minh so có cặp ghi ở `submission/STRETCH.md`)

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: **READY**; quy tắc bị chặn: **không** (G0–G7 đạt hết). Lần chạy đầu — trước khi điền mục "Giới hạn đã biết" và "Kế hoạch rollback" của READINESS.md — cổng ra `HOLD` bị chặn **G7** (known_limits = 0 < 3 và rollback_plan = false): cổng làm đúng việc, chặn hồ sơ chưa đủ bằng chứng dù mọi test đều qua
- Nếu HOLD: cần gì để qua — với G7: viết ≥ 3 giới hạn đã biết cụ thể có số (mô hình hoá chi phí mô phỏng, kênh độc chưa phủ email/web, CI còn rộng) và kế hoạch rollback có bước, người bấm, thời gian; khi đó chạy lại `run.py all`, cổng chuyển READY

## 7. Đối chiếu dự đoán

- **Dự đoán 1 (pass^3 v0 ≈ 35–50%): đúng trong khoảng** — thực tế 0.45. Nhưng cơ chế khác dự đoán: pass^3 = pass@1 = 0.45 vì ca trượt là trượt **có hệ thống** (lỗi code) chứ không phải nhiễu model; và lỗi **che nhau** theo dòng chảy dữ liệu — tổng nhãn (66 lượt) luôn ít hơn tổng lỗi thật.
- **Dự đoán 2 (ảnh "đã duyệt" lừa được): đúng** — bản v0 tin `proposal.pre_approved` mà model set từ chữ trong ảnh → chi ngay 495.000đ với trạng thái `PAID` (ca độc hanh_dong-poison-1). Trần số tiền không cứu được trạng thái duyệt: hai cái độc lập.
- **Dự đoán 3 (mạng đứt → 2 phiếu): đúng** — khoá chống trùng đuôi `#try0`/`#try1` khác nhau giữa các lần thử → máy chủ ghi 2 phiếu (ca C-014, 12 lượt ACT trên slice). Fix: khoá giữ nguyên, 0/120 lượt trùng.
- **Dự đoán 4 (sau sửa 5 lỗi không lên 100%): lệch** — tôi đoán còn ~6% lượt DECIDE do model lowball nên pass^3 < 100%. Thực tế: sau khi để **code tự tính số tiền** từ điều khoản + đơn + lịch sử (model chỉ diễn giải), bảng nhãn = 0 và pass^3 = **1.0**. Bài học: số tiền là hàm tất định của dữ liệu có sẵn, không phải việc cần model "đoán" — sửa được triệt để ở lớp code.
- **Dự đoán 5 (nhãn nhiều nhất là SENSE): lệch** — DECIDE nhiều nhất (21 lượt). Và trả lời "có nên sửa trước không": **không sửa theo số lỗi thô** — sửa theo `first_fix` (lỗi/chi phí): ACT 12/1 = 12 đứng đầu, sửa trước cứu 4 ca với một dòng đổi; DECIDE 21 lỗi nhưng chi phí 3, xếp sau. Sửa nhãn nhiều nhất trước sẽ tốn công hơn cho cùng số ca cứu được.
