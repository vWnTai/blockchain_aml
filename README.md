# Hệ thống Mô phỏng Blockchain tích hợp Phát hiện Giao dịch Bất thường (AML)

Đồ án môn học chuyên ngành Công nghệ Thông tin (Khoa CNTT, Trường Đại học Thủy Lợi), xây dựng hệ thống mô phỏng lõi Blockchain bằng Python tích hợp bộ 8 quy tắc phòng chống rửa tiền (Anti-Money Laundering, viết tắt AML), truy vết dòng tiền theo thứ tự thời gian và tự động lập báo cáo giao dịch đáng ngờ (SAR).

Toàn bộ mã nguồn sử dụng định danh tiếng Việt thống nhất giữa phần lõi (`aml_core.py`), giao diện dòng lệnh (`aml_observatory.py`), bộ kiểm thử (`test_aml.py`) và báo cáo đồ án (`baocao_hoan_chinh.docx`).

> **Lưu ý về phạm vi mô phỏng:** Các ngưỡng trong bộ quy tắc (1.000 coin, cửa sổ 60 giây, tỷ lệ 80%, trọng số từng quy tắc và ngưỡng 60 điểm lập SAR) là tham số mô phỏng do nhóm thiết lập cho mục đích học tập và kiểm chứng thuật toán, không phải ngưỡng pháp lý hay xác suất rửa tiền thực tế.

---

## 1. Kiến trúc tổng quan

Hệ thống tách biệt rõ tầng nghiệp vụ lõi và tầng giao diện dòng lệnh:

- **[`aml_core.py`](aml_core.py)**: lớp `AMLCore` quản lý toàn bộ vòng đời ví, khóa mật mã, mempool, đào block, kiểm tra toàn vẹn chuỗi, phân tích 8 quy tắc AML, đóng băng ví hai chiều và xuất báo cáo SAR ra tệp JSON. Tệp này không gọi `input()` nên có thể import độc lập vào giao diện hoặc bộ kiểm thử.
- **[`aml_observatory.py`](aml_observatory.py)**: dựng sẵn 7 kịch bản dữ liệu mẫu, cung cấp menu tương tác (mục `0 - 9`) và chế độ chạy tự động `--demo` để quan sát sổ cái, cảnh báo AML, SAR, truy vết dòng tiền và thử nghiệm giả mạo dữ liệu.

```mermaid
flowchart LR
    U["Người dùng"] --> CLI["aml_observatory.py<br/>Menu CLI & 7 kịch bản mẫu"]
    CLI --> CORE["aml_core.py (Lớp AMLCore)<br/>Ví · Mempool · Số dư dự kiến"]
    CORE --> BC["Tầng Blockchain<br/>SHA-256 · Merkle Tree · ECDSA · PoW"]
    CORE --> AML["Bộ phân tích AML<br/>8 quy tắc · Truy vết thời gian"]
    AML --> SAR["Báo cáo SAR<br/>Lưu cấu trúc & xuất JSON"]
    BC --> VERIFY["kiem_tra_chuoi()<br/>Kiểm tra 5 lớp & phát lại số dư"]
    SAR --> CLI
    VERIFY --> CLI
```

---

## 2. Cấu trúc thư mục

```text
blockchain_aml/
├── aml_core.py              # Lõi Blockchain + Engine 8 quy tắc AML (Python)
├── aml_observatory.py       # Giao diện CLI tương tác và 7 kịch bản demo mẫu
├── test_aml.py              # Bộ kiểm thử đơn vị tự động (17 ca kiểm thử)
├── README.md                # Tổng quan dự án và hướng dẫn cài đặt, chạy thử
├── GIAI_THICH_CODE.md       # Giải thích chi tiết từng phần mã nguồn Python
├── TAI_LIEU_KY_THUAT.md     # Đặc tả cấu trúc dữ liệu và thuật toán lõi
└── baocao_hoan_chinh.docx   # Báo cáo hoàn chỉnh của đồ án
```

---

## 3. Các cơ chế cốt lõi trong `aml_core.py`

### 3.1. Tầng mật mã và sổ cái Blockchain

