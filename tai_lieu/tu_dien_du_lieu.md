# Từ điển dữ liệu — What's on the Menu? (NYPL)

Tài liệu mô tả ý nghĩa, kiểu, đơn vị và miền giá trị của từng cột trong bảng dữ liệu của đồ án.

## 1. Phạm vi và quy ước

- **Nguồn:** 4 tệp CSV gốc của NYPL trong `data/raw/` (`Menu.csv`, `MenuPage.csv`, `Dish.csv`, `MenuItem.csv`), giấy phép CC0 1.0 (phạm vi công cộng), không chứa thông tin định danh cá nhân.
- **Bảng được mô tả (mục 2):** bảng hợp nhất `data/interim/nypl_hop_nhat.csv` (đầu ra của `nap_du_lieu`) và bảng sạch `data/processed/nypl_sach.csv` (đầu ra của `lam_sach`). Hai bảng có **cùng 19 cột**; khác nhau ở kiểu dữ liệu và số dòng.
- **Một dòng là gì:** một **mục món** (`MenuItem`) in trên một trang của một thực đơn. Các cột của thực đơn, trang và món được ghép vào dòng đó, nên cùng một giá trị thực đơn lặp lại ở nhiều dòng.
- **Khoá:** `menu_item_id` duy nhất cho mỗi dòng; `menu_page_id`, `menu_id`, `dish_id` là khoá tham chiếu tới trang, thực đơn và món. Ghép `left` giữ lại dòng có khoá không khớp (các cột của bảng bên kia để trống); số dòng không khớp ghi trong `ket_qua/nhat_ky.log`.
- **"Miền giá trị"** là miền hợp lệ **sau làm sạch**, lấy từ mục `lam_sach` của `cau_hinh.yaml`. Ô ngoài miền được đưa về thiếu (`NaN`), không xoá dòng.
- **"Kiểu"** là kiểu pandas sau `lam_sach`: `Int64` là số nguyên cho phép thiếu, `float64` là số thực, `datetime64` là ngày, `string` là chuỗi. Khi đọc lại `nypl_sach.csv` bằng `pd.read_csv`, cột `Int64` có ô thiếu (như `dish_id`, `page_number`, các cột năm và đếm) được đọc thành `float64`; giá trị không đổi, và trong tệp chúng vẫn ghi là số nguyên.
- **"Thiếu (≈)"** là tỷ lệ ô thiếu sau làm sạch, làm tròn, đo trên `data/processed/nypl_sach.csv` (1.312.154 dòng). Nếu chạy trên bản dữ liệu khác, con số thật nằm trong `ket_qua/nhat_ky.log`.

## 2. Các cột của bảng hợp nhất và bảng sạch

### 2.1 Từ `MenuItem.csv` (mục món trên trang)

| Cột | Ý nghĩa | Kiểu | Đơn vị | Miền giá trị | Thiếu (≈) và ghi chú |
|---|---|---|---|---|---|
| `menu_item_id` | Mã định danh mục món (cột `id` gốc), duy nhất trên mỗi dòng. | `Int64` | Mã số, không có đơn vị | Số nguyên ≥ 1 | Không thiếu. |
| `menu_page_id` | Mã trang thực đơn chứa mục món, khoá ngoại tới trang. | `Int64` | Mã số | Số nguyên ≥ 1 | Không thiếu. Cùng `dish_id` làm khoá khử trùng. |
| `dish_id` | Mã món ăn trong danh mục món, khoá ngoại tới món. | `Int64` | Mã số | Số nguyên ≥ 1 | 241 dòng. Dòng thiếu `dish_id` không bị coi là trùng. |
| `price` | Giá niêm yết của món trên thực đơn. | `float64` | **Đơn vị tiền tệ của thực đơn** (cột `currency`); không quy đổi | ≥ `gia_toi_thieu` (0,0). Quan sát: 0 đến 180.000 | ≈ 33 %. Giá âm hoặc không phải số thành thiếu. Giá 0 được giữ lại. Giá rất lớn được giữ nguyên. |
| `high_price` | Giá cao của khoảng giá, khi món niêm yết một khoảng thay vì một giá. | `float64` | Như `price` | ≥ 0,0. Quan sát: 0 đến 7.800 | ≈ 93 % (đa số món chỉ có một giá). Nếu `high_price` < `price` thì đổi chỗ hai giá trị. |

