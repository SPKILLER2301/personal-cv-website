# Website CV

`index.html` là bản CV tĩnh có thể mở trực tiếp. GitHub Actions tạo bản công khai từ tab Google Sheets trước khi triển khai lên Pages.

## Bật đồng bộ

1. Trong **Settings → Secrets and variables → Actions → Secrets**, tạo repository secret `CV_SHEET_ID` với phần ID nằm giữa `/d/` và `/edit` trong URL của bảng tính. Tab `CV_Data` hiện dùng `gid=0`. Khi dùng tab khác, đặt repository variable `CV_SHEET_GID` theo giá trị `gid` trên URL của tab.
2. Trong **Settings → Pages → Build and deployment**, đặt **Source** thành **GitHub Actions**.
3. Trong **Actions → Sync CV with Google Sheets**, chạy **Run workflow** trên `main` để đồng bộ ngay. Workflow cũng chạy hằng giờ.

Giữ hàng tiêu đề và thứ tự tám cột trên `CV_Data`. Trang chỉ xuất những trường CV mà bộ dựng hỗ trợ. Ảnh đại diện dùng liên kết Google Drive có quyền đọc. Các lỗi tải hoặc đọc bảng dừng triển khai và giữ bản đã xuất bản gần nhất.

Workflow dùng bản xuất CSV có quyền đọc công khai. Địa chỉ bảng và CSV nằm ngoài bản triển khai. Nếu bạn chuyển quyền chia sẻ bảng sang **Restricted**, workflow cần thêm cơ chế xác thực Google để có thể đọc dữ liệu.

## Cập nhật khi tải lại trang

1. Tạo dự án Google Apps Script và dùng mã trong `scripts/apps-script/Code.gs` cùng manifest `scripts/apps-script/appsscript.json`. Manifest cấp quyền Sheets chỉ đọc. Trong **Project settings → Script properties**, lưu `CV_SHEET_ID`.
2. Triển khai dạng **Web app**, chạy dưới tài khoản chủ dự án và cho phép **Anyone** gọi ứng dụng. Ứng dụng chỉ đọc các trường được định nghĩa trong tab `CV_Data` và không trả về ID bảng tính.
3. Lưu URL kết thúc bằng `/exec` vào repository variable `CV_LIVE_ENDPOINT`, rồi chạy workflow trên `main`.

Khi có URL này, mỗi lần tải trang sẽ gửi một yêu cầu đọc mới đến Apps Script. Nếu yêu cầu thất bại, trang hiển thị bản CV đã xuất bản gần nhất. Khi cập nhật mã Apps Script, chỉnh sửa bản triển khai hiện có để giữ nguyên URL.