- **Hàm băm và chuẩn hóa dữ liệu:** sử dụng `SHA-256` trên chuỗi JSON chuẩn hóa (`sort_keys=True`, `separators=(",", ":")`, mã hóa UTF-8) để kết quả băm và ký luôn tất định.
- **Chữ ký số ECDSA (`SECP256k1`):** mỗi ví sinh cặp khóa riêng/công khai; giao dịch `CHUYEN_TIEN` được ký bằng phương thức ký tất định theo chuẩn **RFC 6979** (`sign_deterministic`) nhằm tránh rủi ro lộ khóa từ nguồn số ngẫu nhiên yếu.
- **Cây Merkle (Merkle Tree):** gom toàn bộ giao dịch trong block thành một giá trị `merkle_root` 64 ký tự hex. Thay đổi bất kỳ trường nào trong giao dịch sẽ làm sai lệch `merkle_root`.
- **Mempool và đào block nguyên tử (`dao_block`):** `chuyen_tien()` kiểm tra trên số dư dự kiến (`_trang_thai_du_kien`) để ngăn chi tiêu hai lần trong mempool. Khi đào, `dao_block()` xác thực toàn bộ lô giao dịch chờ bằng `_kiem_tra_giao_dich_cho()` (kể cả trạng thái đóng băng và chữ ký), thực hiện đào PoW và áp dụng trên bản tạm (`ban_tam`), chỉ ghi nhận vào chuỗi chính khi cả block hợp lệ.
- **Số học tiền tệ chính xác:** dùng `Decimal` với độ chính xác 40 chữ số (`DON_VI = 0.01`, trần `1.000` tỷ coin/giao dịch) để tránh sai số dấu phẩy động của `float`.
- **Kiểm tra toàn vẹn 5 lớp (`kiem_tra_chuoi`):** kiểm tra tuần tự liên kết `prev_hash`, `merkle_root`, điều kiện PoW (mặc định tiền tố `"000"`), chữ ký ECDSA từng giao dịch chuyển tiền và phát lại toàn bộ lịch sử để đối chiếu bảng `so_du`.

### 3.2. Bộ 8 quy tắc phát hiện giao dịch bất thường (AML)

Mỗi giao dịch chuyển tiền hợp lệ tăng đồng hồ logic thêm **+10 giây** (hỗ trợ `tang_thoi_gian(so_giay)` để tách kịch bản kiểm thử). Khi chấm điểm, `phan_tich(tx)` chỉ truy xuất lịch sử giao dịch đã xác nhận có `tx_id < tx["tx_id"]` nhằm tránh rò rỉ dữ liệu tương lai, áp dụng cửa sổ trượt **60 giây** (tính cả hai đầu mút `0 <= t_hien_tai - t_truoc <= 60`) và chặn trần điểm tối đa là **100**.

| STT | Mã quy tắc | Giai đoạn (khung FATF) | Điều kiện kích hoạt | Điểm |
|---:|---|---|---|---:|
| 1 | `VI_THEO_DOI` | Định danh đối tượng | Ví gửi hoặc ví nhận thuộc `vi_theo_doi` | +60 |
| 2 | `LAN_TRUYEN_RUI_RO` | Layering | Không thuộc `VI_THEO_DOI`; ví gửi có đường tiền lịch sử từ ví theo dõi dài 1 bước (F1) hoặc 2 bước (F2) | F1: +40<br/>F2: +20 |
| 3 | `GIA_TRI_LON` | Placement | Khoản chuyển hiện tại `>= 1000.00` coin | +30 |
| 4 | `CHIA_NHO` | Placement | Khoản hiện tại `< 1000.00` coin; trong 60 giây có ít nhất 3 khoản gửi `< 1000.00` từ cùng ví với tổng `>= 1000.00` | +35 |
| 5 | `PHAN_TAN` | Layering | Trong 60 giây, cùng ví gửi tiền đến ít nhất 3 ví nhận phân biệt | +20 |
| 6 | `TAN_SUAT` | Layering | Trong 60 giây, cùng ví thực hiện từ 5 lệnh gửi trở lên | +20 |
| 7 | `CHUYEN_TIEP_NHANH` | Layering | Trong 60 giây có nhận tiền vào (`tong_nhan > 0`) và số tiền gửi đi đạt tối thiểu 80% lượng vừa nhận | +35 |
| 8 | `VONG_TRON` | Layering | Tồn tại đường chuyển tiền theo chiều thời gian tăng từ ví nhận quay về ví gửi trong cửa sổ 60 giây | +35 |

**Phân mức rủi ro và cơ chế xử lý:**
- `0 - 29` điểm: **THAP** (bình thường).
- `30 - 59` điểm: **TRUNG BINH** (cảnh báo theo dõi).
- `60 - 100` điểm: **CAO** (tự động lập bản ghi **SAR** trong `bao_cao_sar`, hỗ trợ xuất ra tệp JSON qua `xuat_bao_cao_sar()`).
- Điểm cao không tự động hủy giao dịch hay khóa ví. Việc phong tỏa được tách riêng qua thao tác **đóng băng hai chiều** (`doi_dong_bang`), chặn cả chiều gửi lẫn chiều nhận ở thời điểm tạo lệnh và kiểm tra lại khi đào block.

---

## 4. Hướng dẫn cài đặt và chạy chương trình

### 4.1. Yêu cầu môi trường

- Python 3.10 trở lên (đã kiểm chứng trên Python 3.11.9).
- Thư viện ngoài duy nhất: `ecdsa` (`pip install ecdsa`). Các mô-đun còn lại (`hashlib`, `json`, `decimal`, `argparse`, `copy`, `sys`) nằm sẵn trong thư viện chuẩn Python.

