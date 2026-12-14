# Helpdesk Agent (POC) — Chuỗi nhà hàng Vị Việt

Xây dựng **Helpdesk Agent (POC)** hỗ trợ chăm sóc khách hàng cho chuỗi nhà hàng ẩm thực truyền thống **Vị Việt**.

---

## 1. Giới thiệu doanh nghiệp: Chuỗi nhà hàng **Vị Việt**

**Vị Việt** là chuỗi nhà hàng chuyên phục vụ các món ăn và thức uống truyền thống Việt Nam từ cả ba miền Bắc – Trung – Nam, đáp ứng đa dạng hình thức thưởng thức tại chỗ, mang đi và giao hàng tận nơi.

- **Giờ hoạt động:** 07:00 – 22:00 hằng ngày.
- **Ưu thế cạnh tranh trên thị trường:**
  - **Hội tụ tinh hoa ẩm thực 3 miền:** Khách hàng có thể thưởng thức trọn vẹn đặc sản Bắc – Trung – Nam trong cùng một thực đơn mà không cần tìm kiếm nhiều quán khác nhau.
  - **Hương vị chuẩn hóa, phục vụ nhanh:** Quy trình chế biến và định lượng được chuẩn hóa giúp giữ trọn hương vị truyền thống, đảm bảo chất lượng đồng nhất giữa các chi nhánh và tối ưu thời gian chờ.
  - **Nguyên liệu tươi sạch, giá cả hợp lý:** Nguồn nguyên liệu rõ nguồn gốc, phù hợp cho cả bữa ăn hằng ngày của cá nhân lẫn đặt nhóm văn phòng và gia đình.
  - **Trải nghiệm đặt món & CSKH thuận tiện:** Hỗ trợ tra cứu đơn hàng, tình trạng món ăn và giải đáp nhanh chóng trên các kênh trực tuyến.

### Thực đơn chủ lực theo 3 miền

| Vùng miền | Món ăn đặc trưng | Thức uống đi kèm |
| :--- | :--- | :--- |
| **Miền Bắc** | Phở bò đặc biệt, Bún chả Hà Nội, Bánh cuốn nóng | Trà chanh Hà Nội, Nước sấu đá |
| **Miền Trung** | Bún bò Huế, Mì Quảng, Bánh mì heo quay | Trà cung đình Huế, Trà sâm dứa |
| **Miền Nam** | Cơm tấm sườn bì chả, Bánh xèo miền Tây, Gỏi cuốn tôm thịt, Bún thịt nướng | Cà phê sữa đá Sài Gòn, Trà tắc xí muội |

### Hệ thống chi nhánh tại TP.HCM

- **Chi nhánh Phường Sài Gòn, TP.HCM**
- **Chi nhánh Phường Chợ Lớn, TP.HCM**
- **Chi nhánh Phường Thủ Đức, TP.HCM**

---

## 2. Vai trò của Helpdesk Agent

**Helpdesk Agent** đóng vai trò là **trợ lý Chăm sóc Khách hàng tuyến đầu (Tier-1 Support)** trên kênh chat của chuỗi nhà hàng **Vị Việt**, được xây dựng để phục vụ:

- **Tiếp nhận và phân loại đúng nhu cầu ngay từ đầu:** Tự động đọc hiểu câu hỏi tự nhiên của khách hàng, nhận diện đúng mục đích yêu cầu và trích xuất các thông tin quan trọng như mã đơn hàng hoặc số điện thoại.
- **Tra cứu dữ liệu chính xác theo thời gian thực:** Kết nối trực tiếp tới dữ liệu đơn hàng và tình trạng tồn kho món ăn theo từng chi nhánh để phản hồi đúng sự thật, tránh tình trạng trả lời chung chung hoặc sai lệch.
- **Tăng tốc độ phản hồi & bảo đảm an toàn vận hành:** Giải quyết nhanh các yêu cầu tra cứu phổ biến; đồng thời tự động ghi nhận ngữ cảnh và chuyển tiếp cho nhân viên CSKH thật khi gặp các tình huống nhạy cảm hoặc vượt thẩm quyền (như khiếu nại chất lượng, yêu cầu hoàn tiền, hủy hoặc sửa đơn hàng đang xử lý).

