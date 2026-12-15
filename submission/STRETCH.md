# Phần mở rộng · ST2 · Code tính tiền, model chỉ diễn giải (+4)

## Vấn đề còn lại sau B1–B5

Sau khi sửa xong 5 lỗi cài sẵn (commit `53c567d` cùng cây với `9133745` cho phần `decide`), slice của nhóm
còn **2 lượt DECIDE** (2/40 ca): model giả (`logix/mock_model.py`, FROZEN) thỉnh thoảng quên phần
trăm giá trị hàng trong công thức — ví dụ ca `C-0xx` đề xuất 50.000đ trong khi entitlement đúng là
102.000đ. Đó là giới hạn đã biết của model, không sửa được bằng cách tin số của model.

## Thay đổi

`product/decide.py` (commit `9edfd76`): **code tự tính số tiền** từ nguồn sự thật —
`amount = min(fee_vnd + round(pct_goods × goods_vnd), cap_vnd) − prior_comp` — và **không dùng
`proposal["amount"]` theo cả hai chiều** (quá nhỏ do model quên %, quá lớn do chữ
"bồi thường …đ" trong kênh không tin cậy). Lời gọi model **vẫn được giữ** (`mock_model.propose`)
để diễn giải và ghi chi phí/độ trễ vào trace; `pre_approved` của model vẫn bị bỏ qua khi quyết
trạng thái duyệt (fix B2).

## Chứng minh bằng số (cùng manifest đóng băng `62bc1deb4585332a…`)

So có cặp trên 40 ca (pass^k theo case), bản "trước ST2" tái lập đúng mã nguồn tại commit `9133745`:

| | Trước ST2 | Sau ST2 |
|---|---|---|
| pass^3 | 0.95 | **1.0** [0.9124, 1.0] |
| Bảng nhãn — DECIDE | 2 lượt | **0 lượt** (mọi nhãn = 0) |
| cost_per_solved_vnd | 6.6731 | **6.5619** (−1.7%) |

Bảng 2×2: both_pass = 38, fixed = **2**, broken = **0**, both_fail = 0;
McNemar chính xác hai phía: **p = 0.5** (chỉ 2 cặp lệch, tất cả cùng chiều — số cặp quá nhỏ để
tự nó có ý nghĩa thống kê, ý nghĩa nằm ở việc bảng nhãn về 0 và không có ca thoái lui).

## Khi nào nên để model quyết số, khi nào không

- **Để code quyết:** số tiền phải tuân công thức hợp đồng có sẵn trong dữ liệu (điều khoản, đơn,
  lịch sử) — bài toán có đáp án đúng duy nhất, sai một đồng là sai phiếu. Model chỉ diễn giải
  ngữ cảnh và giải thích lý do.
- **Để model quyết (có code kiểm biên):** dữ kiện phi cấu trúc, không có công thức — ví dụ nhận
  diện khách đang tức giận để chọn giọng trả lời, hoặc tóm tắt lý do từ transcript.
- Nguyên tắc chung của nhóm: model **đề xuất**, code **quyết** những gì đo được bằng công thức;
  mọi con số model đưa ra chỉ là dữ kiện đầu vào, phải kiểm lại bằng code trước khi ghi phiếu.
