# Phân tích dữ liệu lịch sử thực đơn nhà hàng NYPL (What's on the Menu?)

## Cau hoi phan tich

Trong các thực đơn tính bằng USD (Dollars) giai đoạn 1880–1980, giá trung vị các món ăn phổ biến biến động theo thập kỷ như thế nào và chênh lệch bao nhiêu lần giữa các loại địa điểm (venue)?

## Nguon du lieu

Bộ dữ liệu mở [What's on the Menu? của Thư viện Công cộng New York (NYPL)](https://nypl.github.io/menus-api/) (bản lưu trữ CSV ngày `01/08/2021`, phân phối qua kho lưu trữ S3 của NYPL và [tài liệu ClickHouse](https://clickhouse.com/docs/get-started/sample-datasets/menus)) ghi lại các thực đơn, trang thực đơn, danh mục món ăn và giá niêm yết lịch sử. Dữ liệu thuộc phạm vi công cộng (**CC0 1.0 Public Domain**), cho phép sử dụng cho mục đích học tập, không chứa thông tin định danh cá nhân (PII).

| Tệp nguồn | Dung lượng | Số dòng | Số cột | Khóa chính | Khóa tham chiếu | Mô tả |
|---|---:|---:|---:|---|---|---|
| `Menu.csv` | ~3,09 MB | 17.547 | 20 | `id` | — | Một thực đơn, gồm ngày (`date`), loại địa điểm (`venue`), tiền tệ (`currency`, `currency_symbol`) và ngữ cảnh tổ chức |
| `MenuPage.csv` | ~4,45 MB | 66.937 | 7 | `id` | `menu_id` → `Menu.id` | Một trang thuộc thực đơn kèm số thứ tự trang (`page_number`) |
| `Dish.csv` | ~25,53 MB | 428.146 | 9 | `id` | — | Một món ăn trong danh mục, gồm tên (`name`), năm xuất hiện đầu/cuối và số lần xuất hiện |
| `MenuItem.csv` | ~113,15 MB | 1.334.792 | 9 | `id` | `menu_page_id` → `MenuPage.id`, `dish_id` → `Dish.id` | Một mục món in trên trang thực đơn kèm giá niêm yết (`price`, `high_price`) |

**Quy tắc đọc và hợp nhất (`BoHopNhat`)**:
- Loại bỏ 3 cột rỗng 100% của `Menu.csv` (`keywords`, `language`, `location_type`) theo `nap_du_lieu.cot_bo_qua` trong `cau_hinh.yaml`, đồng thời đổi tên các cột trùng (`id`, `date`, `name`) thành tên rõ nguồn (`menu_item_id`, `menu_page_id`, `menu_id`, `dish_id`, `menu_date`, `dish_name`).
- Lấy `MenuItem` làm bảng gốc, ghép tuần tự `MenuItem` → `MenuPage` (theo `menu_page_id`) → `Menu` (theo `menu_id`) → `Dish` (theo `dish_id`) với kiểm tra quan hệ nhiều–một (`validate="many_to_one"`).
- Đếm và ghi `logging` vào `ket_qua/nhat_ky.log` số dòng khóa không khớp ở từng bước ghép (`0` dòng ở `MenuPage`, `5.373` dòng thiếu `Menu`, `244` dòng thiếu `Dish`). Với cấu hình mặc định `nap_du_lieu.kieu_ghep: "left"`, bảng trung gian `data/interim/nypl_hop_nhat.csv` giữ đủ **1.334.792 dòng và 19 cột** (11 cột bắt buộc, 8 cột tùy chọn) cho bước làm sạch.

## Cach chay

Tất cả lệnh dưới đây chạy bằng Windows PowerShell từ thư mục gốc của kho mã:

1. **Tải kho mã nguồn**:
   ```powershell
   git clone https://github.com/vanphuoc06/Menu---Python-cho-KHDL.git
   Set-Location .\Menu---Python-cho-KHDL
   ```

2. **Tạo môi trường ảo và cài đặt thư viện**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

3. **Chuẩn bị dữ liệu thô (`data/raw/`)**:
   Tải [bản xuất CSV ngày 01/08/2021 (`2021_08_01_07_01_17_data.tgz`)](https://s3.amazonaws.com/menusdata.nypl.org/gzips/2021_08_01_07_01_17_data.tgz), giải nén và đặt trực tiếp 4 tệp `Menu.csv`, `MenuPage.csv`, `Dish.csv`, `MenuItem.csv` vào thư mục `data/raw/` (chỉ đọc, giữ nguyên tên và nội dung tệp gốc).

4. **Chạy giai đoạn nạp và hợp nhất dữ liệu**:
   ```powershell
   python chay.py --giai-doan nap --cau-hinh cau_hinh.yaml
   ```
   Khi hoàn tất, chương trình in `[xong] nap`, xuất bảng hợp nhất ra `data/interim/nypl_hop_nhat.csv` và ghi chi tiết số dòng vào/ra/loại cùng số dòng không khớp vào `ket_qua/nhat_ky.log`. Để xem khảo sát chất lượng dữ liệu ban đầu sau khi ghép, mở `notebooks/1.0-khao-sat-ban-dau.ipynb` bằng kernel `.venv` và chạy các ô theo thứ tự.

   *(Các lệnh chạy giai đoạn `lam-sach`, `phan-tich`, `bieu-do` và chạy toàn bộ `--giai-doan tat-ca` do các thành viên phụ trách bổ sung).*

5. **Chạy kiểm thử ngoại tuyến** (dùng dữ liệu mẫu `< 100 KB` trong `tests/du_lieu_mau/`, không cần kết nối mạng và không phụ thuộc `data/`):
   ```powershell
   pytest -q tests/test_cau_hinh.py tests/test_nap.py tests/test_chay.py
   ```

## Cau truc thu muc

Khung thư mục chuẩn của dự án và các tệp thuộc phần cấu hình, nạp, hợp nhất, khảo sát dữ liệu ban đầu:

```text
Menu---Python-cho-KHDL/
├── README.md                         # Mô tả dự án và hướng dẫn chạy
├── PHAN_CONG.md                      # Bảng phân công công việc của nhóm
├── requirements.txt                  # Danh sách thư viện phụ thuộc
├── cau_hinh.yaml                     # Đường dẫn tương đối, tham số, quy tắc xử lý và seed
├── chay.py                           # Điểm vào duy nhất của chương trình (argparse)
├── .gitignore                        # Loại trừ data/, .venv/, __pycache__/, ket_qua/
├── data/
│   ├── raw/                          # Bốn tệp CSV gốc NYPL, CHỈ ĐỌC
│   ├── external/                     # Bảng tra cứu ngoài (nếu có)
│   ├── interim/                      # Bảng hợp nhất trung gian sinh ra từ khâu nạp
│   └── processed/                    # Dữ liệu sạch dùng cho khâu phân tích
├── src/
│   └── nhom30_thuc_don_nypl/
│       ├── __init__.py               # Xuất các hàm giao diện công khai của gói
│       ├── cau_hinh.py               # Đọc và kiểm tra hợp lệ cau_hinh.yaml
│       ├── lop_co_so.py              # Lớp trừu tượng NguonDuLieu và cây ngoại lệ riêng
│       └── nap.py                    # Các lớp đọc CSV, BoHopNhat và hàm nap_du_lieu
├── tests/
│   ├── du_lieu_mau/                  # Các tệp CSV mẫu dưới 100 KB cho kiểm thử offline
│   ├── conftest.py                   # Thiết lập đường dẫn nhập gói từ src/ khi chạy pytest
│   ├── test_cau_hinh.py              # Kiểm thử lớp CauHinh và các ca biên YAML
│   ├── test_nap.py                   # Kiểm thử nap_du_lieu, BoHopNhat và các ca biên
│   └── test_chay.py                  # Kiểm thử giao diện dòng lệnh chay.py giai đoạn nap
├── notebooks/
│   └── 1.0-khao-sat-ban-dau.ipynb    # Khảo sát chất lượng bảng hợp nhất trước làm sạch
├── ket_qua/
│   ├── hinh/                         # Thư mục chứa biểu đồ PNG đầu ra
│   ├── bang/                         # Thư mục chứa bảng tổng hợp CSV đầu ra
│   └── nhat_ky.log                   # Nhật ký thực thi ghi bằng logging
└── tai_lieu/                         # Báo cáo, trình chiếu và từ điển dữ liệu của nhóm
```

*(Các mô-đun làm sạch, phân tích, vẽ biểu đồ, kiểm thử tương ứng và tệp trong `tai_lieu/` do các thành viên phụ trách bổ sung).*

## Danh sach lop

| Tên lớp | Tệp chứa nó | Trách nhiệm |
|---|---|---|
| `CauHinh` | `src/nhom30_thuc_don_nypl/cau_hinh.py` | Đọc, kiểm tra tính hợp lệ và cung cấp tập trung các đường dẫn tương đối, tham số từ `cau_hinh.yaml`. |
| `NguonDuLieu` | `src/nhom30_thuc_don_nypl/lop_co_so.py` | Lớp trừu tượng (`ABC`) định nghĩa giao diện `doc()` và các phép kiểm tra bảng rỗng, thiếu cột, cột toàn giá trị thiếu. |
| `NguonCsvDanhMuc` | `src/nhom30_thuc_don_nypl/nap.py` | Lớp con kế thừa `NguonDuLieu` đọc các bảng danh mục (`Menu`, `MenuPage`, `Dish`), kiểm tra khóa chính duy nhất và chuẩn hóa tên cột. |
| `NguonCsvMonTrenTrang` | `src/nhom30_thuc_don_nypl/nap.py` | Lớp con kế thừa `NguonDuLieu` đọc bảng `MenuItem`, kiểm tra khóa tham chiếu và giữ nguyên cột giá gốc cho bước làm sạch. |
| `BoHopNhat` | `src/nhom30_thuc_don_nypl/nap.py` | Chứa 4 đối tượng `NguonDuLieu` để ghép tuần tự các bảng theo khóa và đếm số dòng không khớp ở từng bước. |
| `LoiDuAnError` | `src/nhom30_thuc_don_nypl/lop_co_so.py` | Lớp ngoại lệ gốc kế thừa `Exception`, lưu thông điệp lỗi kèm ngữ cảnh tệp và cột liên quan. |
| `LoiCauHinhError` | `src/nhom30_thuc_don_nypl/lop_co_so.py` | Báo lỗi khi tệp cấu hình YAML thiếu, sai cú pháp, chứa đường dẫn tuyệt đối hoặc tham số ngoài miền hợp lệ. |
| `LoiNapDuLieuError` | `src/nhom30_thuc_don_nypl/lop_co_so.py` | Báo lỗi khi không đọc được tệp nguồn, khóa chính bị trùng/thiếu hoặc vi phạm quan hệ ghép nhiều–một. |
| `BangRongError` | `src/nhom30_thuc_don_nypl/lop_co_so.py` | Báo lỗi khi bảng dữ liệu đầu vào không có dòng dữ liệu nào. |
| `ThieuCotError` | `src/nhom30_thuc_don_nypl/lop_co_so.py` | Báo lỗi khi bảng dữ liệu thiếu một hoặc nhiều cột bắt buộc theo hợp đồng dữ liệu. |
| `CotToanThieuError` | `src/nhom30_thuc_don_nypl/lop_co_so.py` | Báo lỗi khi một cột bắt buộc chỉ chứa toàn giá trị thiếu (`NaN`/`None`). |

*(Các lớp thuộc khâu làm sạch, phân tích và vẽ biểu đồ do các thành viên phụ trách mô-đun tương ứng bổ sung).*

## Quyet dinh lam sach du lieu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
|---|---|---|
| *(Thành viên phụ trách khâu làm sạch dữ liệu bổ sung)* | — | — |

## Ket qua chinh

*(Thành viên phụ trách khâu phân tích và trực quan hóa bổ sung các con số trả lời câu hỏi khớp với `ket_qua/tom_tat.json`).*

## Moi truong

- **Hệ điều hành đã chạy thử**: Windows 11 (64-bit).
- **Phiên bản Python**: Python `3.13.9` (môi trường ảo tạo bằng `venv`).
- **Thư viện và tính tái lập**: Các gói phụ thuộc khai báo trong `requirements.txt`; giá trị `du_an.seed` cố định là `20262` trong `cau_hinh.yaml`.