---

## 3. 5 loại yêu cầu khách hàng hay gửi

| STT | Mã `intent` | Loại yêu cầu | Ví dụ tin nhắn khách hàng | Cách Helpdesk Agent xử lý |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `track_order` | **Tra cứu trạng thái đơn hàng** | *"Đơn DH1001 của mình giao tới đâu rồi? SĐT 0909123456"* | Tra cứu đơn hàng theo mã đơn hoặc số điện thoại để báo trạng thái, chi nhánh phụ trách và thời gian dự kiến giao. |
| 2 | `check_inventory` | **Kiểm tra tình trạng còn món / tồn kho chi nhánh** | *"Chi nhánh Phường Sài Gòn còn Phở bò đặc biệt với Bún bò Huế không shop?"* | Kiểm tra số suất món ăn còn phục vụ trong ngày tại chi nhánh khách quan tâm. |
| 3 | `complaint_refund` | **Khiếu nại chất lượng / giao thiếu món / yêu cầu hoàn tiền** | *"Đơn DH1002 giao thiếu gỏi cuốn và nước dùng bị nguội, cho mình đổi hoặc hoàn tiền"* | Tra cứu thông tin đơn hàng (nếu có mã hoặc SĐT) để ghi nhận bối cảnh, sau đó chuyển tiếp cho nhân viên CSKH xử lý bồi hoàn. |
| 4 | `modify_cancel_order` | **Thay đổi món, địa chỉ hoặc hủy đơn hàng** | *"Cho mình hủy đơn DH1003 hoặc đổi sang không hành giúp mình"* | Kiểm tra tiến độ xử lý đơn (đang chuẩn bị hay đã bàn giao tài xế) để hướng dẫn hoặc chuyển nhân viên hỗ trợ chỉnh sửa/hủy đơn. |
| 5 | `menu_store_info` | **Hỏi thông tin thực đơn, giá bán, khuyến mãi & giờ mở cửa** | *"Quán mở tới mấy giờ? Cơm tấm sườn bì chả bao nhiêu tiền?"* | Tra cứu thông tin món ăn, giá bán hiện hành hoặc cung cấp thông tin chi nhánh và giờ hoạt động của Vị Việt. |

*(Ngoài 5 nhóm chính trên, hệ thống có thêm nhãn dự phòng `other` cho các câu hỏi ngoài phạm vi phục vụ.)*

---

## 4. Tổng quan cấu trúc dự án

```text
.
├── README.md                 # Giới thiệu chuỗi nhà hàng Vị Việt & 5 loại yêu cầu khách hàng
├── requirements.txt          # Thư viện Python cần thiết (openai, pydantic)
├── .env.example              # Mẫu biến môi trường kết nối LLM API
├── data/                     # Dữ liệu giả JSON (orders.json, inventory.json)
├── src/                      # Mã nguồn schema, tools, LLM client và vòng lặp Agent
├── runs/buoi1.txt            # Kết quả chạy 3 câu hỏi mẫu
└── run_demo.py               # Script chạy demo 3 câu hỏi mẫu
```

---

## 5. Cài đặt & Cấu hình môi trường

1. Cài đặt thư viện:
   ```bash
   pip install -r requirements.txt
   ```

2. Tạo file `.env` từ `.env.example` và điền thông tin API key của bạn (không commit `.env` lên Git):
   ```env
   FITAI_API_KEY=your_api_key_here
   FITAI_BASE_URL=https://api-fit.hcmus.edu.vn/v1
   FITAI_MODEL=Qwen-27B
   ```
