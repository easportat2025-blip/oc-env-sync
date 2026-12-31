# oc-env-sync — trạng thái máy chủ dạng mã hoá (public repo, dữ liệu nhạy cảm đã mã hoá)

Repo này được tạo bởi bộ kit `oc-upgrade` trên một máy Windows duy nhất. Mục đích: một điểm hẹn công khai
để biết máy chủ còn sống và tình trạng gần nhất của nó — mà không lộ dữ liệu nhạy cảm.

## Nội dung repo

- `status/latest.json` — ảnh chụp trạng thái **đã khử bí mật** (thời gian cập nhật, dung lượng trống,
  RAM trống, tên tiến trình tốn RAM nhất, trạng thái git, danh sách provider đã cấu hình…).
  Không chứa mật khẩu, token, khoá API hay bất kỳ giá trị bí mật nào.
- `status/encrypted/<timestamp>.enc` — ảnh chụp chi tiết đầy đủ hơn, **đã mã hoá AES-256-GCM**.
  Khoá giải mã (passphrase) chỉ tồn tại trong kho DPAPI trên máy chủ (`~/.ocw/secrets/`),
  không bao giờ được đưa lên repo này hay bất kỳ đám mây nào.
- `status/history.jsonl` — dòng nhật ký từng lần đồng bộ (thời gian + tên file mã hoá + SHA-256).
- `.github/workflows/cloudsync-watch.yml` — GitHub Actions canh gác: kiểm tra định dạng ảnh chụp
  và báo động (mở issue) khi quá lâu không thấy đồng bộ mới. Actions không có khoá của máy chủ
  nên chỉ thấy được phần công khai ở trên.

## Đọc trạng thái mới nhất

Xem `status/latest.json` — trường `updated_at` cho biết lần đồng bộ gần nhất (giờ địa phương của máy chủ).
Nếu thời gian đó quá cũ, workflow sẽ tự mở issue `cloud-sync stale` trong repo này.

## Nguyên tắc bảo mật

- Repo public là cố ý: mọi thứ nhạy cảm đều nằm trong file `.enc` (đã mã hoá) hoặc không lên repo.
- Không đặt khoá giải mã, token GitHub, hay thông tin đăng nhập nào vào repo này, kể cả trong Actions.
- Muốn ngừng đồng bộ: xoá thư mục làm việc cục bộ của repo này trên máy chủ là đủ.