### 2.2 Từ `MenuPage.csv` (trang thực đơn)

| Cột | Ý nghĩa | Kiểu | Đơn vị | Miền giá trị | Thiếu (≈) và ghi chú |
|---|---|---|---|---|---|
| `menu_id` | Mã thực đơn mà trang thuộc về, khoá ngoại tới thực đơn. | `Int64` | Mã số | Số nguyên ≥ 1 | Không thiếu. |
| `page_number` | Số thứ tự của trang trong thực đơn. | `Int64` | Số trang (bắt đầu từ 1) | Số nguyên ≥ 1. Quan sát: 1 đến 62 | ≈ 5 %. |

### 2.3 Từ `Menu.csv` (thực đơn)

Các cột này lặp lại trên mọi dòng của cùng một thực đơn. Dòng có `menu_id` không khớp với `Menu.csv` có toàn bộ các cột dưới đây để trống.

| Cột | Ý nghĩa | Kiểu | Đơn vị | Miền giá trị | Thiếu (≈) và ghi chú |
|---|---|---|---|---|---|
| `menu_date` | Ngày của thực đơn (cột `date` gốc). Tệp gốc ghi dạng `YYYY-MM-DD` (10 ký tự); nếu thiếu tháng hoặc ngày thì quy về ngày 1. | `datetime64` | Ngày dương lịch | Từ 01/01/1800 đến 31/12/2026 (`nam_hop_le`). Quan sát: 1851 đến 2015 | ≈ 4,5 %. Ngày không đọc được hoặc ngoài miền (ví dụ `0001-01-01`) thành thiếu. |
| `currency` | Tên tiền tệ in trên thực đơn, đã chuẩn hoá. | `string` | Tên tiền tệ | Tập danh mục (≈ 42 giá trị), như `Dollars`, `Deutsche Marks`, `Francs`, `Canadian Dollars`, `Shillings`. `Dollars` chiếm ≈ 65 % dòng. | ≈ 28 %. Biến thể `usd`, `dollar`, `us dollars` được gộp về `Dollars` (xem `chuan_hoa_tien_te`). |
| `currency_symbol` | Ký hiệu tiền tệ đi kèm `currency`. | `string` | Ký hiệu | Tập danh mục (≈ 34 giá trị), như `$`, `DM`, `FF`, `C$`, `s`. | ≈ 28 %. `s`, `S`, `usd` chỉ đổi thành `$` khi `currency` là `Dollars` hoặc chưa biết. Vì vậy Shillings giữ ký hiệu `s` và Austrian Schillings giữ `S`; mọi dòng `Dollars` đều có ký hiệu `$`. |
| `venue` | Loại địa điểm phát hành thực đơn. | `string` | Nhãn phân loại viết hoa | Tập danh mục (≈ 181 giá trị), như `COMMERCIAL`, `RESTAURANT`, `SOC`, `RAILROAD`, `HOTEL`. | ≈ 65 %. Các biến thể `COM`, `comm` được gộp về `COMMERCIAL` (xem `chuan_hoa_venue`). Có nhiều nhãn hiếm. |
| `event` | Bữa ăn hoặc sự kiện của thực đơn. | `string` | Nhãn tự do | Chuỗi, ≈ 1.700 giá trị khác nhau, như `DINNER`, `BREAKFAST`, `LUNCHEON`, `DAILY MENU`. | ≈ 66 %. Cắt ký tự `[]();,` ở hai đầu, gộp khác biệt hoa/thường. |
| `place` | Địa danh nơi lập thực đơn, dạng văn bản tự do. | `string` | Tên địa danh | Chuỗi, ≈ 3.600 giá trị khác nhau, như `NEW YORK, NY`, `EN ROUTE`. | ≈ 65 %. Cùng một nơi có thể viết nhiều cách (`NEW YORK`, `NEW YORK, NY`); chưa gộp. |
| `sponsor` | Tổ chức đứng tên thực đơn: nhà hàng, khách sạn, hãng tàu... | `string` | Tên riêng | Chuỗi, ≈ 6.100 giá trị khác nhau. | ≈ 8 %. |

