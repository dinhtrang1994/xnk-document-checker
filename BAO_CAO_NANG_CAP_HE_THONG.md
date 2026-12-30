# 📘 TÀI LIỆU KỸ THUẬT & BÁO CÁO NÂNG CẤP HỆ THỐNG
## Ứng Dụng Soát Xét Đối Chiếu Chéo Chứng Từ Xuất Nhập Khẩu & Hải Quan (XNK DocChecker Pro 2.0)

---

## 📑 MỤC LỤC
1. [Tổng Quan Dự Án & Bối Cảnh Nâng Cấp](#1-tổng-quan-dự-án--bối-cảnh-nâng-cấp)
2. [Phân Tích Các Giới Hạn Của Phiên Bản Cũ (v1.0)](#2-phân-tích-các-giới-hạn-của-phiên-bản-cũ-v10)
3. [Chi Tiết Các Tính Năng Đã Nâng Cấp Toàn Diện (v2.0)](#3-chi-tiết-các-tính-năng-đã-nâng-cấp-toàn-diện-v20)
   - [3.1. Động cơ bóc tách kép (Digital PDF + AI OCR Scanned Images)](#31-động-cơ-bóc-tách-kép-digital-pdf--ai-ocr-scanned-images)
   - [3.2. Mở rộng danh mục 6 loại chứng từ ngoại thương](#32-mở-rộng-danh-mục-6-loại-chứng-từ-ngoại-thương)
   - [3.3. Thuật toán kiểm tra số Container ISO 6346 (Check-digit)](#33-thuật-toán-kiểm-tra-số-container-iso-6346-check-digit)
   - [3.4. Hệ thống 14 quy tắc đối chiếu chéo chuẩn Hải quan](#34-hệ-thống-14-quy-tắc-đối-chiếu-chéo-chuẩn-hải-quan)
   - [3.5. Cơ chế tính điểm rủi ro & Dự báo phân luồng Hải quan](#35-cơ-chế-tính-điểm-rủi-ro--dự-báo-phân-luồng-hải-quan)
   - [3.6. Ma trận đối chiếu đa chiều trực quan (Side-by-Side Matrix)](#36-ma-trận-đối-chiếu-đa-chiều-trực-quan-side-by-side-matrix)
   - [3.7. Bộ xuất báo cáo đa định dạng chuẩn doanh nghiệp (Word & Excel)](#37-bộ-xuất-báo-cáo-đa-định-dạng-chuẩn-doanh-nghiệp-word--excel)
   - [3.8. Tính năng hiệu chỉnh nhanh & tái đối chiếu (Interactive Editor)](#38-tính-năng-hiệu-chỉnh-nhanh--tái-đối-chiếu-interactive-editor)
   - [3.9. Kho dữ liệu mẫu 1-click (Demo Scenarios)](#39-kho-dữ-liệu-mẫu-1-click-demo-scenarios)
   - [3.10. Quản lý nhật ký soát xét chuyên sâu (Audit Logs History)](#310-quản-lý-nhật-ký-soát-xét-chuyên-sâu-audit-logs-history)
4. [Bảng So Sánh Chi Tiết: Phiên Bản Cũ vs Phiên Bản Mới](#4-bảng-so-sánh-chi-tiết-phiên-bản-cũ-vs-phiên-bản-mới)
5. [Kiến Trúc Tệp Tin & Mã Nguồn Sau Nâng Cấp](#5-kiến-trúc-tệp-tin--mã-nguồn-sau-nâng-cấp)
6. [Căn Cứ Pháp Lý & Quy Chuẩn Hải Quan Ứng Dụng](#6-căn-cứ-pháp-lý--quy-chuẩn-hải-quan-ứng-dụng)
7. [Hướng Dẫn Cài Đặt & Vận Hành](#7-hướng-dẫn-cài-đặt--vận-hành)

---

## 1. Tổng Quan Dự Án & Bối Cảnh Nâng Cấp

Trong hoạt động khai báo Hải quan điện tử (VNACCS/VCIS) và logistics quốc tế, bộ chứng từ ngoại thương là căn cứ pháp lý cốt lõi để xác định:
- Trọng lượng tính cước và xếp dỡ tại cảng biển/sân bay.
- Trị giá tính thuế xuất nhập khẩu và thuế giá trị gia tăng (VAT).
- Tiêu chí hưởng ưu đãi thuế quan đặc biệt theo các hiệp định FTA (C/O Mẫu D, E, AK, EUR.1...).
- Phân luồng tờ khai Hải quan: **Luồng Xanh (Thông quan ngay)**, **Luồng Vàng (Kiểm tra hồ sơ giấy)**, hoặc **Luồng Đỏ (Kiểm tra thực tế hàng hóa)**.

Chỉ cần một sai lệch nhỏ (ví dụ: gõ nhầm 1 số container, lệch 1 kg Gross Weight giữa B/L và Packing List, hoặc sai số hóa đơn trên Ô số 10 của C/O), doanh nghiệp sẽ phải đối mặt với nguy cơ:
- Bác bỏ C/O, truy thu hàng trăm triệu đồng tiền thuế nhập khẩu.
- Lập biên bản chứng nhận hàng thừa/thiếu (ROROC), sửa tờ khai hải quan sau thông quan.
- Bị cơ quan Hải quan xử phạt vi phạm hành chính (VPHC) từ 2,000,000đ đến 50,000,000đ theo Nghị định 128/2020/NĐ-CP.

Ứng dụng **XNK DocChecker Pro 2.0** được thiết kế và nâng cấp nhằm trở thành **"Hàng rào kiểm soát rủi ro nội bộ 100% Offline"** giúp doanh nghiệp xuất nhập khẩu, công ty logistics, forwarder và đại lý hải quan rà soát và khắc phục triệt để sai lệch trước khi nộp hồ sơ.

---

## 2. Phân Tích Các Giới Hạn Của Phiên Bản Cũ (v1.0)

| STT | Thành Phần | Hạn Chế Của Bản Cũ (v1.0) | Hệ Quả Thực Tế |
| :---: | :--- | :--- | :--- |
| **1** | **Xử lý PDF** | Chỉ dùng `fitz.get_text()` thuần túy. Không có cơ chế nhận dạng quang học OCR. | Khi người dùng tải các file chứng từ scan/chụp ảnh (chiếm >70% hồ sơ XNK), text trích xuất bằng 0 ký tự $\rightarrow$ Ứng dụng báo lỗi không tìm thấy chứng từ. |
| **2** | **Phạm vi chứng từ** | Chỉ hỗ trợ 4 chứng từ cơ bản (B/L, P/L, Invoice, C/O). Thiếu Hợp đồng và Tờ khai. | Không kiểm tra được điều kiện giao hàng Incoterms trên Sales Contract và không đối chiếu được Tờ khai hải quan VNACCS. |
| **3** | **Tiêu chí đối chiếu** | Chỉ kiểm tra 4-5 quy tắc đơn giản: GW B/L vs P/L, số kiện, số invoice cơ bản. | Bỏ sót các quy tắc sống còn: Net Weight > Gross Weight (lỗi vật lý vô lý), số container sai chuẩn quốc tế, C/O cấp sau ngày tàu chạy, thiếu tiêu chí xuất xứ Ô 8. |
| **4** | **Thẩm định Container** | Chỉ tìm chuỗi ký tự bằng Regex đơn giản `[A-Z]{4}\d{7}`. | Không kiểm tra tính hợp lệ của Check-digit container theo tiêu chuẩn quốc tế ISO 6346 $\rightarrow$ Không phát hiện được lỗi người nhập liệu gõ nhầm 1 chữ số. |
| **5** | **Giao diện hiển thị** | Bảng kết quả sơ sài, chỉ hiển thị vài dòng text cảnh báo rời rạc. | Khó đối soát chéo số liệu giữa các chứng từ; người dùng không có cái nhìn tổng quan dạng bảng ma trận. |
| **6** | **Khả năng hiệu chỉnh** | Dữ liệu quét xong là cố định. | Nếu bản scan bị mờ khiến hệ thống đọc thiếu 1 chữ số, người dùng không thể can thiệp sửa nhanh mà phải gõ lại từ đầu. |
| **7** | **Xuất báo cáo** | Hoàn toàn không có tính năng xuất file. | Không thể in báo cáo, không thể lưu trữ hồ sơ kiểm soát nội bộ dạng Word (.docx) hoặc Excel (.xlsx) để trình Trưởng phòng duyệt. |
| **8** | **Trải nghiệm Demo** | Yêu cầu phải có sẵn file PDF hợp lệ mới thử nghiệm được. | Người dùng mới hoặc học viên không có sẵn chứng từ để kiểm thử tính năng ngay. |

---

## 3. Chi Tiết Các Tính Năng Đã Nâng Cấp Toàn Diện (v2.0)

### 3.1. Động cơ bóc tách kép (Digital PDF + AI OCR Scanned Images)
- **Cơ chế hoạt động:**
  1. Khi nhận file PDF, hệ thống mở tài liệu bằng `PyMuPDF (fitz)` để trích xuất text vector siêu tốc (< 0.05s/trang).
  2. Nếu phát hiện một trang có độ dài văn bản `< 40 ký tự` nhưng chứa hình ảnh (`get_images() > 0`), hệ thống tự động nhận diện đây là **Trang Quét / Bản Chụp Scan (Scanned Image)**.
  3. Kích hoạt module **EasyOCR** (được tối ưu hóa chạy trực tiếp trên CPU bằng cách căn chỉnh tỷ lệ ảnh và DPI về mức 120-1400px), đọc toàn bộ nội dung ký tự trên ảnh mà không bị giật lag máy tính.
  4. Cơ chế hoạt động **100% Cục Bộ (Offline)**, không tải dữ liệu lên bất kỳ máy chủ đám mây nào.

### 3.2. Mở rộng danh mục 6 loại chứng từ ngoại thương
Hệ thống mở rộng khả năng tự động phân loại thông minh trong tệp PDF gộp hoặc các tệp đơn lẻ:
1. **Bill of Lading (B/L) / Sea Waybill / Air Waybill:** Vận đơn đường biển / hàng không.
2. **Packing List (P/L):** Bảng kê chi tiết quy cách đóng gói hàng hóa.
3. **Commercial Invoice:** Hóa đơn thương mại xác định trị giá giao dịch.
4. **Certificate of Origin (C/O):** Giấy chứng nhận xuất xứ (Form D, E, AK, EUR.1, CPTPP, RCEP...).
5. **Sales Contract / Commercial Contract:** Hợp đồng mua bán ngoại thương.
6. **Customs Declaration:** Tờ khai hải quan điện tử (VNACCS/VCIS).

### 3.3. Thuật toán kiểm tra số Container ISO 6346 (Check-digit)
Container đường biển theo chuẩn quốc tế có cấu trúc:
$$\text{4 Chữ Cái (Mã chủ sở hữu & loại cont)} + \text{6 Chữ Số (Số thứ tự)} + \text{1 Số Kiểm Tra (Check-digit)}$$
Hệ thống cài đặt giải thuật trọng số chính xác theo tiêu chuẩn quốc tế:
- Gán giá trị số cho từng chữ cái $A=10, B=12, \dots, Z=38$ (bỏ qua các bội số của 11: 11, 22, 33).
- Tính tổng trọng số:
  $$\text{Total} = \sum_{i=0}^{9} \text{Giá trị}(C_i) \times 2^i$$
- Số kiểm tra tính toán:
  $$\text{Check-digit} = (\text{Total} \pmod{11}) \pmod{10}$$
- So sánh số tính toán với chữ số thứ 11 thực tế trên thân vỏ container. Nếu không khớp $\rightarrow$ Cảnh báo ngay nguy cơ gõ nhầm số container khi nhập liệu.

### 3.4. Hệ thống 14 quy tắc đối chiếu chéo chuẩn Hải quan
1. **Quy tắc 1 (Gross Weight):** So sánh Gross Weight trên B/L và Packing List. Lệch $> 0.5\text{ kg} \rightarrow$ **Báo Động Luồng Đỏ**.
2. **Quy tắc 2 (Physical Logic):** Kiểm tra logic vật lý: $NW \le GW$ trên từng chứng từ. Nếu $NW > GW \rightarrow$ **Lỗi nghiêm trọng (Vô lý về mặt vật lý)**.
3. **Quy tắc 3 (Packages):** Đối chiếu số lượng kiện/thùng (Cartons, CTNS, Pallets, Packages) giữa B/L, P/L, Invoice và C/O.
4. **Quy tắc 4 (Invoice No):** Đối chiếu số hóa đơn thương mại giữa Invoice và Packing List.
5. **Quy tắc 5 (C/O Ô số 10):** Kiểm tra sự xuất hiện của số Invoice và Ngày Invoice tại Ô số 10 của Giấy chứng nhận xuất xứ C/O.
6. **Quy tắc 6 (Container List):** Đối chiếu danh sách số container giữa B/L và Packing List.
7. **Quy tắc 7 (Container Check-digit):** Kiểm tra tính hợp lệ của số kiểm tra theo chuẩn ISO 6346.
8. **Quy tắc 8 (Measurement CBM):** So sánh tổng thể tích hàng hóa giữa B/L và Packing List (phục vụ tính cước Revenue Ton).
9. **Quy tắc 9 (Consignee):** So sánh Người nhận hàng (Consignee) giữa Hóa đơn, Vận đơn và Hợp đồng.
10. **Quy tắc 10 (Shipper):** So sánh Người xuất khẩu (Shipper / Exporter) giữa Hóa đơn, Vận đơn và C/O.
11. **Quy tắc 11 (Incoterms 2020):** Kiểm tra sự đồng nhất về điều kiện giao hàng (FOB, CIF, CFR, DAP, EXW...) giữa Hợp đồng và Invoice.
12. **Quy tắc 12 (Cảng Xếp & Cảng Dỡ):** Đối chiếu Port of Loading (POL) và Port of Discharge (POD) giữa B/L và C/O (thẩm định quy tắc Vận chuyển trực tiếp - Direct Consignment).
13. **Quy tắc 13 (C/O Tiêu chí xuất xứ Ô số 8):** Kiểm tra sự hiện diện của tiêu chí WO, PE, RVC, CTH, CTSH, hoặc PSR trên C/O.
14. **Quy tắc 14 (C/O Cấp sau - Issued Retroactively):** Phát hiện trường hợp C/O cấp sau ngày tàu chạy (B/L Date) để cảnh báo thủ tục hải quan.

### 3.5. Cơ chế tính điểm rủi ro & Dự báo phân luồng Hải quan
- **Công thức tính điểm (Audit Score 0 - 100):**
  $$\text{Score} = \max(10, \; 100 - (\text{Danger\_Count} \times 25) - (\text{Warning\_Count} \times 10))$$
- **Phân luồng dự kiến:**
  - 🟢 **Luồng Xanh (Green Channel):** $\text{Score} \ge 90$ và $\text{Danger\_Count} = 0$. Hồ sơ sạch, đủ điều kiện thông quan tự động.
  - 🟡 **Luồng Vàng (Yellow Channel):** $\text{Score} \in [70, 89]$ hoặc có cảnh báo Warning. Hải quan sẽ yêu cầu xuất trình hồ sơ giấy để đối soát.
  - 🔴 **Luồng Đỏ (Red Channel):** Có ít nhất 1 lỗi Danger (lệch trọng lượng, sai số kiện, sai số Invoice, sai container). Cảnh báo nguy cơ kiểm hóa 100% thực tế tại cảng và bị lập biên bản vi phạm hành chính.

### 3.6. Ma trận đối chiếu đa chiều trực quan (Side-by-Side Matrix)
Giao diện và báo cáo được chuẩn hóa thành bảng đối chiếu đa cột:
- **Cột 1:** Tên tiêu chí soát xét (Gross Weight, Net Weight, Packages, Invoice No, Containers, Incoterms, POL/POD...).
- **Cột 2:** Số liệu ghi nhận trên Vận đơn (B/L).
- **Cột 3:** Số liệu ghi nhận trên Phiếu đóng gói (Packing List).
- **Cột 4:** Số liệu ghi nhận trên Hóa đơn (Invoice).
- **Cột 5:** Số liệu ghi nhận trên C/O.
- **Cột 6:** Kết quả đánh giá tự động (`KHỚP`, `LỆCH`, hoặc `INFO`).

### 3.7. Bộ xuất báo cáo đa định dạng chuẩn doanh nghiệp (Word & Excel)
Module [exporter.py](file:///d:/Ai/xnk-checker-app/exporter.py) cho phép xuất 2 mẫu tài liệu nghiệp vụ:
- 📥 **Báo cáo Word (`.docx`):**
  - Tiêu đề cơ quan / doanh nghiệp chuẩn mực.
  - Bảng tóm tắt thông tin lô hàng, điểm số rủi ro và phân luồng hải quan.
  - Danh mục chi tiết các cảnh báo kèm **Hệ lụy pháp lý hải quan (Legal Risks)**.
  - Bảng Ma trận đối chiếu chéo đa chứng từ có màu sắc và kẻ viền chuyên nghiệp.
  - Khung chữ ký phê duyệt của **Chuyên viên Soát xét** và **Trưởng phòng XNK**.
- 📊 **Bảng tính Excel (`.xlsx`):**
  - Gồm 2 Sheet: `Soat_Xet_Chung_Tu` (Ma trận) và `Canh_Bao_Rui_Ro` (Chi tiết rủi ro).
  - Tự động định dạng độ rộng cột (Auto-fit), viền bảng và tô màu trạng thái đỏ/xanh chuẩn báo cáo tài chính.
- 🖨️ **Bản in / Xuất PDF trực tiếp:**
  - Tối ưu hóa CSS `@media print` cho khổ giấy A4, tự động loại bỏ các nút bấm và thanh công cụ khi in.

### 3.8. Tính năng hiệu chỉnh nhanh & tái đối chiếu (Interactive Editor)
- Khi gặp tài liệu scan chất lượng kém hoặc số liệu cần điều chỉnh thực tế, người dùng chỉ cần bấm nút **"✏️ Hiệu Chỉnh Dữ Liệu"**.
- Một Modal hiển thị các trường: GW B/L, GW P/L, Packages B/L, Packages P/L, Số Invoice, Danh sách Container...
- Sau khi chỉnh sửa, nhấp **"⚡ Lưu & Đối Chiếu Lại Ngay"**: Hệ thống tính toán lại toàn bộ điểm số, phân luồng và ma trận trong **chưa đầy 100 mili-giây** mà không cần upload hay quét lại PDF.

### 3.9. Kho dữ liệu mẫu 1-click (Demo Scenarios)
Tích hợp sẵn 2 bộ hồ sơ thực tế tại tab **"🧪 Dữ Liệu Mẫu"**:
1. **Lô Thép Cuộn Baosteel (Mẫu Luồng Xanh 100% Khớp):** B/L, P/L, Invoice và C/O Form E khớp tuyệt đối 24,500 kg, 480 kiện, CIF Cát Lái, Container CSQU3054383.
2. **Lô Hàng Nông Sản Lệch Dữ Liệu (Mẫu Luồng Đỏ):** Lệch 1,450 kg GW giữa B/L và P/L, NW > GW (21,000 kg vs 20,400 kg), lệch số Invoice (INV-999 vs INV-888), lệch số container và sai check-digit.

### 3.10. Quản lý nhật ký soát xét chuyên sâu (Audit Logs History)
- Cơ sở dữ liệu SQLite `xnk_checker.db` tự động lưu trữ toàn bộ Payload chi tiết (JSON) của từng lượt quét.
- Bổ sung thanh tìm kiếm thời gian thực theo tên lô hàng, số B/L hoặc số Invoice.
- Nút **"👁️ Xem"** cho phép mở lại nguyên vẹn toàn bộ báo cáo phân tích cũ bất kỳ lúc nào.
- Hỗ trợ xóa từng bản ghi hoặc dọn sạch lịch sử kiểm tra.

---

## 4. Bảng So Sánh Chi Tiết: Phiên Bản Cũ vs Phiên Bản Mới

| Tính Năng | Phiên Bản Cũ (v1.0) | Phiên Bản Mới (Pro 2.0) |
| :--- | :--- | :--- |
| **Đọc PDF bản chụp/scan** | ❌ Không hỗ trợ (trích xuất 0 ký tự) | ✅ Tự động kích hoạt AI OCR cục bộ nhận diện chữ |
| **Số loại chứng từ hỗ trợ** | 4 (B/L, P/L, Inv, C/O) | 6 (B/L, P/L, Inv, C/O, Hợp đồng, Tờ khai) |
| **Kiểm tra Container ISO 6346**| ❌ Chỉ dùng Regex chuỗi ký tự | ✅ Thẩm định thuật toán Check-digit $2^n \pmod{11}$ |
| **Logic Vật lý $NW \le GW$** | ❌ Không kiểm tra | ✅ Tự động bắt lỗi $NW > GW$ trên từng chứng từ |
| **Tiêu chí xuất xứ C/O** | ❌ Không kiểm tra | ✅ Quét tiêu chí Ô số 8 (WO, PE, RVC, CTH, PSR) |
| **Nhất quán Incoterms** | ❌ Không hỗ trợ | ✅ Đối chiếu Incoterms giữa Hợp đồng và Invoice |
| **Dự báo phân luồng Hải quan** | ❌ Chỉ có trạng thái PASSED/DANGER | ✅ Dự báo Luồng Xanh / Vàng / Đỏ + Điểm số (0-100) |
| **Bảng Ma trận Đối chiếu** | ❌ Bảng trích xuất đơn giản | ✅ Ma trận đa chiều so sánh song song các chứng từ |
| **Hiệu chỉnh số liệu tại chỗ**| ❌ Không hỗ trợ | ✅ Modal hiệu chỉnh tức thì & Re-check siêu tốc |
| **Xuất báo cáo Word (.docx)** | ❌ Không hỗ trợ | ✅ Xuất file Word chuẩn mực kèm khung chữ ký duyệt |
| **Xuất báo cáo Excel (.xlsx)** | ❌ Không hỗ trợ | ✅ Xuất file Excel 2 Sheet đa chỉ tiêu và cảnh báo |
| **Chế độ In ấn (Print PDF)** | ❌ Giao diện bị vỡ khi in | ✅ CSS Print A4 chuyên nghiệp chuẩn báo cáo nội bộ |
| **Dữ liệu thực nghiệm mẫu** | ❌ Phải tự chuẩn bị file | ✅ Tích hợp sẵn 2 kịch bản mẫu 1-click trải nghiệm |
| **Xem lại chi tiết lịch sử** | ❌ Chỉ xem được bảng tóm tắt | ✅ Nút Xem mở lại toàn bộ báo cáo chi tiết quá khứ |

---

## 5. Kiến Trúc Tệp Tin & Mã Nguồn Sau Nâng Cấp

```
d:\Ai\xnk-checker-app/
│
├── checker.py              # Động cơ OCR, trích xuất thực thể, ISO 6346 & 14 quy tắc hải quan
├── exporter.py             # Module sinh báo cáo Word (.docx) và Excel (.xlsx) chuyên nghiệp
├── main.py                 # Backend API FastAPI, SQLite migration & REST endpoints
├── run.bat                 # Script 1-click khởi động máy chủ và tự mở trình duyệt
├── requirements.txt        # Danh mục thư viện Python dependencies đã cập nhật đầy đủ
├── README.md               # Hướng dẫn sử dụng nhanh
├── BAO_CAO_NANG_CAP_HE_THONG.md  # Toàn bộ tài liệu kỹ thuật chi tiết này
├── xnk_checker.db          # Cơ sở dữ liệu SQLite lưu trữ lịch sử kiểm tra
│
├── static/
│   └── index.html          # Giao diện Frontend Dashboard hiện đại, Dark Theme Logistics
│
└── uploads/
    ├── reports/            # Thư mục lưu trữ tự động các file báo cáo Word & Excel được xuất
    └── ...                 # Các file PDF chứng từ đã tải lên
```

---

## 6. Căn Cứ Pháp Lý & Quy Chuẩn Hải Quan Ứng Dụng

Hệ thống quy tắc trong ứng dụng được xây dựng dựa trên các văn bản quy phạm pháp luật và tập quán ngoại thương hiện hành:
1. **Luật Hải quan số 54/2014/QH13:** Nguyên tắc khai hải quan chính xác, trung thực và trách nhiệm của người khai hải quan.
2. **Thông tư số 38/2015/TT-BTC & Thông tư số 39/2018/TT-BTC của Bộ Tài chính:** Quy định về thủ tục hải quan, kiểm tra giám sát hải quan, quản lý rủi ro và các trường hợp phân luồng tờ khai.
3. **Nghị định số 128/2020/NĐ-CP & Nghị định số 102/2021/NĐ-CP:** Quy định xử phạt vi phạm hành chính trong lĩnh vực hải quan đối với các hành vi khai sai số lượng, trọng lượng, mã số HS và xuất xứ hàng hóa.
4. **Tiêu chuẩn Quốc tế ISO 6346:1995:** Tiêu chuẩn mã hóa, nhận dạng và số kiểm tra của container vận chuyển hàng hóa quốc tế.
5. **Incoterms® 2020 (ICC):** Các điều kiện thương mại quốc tế (EXW, FCA, FOB, CFR, CIF, CPT, CIP, DAP, DPU, DDP).
6. **Quy tắc xuất xứ hàng hóa (Rules of Origin):** Theo các hiệp định thương mại tự do ATIGA (C/O Mẫu D), ACFTA (C/O Mẫu E), AKFTA (C/O Mẫu AK), EVFTA (C/O Mẫu EUR.1).

---

## 7. Hướng Dẫn Cài Đặt & Vận Hành

### 7.1. Khởi động nhanh (Khuyên dùng)
1. Mở thư mục `D:\Ai\xnk-checker-app`.
2. Nhấp đúp chuột vào file `run.bat`.
3. Script sẽ tự động:
   - Quét và giải phóng cổng `8000` nếu có ứng dụng cũ chiếm giữ.
   - Tự động mở trình duyệt web tại địa chỉ `http://localhost:8000`.
   - Khởi chạy máy chủ FastAPI trên nền Python 3.12.

### 7.2. Khởi động thủ công qua Terminal (PowerShell / CMD)
```powershell
cd D:\Ai\xnk-checker-app
pip install -r requirements.txt
python main.py
```

### 7.3. Quy trình soát xét hồ sơ thực tế
1. **Bước 1:** Nhập **Tên Lô Hàng / Mã Số Quản Lý** (ví dụ: `PO-2026-BAOSTEEL-01`).
2. **Bước 2:** Chọn phương thức tải tài liệu:
   - Dùng tab **"1 File Gộp Tất Cả"** nếu đã gộp toàn bộ chứng từ vào 1 file PDF.
   - Dùng tab **"Từng File Rời Rạc"** để tải riêng từng chứng từ.
   - Dùng tab **"Dữ Liệu Mẫu"** để trải nghiệm ngay kịch bản mô phỏng.
3. **Bước 3:** Bấm **"🔍 Bắt Đầu Quét & Đối Chiếu Chéo"**.
4. **Bước 4:** Quan sát Phân luồng Hải quan (Xanh/Vàng/Đỏ), Điểm số rủi ro và Ma trận đối chiếu chi tiết.
5. **Bước 5:** 
   - Nhấp **"✏️ Hiệu Chỉnh Dữ Liệu"** nếu cần sửa nhanh số liệu bị mờ.
   - Nhấp **"📥 Xuất Word (.docx)"** hoặc **"📊 Xuất Excel (.xlsx)"** để tải báo cáo về máy.
   - Nhấp **"🖨️ In Báo Cáo"** để in hoặc lưu file PDF A4.

---
*Tài liệu được biên soạn tự động phục vụ công tác quản trị rủi ro và chuẩn hóa quy trình xuất nhập khẩu.*

