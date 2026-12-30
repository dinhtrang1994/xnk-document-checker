# ⚡ XNK Document Checker Pro 2.0
> **Trợ lý Soát Xét & Đối Chiếu Chéo Bộ Chứng Từ Hải Quan (B/L, Invoice, Packing List, C/O, Hợp Đồng, Tờ Khai)** chạy 100% Offline cục bộ trên máy tính cá nhân.

---

## 🌟 Các Tính Năng Đã Được Nâng Cấp Toàn Diện:

1. **Công nghệ Bóc Tách Kép (Digital PDF & AI OCR Scanned PDF):**
   - Đọc siêu tốc các file PDF gốc dạng vector bằng PyMuPDF (`fitz`).
   - Tự động nhận diện bản chụp scan mờ và kích hoạt **EasyOCR** để bóc tách chữ từ tài liệu hình ảnh mà không cần kết nối Internet.

2. **Mở Rộng Bộ Chứng Từ Hỗ Trợ (Từ 4 lên 6 loại):**
   - **Vận đơn đường biển / hàng không (Bill of Lading / Sea Waybill / Air Waybill)**
   - **Phiếu đóng gói chi tiết (Packing List - P/L)**
   - **Hóa đơn thương mại (Commercial Invoice)**
   - **Giấy chứng nhận xuất xứ (C/O Mẫu D, E, AK, EUR.1, CPTPP, RCEP...)**
   - **Hợp đồng ngoại thương (Sales Contract / Purchase Order)**
   - **Tờ khai hải quan điện tử (VNACCS/VCIS)**

3. **Hệ Thống 14 Quy Tắc Kiểm Tra Chéo Chuẩn Hải Quan & Ngoại Thương:**
   - Đối chiếu **Gross Weight** giữa B/L và Packing List (báo động nếu lệch > 0.5 kg).
   - Kiểm tra logic vật lý: **Net Weight $\le$ Gross Weight** trên mọi chứng từ.
   - Đối chiếu **Số lượng kiện hàng (Packages / Cartons)**.
   - Kiểm tra **Số Invoice & Ngày Invoice** trên Hóa đơn, P/L và Ô số 10 của C/O.
   - Kiểm tra **Số Container & Seal**: Tự động tính toán và thẩm định **Check-digit Container theo chuẩn quốc tế ISO 6346**.
   - Thể tích hàng hóa (**Measurement / CBM**).
   - Nhất quán chủ thể ngoại thương (**Shipper / Exporter** và **Consignee / Importer**).
   - Điều kiện giao hàng **Incoterms 2020** (FOB, CIF, CFR, DAP, EXW...) & Đồng tiền thanh toán.
   - Tiêu chí xuất xứ C/O tại Ô số 8 (**WO, PE, RVC, CTH, PSR**) và dấu hiệu C/O cấp sau (**Issued Retroactively**).

4. **Đánh Giá Rủi Ro & Phân Luồng Hải Quan Tự Động:**
   - 🟢 **Luồng Xanh (Điểm 90 - 100%):** Hồ sơ hoàn hảo, sạch số liệu, sẵn sàng thông quan.
   - 🟡 **Luồng Vàng (Điểm 70 - 89%):** Có cảnh báo cần đối soát hồ sơ giấy.
   - 🔴 **Luồng Đỏ (Điểm < 70%):** Phát hiện sai lệch nghiêm trọng, nguy cơ phạt vi phạm hành chính hoặc kiểm hóa thực tế.

5. **Ma Trận Đối Chiếu Trực Quan (Side-by-Side Comparison Matrix):**
   - Bảng so sánh trực quan từng dòng chỉ tiêu giữa các chứng từ kèm nhãn `KHỚP` / `LỆCH`.

6. **Hiệu Chỉnh Tức Thì & Tái Đối Chiếu (Interactive Field Editor):**
   - Cho phép người dùng trực tiếp sửa số liệu bị nhận diện sai/mờ trên giao diện và bấm **⚡ Lưu & Đối Chiếu Lại Ngay** trong tích tắc mà không cần tải lại file.

7. **Bộ Xuất Báo Cáo Đa Định Dạng Chuẩn Doanh Nghiệp:**
   - 📥 **Xuất Word (.docx):** Báo cáo soát xét nội bộ kèm khung chữ ký duyệt truyền tờ khai.
   - 📊 **Xuất Excel (.xlsx):** Bảng ma trận đối chiếu nhiều sheet có màu sắc và định dạng chuẩn.
   - 🖨️ **In Báo Cáo / Lưu PDF:** Tối ưu hóa layout in ấn A4 sắc nét.

8. **Nạp Dữ Liệu Mẫu Thực Chiến 1-Click (Demo Data):**
   - Thử nghiệm ngay 2 kịch bản thực tế (Lô Thép Baosteel chuẩn 100% vs Lô Nông sản bị lệch dữ liệu) chỉ với 1 cú click.

---

## 🚀 Hướng Dẫn Sử Dụng:
1. Nhấp đúp vào file `run.bat` trong thư mục `D:\Ai\xnk-checker-app`.
2. Trình duyệt sẽ tự động mở trang [http://localhost:8000](http://localhost:8000).
3. Chọn cách tải chứng từ:
   - **1 File Gộp Tất Cả:** Tải 1 file PDF chứa toàn bộ hồ sơ.
   - **Từng File Rời Rạc:** Tải riêng B/L, P/L, Invoice, C/O...
   - **Dữ Liệu Mẫu:** Chọn 1 kịch bản mẫu để trải nghiệm tức thì.
4. Xem bảng kết quả, xuất báo cáo Word/Excel hoặc chỉnh sửa dữ liệu theo nhu cầu.

---

## 🛡️ Tính An Toàn & Bảo Mật:
- Xử lý **100% Offline** trên CPU máy tính cá nhân.
- Không có bất kỳ dữ liệu nào được gửi ra ngoài Internet, đảm bảo an toàn tuyệt đối bí mật kinh doanh cho doanh nghiệp và đối tác.