### 2.4 Từ `Dish.csv` (món ăn trong danh mục)

Các cột này đặc trưng cho **món**, lặp lại trên mọi dòng cùng `dish_id`, và tính trên **toàn bộ tập dữ liệu**, không riêng một thực đơn.

| Cột | Ý nghĩa | Kiểu | Đơn vị | Miền giá trị | Thiếu (≈) và ghi chú |
|---|---|---|---|---|---|
| `dish_name` | Tên món (cột `name` gốc). | `string` | Chuỗi văn bản | Chuỗi, ≈ 380.000 giá trị khác nhau. | 246 dòng (thiếu `dish_id` hoặc `dish_id` không có trong `Dish.csv`). Chỉ gộp khoảng trắng và hoa/thường, không cắt ngoặc vì ngoặc có thể thuộc tên món. |
| `first_appeared` | Năm sớm nhất món xuất hiện trên một thực đơn. | `Int64` | Năm dương lịch | Số nguyên từ 1800 đến 2026. Quan sát: 1851 đến 2012 | ≈ 7 %. Giá trị gốc `0`, `1`, `2928` ngoài miền thành thiếu. Nếu lớn hơn `last_appeared` thì đổi chỗ. |
| `last_appeared` | Năm muộn nhất món xuất hiện trên một thực đơn. | `Int64` | Năm dương lịch | Số nguyên từ 1800 đến 2026. Quan sát: 1851 đến 2012 | ≈ 8 %. Xử lý như `first_appeared`. |
| `menus_appeared` | Số thực đơn khác nhau có món này. | `Int64` | Số thực đơn | Số nguyên ≥ 0. Quan sát: 0 đến 7.741 | Không thiếu. |
| `times_appeared` | Tổng số lần món xuất hiện (một thực đơn có thể có món nhiều lần). | `Int64` | Số lần | Số nguyên ≥ 0. Quan sát: 0 đến 8.484 | Không thiếu sau làm sạch. Giá trị âm trong tệp gốc (nhỏ nhất −6) thành thiếu. |

## 3. Cột gốc không đưa vào bảng hợp nhất

Bốn tệp gốc có 45 cột. Bảng hợp nhất dùng 22 cột gốc, nhưng ba cặp khoá trùng nhau (`MenuPage.id` và `MenuItem.menu_page_id`; `Menu.id` và `MenuPage.menu_id`; `Dish.id` và `MenuItem.dish_id`) nên chỉ còn 19 cột. **23 cột** còn lại không cần cho câu hỏi phân tích và không nằm trong `cot_bat_buoc` hay cột tuỳ chọn của `nap_du_lieu`. Bảng dưới ghi lại để tài liệu đủ cột.