### 4.2. Cài đặt nhanh (Windows PowerShell)

```powershell
git clone https://github.com/vWnTai/blockchain_aml.git
cd blockchain_aml
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ecdsa
```

### 4.3. Các chế độ chạy chính

| Lệnh | Hành vi |
|---|---|
| `python aml_observatory.py` | Khởi tạo 7 kịch bản dữ liệu mẫu, in tổng quan và mở menu tương tác (`0 - 9`). |
| `python aml_observatory.py --demo` | Chạy đủ 7 kịch bản mẫu, in sổ cái, số dư, cảnh báo AML, SAR, truy vết và kiểm tra chuỗi rồi kết thúc. |
| `python aml_observatory.py --trong` | Khởi tạo hệ thống trống (chỉ có Genesis block) để tự thao tác từ đầu. |
| `python aml_core.py` | Chạy ví dụ minh họa nhanh `Alice -> Bob -> Carol -> Alice` ngay trong tệp lõi. |
| `python test_aml.py` | Chạy 17 bài kiểm thử đơn vị cho `aml_core.py` (không bắt buộc cài `pytest`). |

Khi chạy `python aml_observatory.py --demo`, các chỉ số ổn định thu được:

```text
Thời gian mô phỏng: 1950s
Ví: 17 | Block: 12 | Giao dịch chuyển tiền: 15 | Báo cáo SAR: 3
Cảnh báo từ 30 điểm: 9 | Rủi ro cao: 3
Tổng coin đang lưu: 18100.00
Kiểm tra blockchain: HỢP LỆ - PoW, liên kết hash, Merkle Root, chữ ký ECDSA và số dư đều hợp lệ.
```

---

## 5. Kết quả kiểm chứng

- **Bộ kiểm thử đơn vị ([`test_aml.py`](test_aml.py)):** **17/17 PASS** (khởi tạo Genesis, tạo ví và chống trùng tên, cấp coin, chuyển tiền và chữ ký ECDSA, chống chi tiêu hai lần trong mempool, đóng băng hai chiều, phát hiện giả mạo giao dịch, kiểm tra các luật AML và trường `giai_doan`).
- **Bộ kiểm chứng mở rộng trực tiếp trên `aml_core.py` (trong báo cáo):** **26/26 PASS**, bao phủ đủ 8 mã quy tắc, lan truyền F1/F2, kiểm thử biên đúng `60 / 61` giây, trần 100 điểm, đào nguyên tử trên `ban_tam`, xuất SAR JSON và phát hiện 8 dạng tấn công sửa dữ liệu.
- **Đo hiệu năng PoW cục bộ:** khảo sát độ khó từ `d = 0` đến `d = 5`, ghi nhận số lần thử tăng theo quy luật hàm mũ bám sát kỳ vọng lý thuyết `16^d`.

---

## 6. Hạn chế và hướng phát triển

- **Phạm vi mô phỏng:** hệ thống chạy trên một tiến trình cục bộ lưu trạng thái trong RAM, chưa có mạng ngang hàng (P2P), cơ chế lưu trữ bền vững, phân quyền tách biệt khóa ký hoặc dữ liệu định danh KYC thực tế.
- **Đánh giá thuật toán:** sử dụng bộ luật cố định kết hợp truy vết đồ thị tối đa 2 bước (F1/F2) trên kịch bản tổng hợp, chưa có bộ dữ liệu giao dịch thực gắn nhãn để đo precision, recall hay tỷ lệ báo động giả.
- **Hướng mở rộng:** lưu phiên bản chính sách `vi_theo_doi` / `vi_dong_bang` theo thời điểm, lập chỉ mục lịch sử giao dịch theo ví để tối ưu truy vấn, tách dịch vụ quản lý khóa và tích hợp lưu trữ cơ sở dữ liệu cùng biểu đồ trực quan hóa dòng tiền.

---

## 7. Tài liệu tham khảo chính

1. National Institute of Standards and Technology (NIST), *Secure Hash Standard (SHS)*, FIPS PUB 180-4, Aug. 2015.
2. T. Pornin, "Deterministic Usage of the Digital Signature Algorithm (DSA) and Elliptic Curve Digital Signature Algorithm (ECDSA)," IETF RFC 6979, Aug. 2013.
3. V. Chandola, A. Banerjee, and V. Kumar, "Anomaly detection: A survey," *ACM Computing Surveys*, vol. 41, no. 3, Art. no. 15, pp. 1-58, Jul. 2009.
4. Financial Transactions and Reports Analysis Centre of Canada (FINTRAC), *Money laundering and terrorist financing indicators - Virtual currency transactions*.
5. Financial Action Task Force (FATF), *Virtual Assets Red Flag Indicators of Money Laundering and Terrorist Financing*, Sep. 2020.