| Bảng gốc | Cột | Ý nghĩa | Đơn vị / miền quan sát | Lý do không dùng |
|---|---|---|---|---|
| `Menu` | `keywords`, `language`, `location_type` | Từ khoá, ngôn ngữ, loại vị trí. | — | **Trống 100 %**, loại bỏ theo `nap_du_lieu.cot_bo_qua`. |
| `Menu` | `name` | Tên hoặc tiêu đề thực đơn. | Chuỗi, trống ≈ 82 % | Thiếu quá nhiều. |
| `Menu` | `physical_description` | Mô tả vật lý của bản thực đơn (khổ, chất liệu, màu). | Chuỗi, trống ≈ 16 % | Không liên quan giá. |
| `Menu` | `occasion` | Dịp tổ chức (ví dụ lễ, kỷ niệm). | Chuỗi, trống ≈ 78 % | Thiếu quá nhiều. |
| `Menu` | `notes` | Ghi chú tự do của người nhập liệu. | Chuỗi, trống ≈ 40 % | Văn bản tự do. |
| `Menu` | `call_number` | Số hiệu lưu trữ của NYPL. | Chuỗi, trống ≈ 9 % | Mã quản lý thư viện. |
| `Menu` | `location` | Mô tả vị trí/nơi bán dạng văn bản. | Chuỗi, không thiếu | Đã có `place` và `venue` phục vụ câu hỏi. |
| `Menu` | `status` | Trạng thái chép lại (transcribe) thực đơn: đã hoàn tất hay đang chờ duyệt. | `complete` hoặc `under review` | Không phục vụ câu hỏi. |
| `Menu` | `page_count` | Số trang của thực đơn. | Số nguyên 1 đến 74 | Không phục vụ câu hỏi. |
| `Menu` | `dish_count` | Số món của thực đơn. | Số nguyên 0 đến 4.053 | Không phục vụ câu hỏi. |
| `MenuPage` | `image_id` | Mã ảnh quét của trang. | Chuỗi | Mã quản lý ảnh. |
| `MenuPage` | `full_height`, `full_width` | Kích thước ảnh trang gốc. | Điểm ảnh (pixel); cao 616 đến 12.044, rộng 558 đến 9.175 | Không phục vụ câu hỏi. |
| `MenuPage` | `uuid` | Mã UUID của trang trên NYPL Digital Collections. | Chuỗi | Mã định danh ngoài. |
| `MenuItem` | `created_at`, `updated_at` | Thời điểm tạo và sửa bản ghi **trong hệ thống nhập liệu**, không phải ngày thực đơn. | Chuỗi `YYYY-MM-DD HH:MM:SS UTC` | Siêu dữ liệu nhập liệu. |
| `MenuItem` | `xpos`, `ypos` | Vị trí món trên ảnh trang. | Tỷ lệ so với bề rộng, bề cao ảnh, từ 0 đến 1 | Không phục vụ câu hỏi. |
| `Dish` | `description` | Mô tả món. | — | **Trống 100 %**. |
| `Dish` | `lowest_price`, `highest_price` | Giá thấp nhất và cao nhất đã ghi cho món trên mọi thực đơn. | Theo tiền tệ từng thực đơn, nên không so sánh được giữa các tiền tệ | Giá 0 chiếm ≈ 52 % số món ở `lowest_price`, nhiều khả năng thay cho "chưa biết". Câu hỏi dùng `price` của từng mục món. |

## 4. Lưu ý khi dùng dữ liệu

- **Giá đa tiền tệ:** `price` và `high_price` tính theo `currency` của từng thực đơn. Câu hỏi phân tích chỉ so sánh trong nhóm `currency == "Dollars"` (`phan_tich.tien_te_muc_tieu`), không quy đổi tỷ giá.
- **Giá thiếu nhiều:** khoảng một phần ba dòng không có `price` và gần như mọi dòng không có `high_price`; khâu phân tích cần lọc theo cột nó dùng.
- **Cột thực đơn thiếu theo khối:** `menu_date`, `currency`, `venue`, `event`, `place`, `sponsor` cùng thiếu khi thực đơn không có thông tin hoặc khoá thực đơn không khớp.
- **Cột của món không phải của thực đơn:** `first_appeared`, `last_appeared`, `menus_appeared`, `times_appeared` đếm trên cả tập dữ liệu; không dùng chúng để suy ra thời điểm của một thực đơn cụ thể.
- **Danh mục viết khác nhau chưa gộp hết:** `place`, `event`, `sponsor` còn nhiều biến thể gần giống nhau vì quy tắc chuẩn hoá chỉ gộp khác biệt hoa/thường, khoảng trắng và ký tự thừa.
- **Tham số:** mọi ngưỡng và bảng ánh xạ nêu ở trên nằm trong `cau_hinh.yaml` (mục `lam_sach`); đổi ở đó mà không cần sửa mã.
