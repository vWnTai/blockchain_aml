# Hệ thống Mô phỏng Blockchain tích hợp Phát hiện Giao dịch Bất thường (AML)

Đồ án môn học chuyên ngành Công nghệ Thông tin (Khoa CNTT, Trường Đại học Thủy Lợi), xây dựng hệ thống mô phỏng sổ cái Blockchain tích hợp bộ quy tắc phòng chống rửa tiền (Anti-Money Laundering, viết tắt AML), truy vết dòng tiền theo thứ tự thời gian và tự động lập báo cáo giao dịch đáng ngờ (SAR).

Nhằm thể hiện cả góc nhìn thiết kế tầng lõi chuỗi khối lẫn góc nhìn triển khai logic nghiệp vụ trên hợp đồng thông minh, nhóm triển khai song song hai phiên bản dùng chung một bộ 8 quy tắc AML và cùng quy ước định danh tiếng Việt:

- **Phiên bản Python (`aml_core.py`, `aml_observatory.py`)**: tự xây dựng đầy đủ tầng mật mã và sổ cái (chữ ký số ECDSA `SECP256k1` tất định theo RFC 6979, cây Merkle SHA-256, mempool, Proof-of-Work, đào block nguyên tử trên bản tạm, kiểm tra toàn vẹn toàn bộ chuỗi) kết hợp giao diện dòng lệnh và xuất báo cáo SAR ra tệp JSON.
- **Phiên bản Solidity (`AMLCore.sol`)**: hiện thực hóa cùng bộ 8 quy tắc AML, khóa cứng kết quả đánh giá lịch sử (`phanTich`), đồng bộ lan truyền rủi ro F1/F2 theo từng lô tối đa 100 giao dịch (`capNhatLanTruyen`), đóng băng ví hai chiều, phân quyền `onlyOwner`, truy vết `timDuongDi` và kiểm tra chuỗi băm `kiemTraChuoi` trên môi trường EVM (chạy và minh họa trực tiếp trên **Remix IDE**).

> **Lưu ý về phạm vi mô phỏng:** Các ngưỡng trong bộ quy tắc (1.000 coin, cửa sổ 60 giây, tỷ lệ 80%, trọng số điểm và mức 60 điểm sinh SAR) là tham số mô phỏng do nhóm thiết lập cho mục đích học tập và kiểm chứng thuật toán, không phải ngưỡng pháp lý hay xác suất rửa tiền thực tế.

---

## 1. Kiến trúc tổng quan

```mermaid
flowchart LR
    subgraph PY["Nhánh Python (Lõi Blockchain + CLI)"]
        CLI["aml_observatory.py<br/>Menu CLI & 7 kịch bản mẫu"]
        PYCORE["aml_core.py<br/>ECDSA · Merkle · Mempool · PoW<br/>8 quy tắc AML · SAR JSON"]
        CLI --> PYCORE
    end

    subgraph SOL["Nhánh Solidity (Smart Contract trên EVM / Remix IDE)"]
        REMIX["Remix IDE (Remix VM)<br/>Tài khoản & Giao dịch EVM"]
        SOLCORE["AMLCore.sol (^0.8.20)<br/>Hash-chain · onlyOwner · 8 quy tắc AML<br/>Đánh giá lịch sử bất biến · Đồng bộ F1/F2"]
        REMIX --> SOLCORE
    end

    PYCORE -. "Cùng bộ 8 quy tắc & thang điểm AML" .- SOLCORE
```

### Đối chiếu nhanh giữa hai phiên bản

| Khía cạnh | Phiên bản Python (`aml_core.py`) | Phiên bản Solidity (`AMLCore.sol`) |
|---|---|---|
| Mục tiêu chính | Tự cài đặt đầy đủ cấu trúc Blockchain từ tầng mật mã đến ứng dụng AML | Triển khai logic AML on-chain, kế thừa tầng mật mã và đồng thuận của EVM |
| Chữ ký số, Mempool, Đồng thuận | Tự cài đặt ECDSA (`SECP256k1`), Merkle Tree, Mempool, Proof-of-Work | Kế thừa từ giao thức Ethereum / EVM (`msg.sender` xác thực người gọi) |
| Kiểm soát số học tiền tệ | `Decimal` (độ chính xác 40 chữ số, đơn vị `0.01`) | Số nguyên cố định `uint256` (`DECIMALS = 2`, tức `1.00 coin = 100`) |
| Toàn vẹn dữ liệu | Kiểm tra `prev_hash`, Merkle Root, PoW, chữ ký ECDSA và phát lại số dư | Chuỗi băm `keccak256` (`prevHash`, `txHash`) và kiểm tra bằng `kiemTraChuoi()` |
| Phân quyền quản trị | Không phân quyền người gọi (mô phỏng cục bộ trong một tiến trình) | Phân quyền `onlyOwner` cho `capCoin`, `doiTheoDoi`, `doiDongBang`, `tangThoiGian` |
| Thay đổi danh sách theo dõi | `phan_tich(tx)` đọc trực tiếp `vi_theo_doi` hiện tại | Lưu cố định đánh giá cũ theo `phienTheoDoi`; đồng bộ F1/F2 theo lô tối đa 100 giao dịch |
| Giao diện chạy thử | Terminal (`aml_observatory.py`) và kiểm thử Python | **Remix IDE web** hoặc EVM cục bộ (`web3.py` + `py-evm`) |

---

## 2. Cấu trúc thư mục

```text
blockchain_aml/
├── aml_core.py                 # Lõi Blockchain + Engine 8 quy tắc AML (Python)
├── aml_observatory.py          # Giao diện CLI tương tác và 7 kịch bản demo mẫu
├── AMLCore.sol                 # Hợp đồng thông minh AML viết bằng Solidity (^0.8.20)
├── test_aml.py                 # Bộ kiểm thử đơn vị (17 ca kiểm thử cho aml_core.py)
├── test_solidity_aml.py        # Bộ kiểm thử hồi quy EVM cục bộ cho AMLCore.sol
├── README.md                   # Tổng quan dự án và hướng dẫn chạy
├── SOLIDITY_GUIDE.md           # Hướng dẫn biên dịch, đồng bộ F1/F2 và lưu ý gas trên Remix
├── KICH_BAN_DEMO_SOLIDITY.md   # Kịch bản thuyết trình demo đủ 8 luật trên Remix IDE
├── GIAI_THICH_CODE.md          # Tài liệu giải thích chi tiết từng phần mã nguồn Python
├── TAI_LIEU_KY_THUAT.md        # Tài liệu mô tả cấu trúc dữ liệu và đặc tả kỹ thuật Python
└── baocao_hoan_chinh.docx      # Báo cáo hoàn chỉnh của đồ án (kèm Phụ lục A mã nguồn Solidity)
```

---

## 3. Bộ 8 quy tắc phát hiện giao dịch bất thường (AML)

Cả `aml_core.py` và `AMLCore.sol` sử dụng chung 8 mã quy tắc, cửa sổ trượt thời gian **60 giây** (tính cả hai đầu mút `0 <= t_hien_tai - t_truoc <= 60`), trần điểm tối đa **100** và đồng hồ logic tăng **+10 giây** sau mỗi giao dịch chuyển tiền hợp lệ.

| STT | Mã quy tắc | Giai đoạn (khung FATF) | Điều kiện kích hoạt | Điểm |
|---:|---|---|---|---:|
| 1 | `VI_THEO_DOI` | Định danh đối tượng | Ví gửi hoặc ví nhận nằm trong danh sách theo dõi hiện tại | +60 |
| 2 | `LAN_TRUYEN_RUI_RO` | Layering | Không thuộc `VI_THEO_DOI`; ví gửi nhận dòng tiền lịch sử từ ví theo dõi sau 1 bước (F1) hoặc 2 bước (F2) | F1: +40<br/>F2: +20 |
| 3 | `GIA_TRI_LON` | Placement | Số tiền giao dịch hiện tại `>= 1000.00` coin | +30 |
| 4 | `CHIA_NHO` | Placement | Giao dịch hiện tại `< 1000.00` coin; trong 60 giây có ít nhất 3 lệnh gửi `< 1000.00` từ cùng ví với tổng `>= 1000.00` | +35 |
| 5 | `PHAN_TAN` | Layering | Trong 60 giây, cùng một ví gửi tiền đến ít nhất 3 ví nhận phân biệt | +20 |
| 6 | `TAN_SUAT` | Layering | Trong 60 giây, cùng một ví thực hiện từ 5 lệnh gửi trở lên | +20 |
| 7 | `CHUYEN_TIEP_NHANH` | Layering | Trong 60 giây có nhận tiền vào (`tong_nhan > 0`) và số tiền gửi đi đạt tối thiểu 80% lượng vừa nhận | +35 |
| 8 | `VONG_TRON` | Layering | Tồn tại đường chuyển tiền theo chiều thời gian tăng từ ví nhận quay về ví gửi trong cửa sổ 60 giây | +35 |

**Phân mức rủi ro và cơ chế xử lý:**
- `0 - 29` điểm: **THAP** (bình thường).
- `30 - 59` điểm: **TRUNG BINH** (cảnh báo theo dõi).
- `60 - 100` điểm: **CAO** (tự động lập báo cáo **SAR** khi giao dịch được ghi nhận).
- Điểm rủi ro cao không tự động hủy giao dịch hay khóa ví. Việc chặn giao dịch được tách riêng qua chức năng **đóng băng hai chiều** (`doi_dong_bang` / `doiDongBang`), chặn cả chiều gửi lẫn chiều nhận.

---

## 4. Hướng dẫn chạy phiên bản Python

### 4.1. Yêu cầu môi trường

- Python 3.10 trở lên (đã kiểm chứng trên Python 3.11.9).
- Thư viện ngoài duy nhất: `ecdsa` (`pip install ecdsa`). Các thư viện khác (`hashlib`, `json`, `decimal`, `argparse`, `copy`) thuộc thư viện chuẩn của Python.

### 4.2. Cài đặt và chạy lệnh

```powershell
git clone https://github.com/vWnTai/blockchain_aml.git
cd blockchain_aml
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ecdsa
```

Các chế độ chạy chính:

| Lệnh | Mục đích |
|---|---|
| `python aml_observatory.py` | Khởi tạo 7 kịch bản dữ liệu mẫu, in tổng quan và mở menu tương tác (mục `0 - 9`). |
| `python aml_observatory.py --demo` | Chạy toàn bộ kịch bản mẫu, in sổ cái, cảnh báo AML, SAR, truy vết, kiểm tra chuỗi rồi thoát. |
| `python aml_observatory.py --trong` | Khởi tạo hệ thống trống (chỉ có Genesis block) để tự thao tác từ đầu. |
| `python aml_core.py` | Chạy kịch bản minh họa nhanh Alice -> Bob -> Carol -> Alice ngay trong tệp lõi. |
| `python test_aml.py` | Chạy 17 bài kiểm thử đơn vị độc lập cho `aml_core.py` (không bắt buộc cài `pytest`). |

---

## 5. Hướng dẫn chạy phiên bản Solidity trên Remix IDE

Phiên bản `AMLCore.sol` được thiết kế để biên dịch và minh họa trực tiếp trên trình duyệt tại [Remix IDE](https://remix.ethereum.org/) mà không cần cài đặt node cục bộ.

### 5.1. Các bước biên dịch và triển khai

1. Mở [Remix IDE](https://remix.ethereum.org/), tạo tệp `AMLCore.sol` và dán toàn bộ nội dung tệp [AMLCore.sol](AMLCore.sol).
2. Vào thẻ **Solidity Compiler**:
   - Chọn trình biên dịch trong khoảng `0.8.20` đến `0.8.28` (nhóm kiểm chứng trên `0.8.28`).
   - Mở mục **Advanced Configurations**, **bắt buộc tích chọn `Enable optimization`** và giữ `Runs = 200` (khi tắt optimizer, runtime bytecode lên tới 24.457 byte, sát trần EIP-170 là 24.576 byte; bật optimizer giảm còn 14.809 byte, đạt 60,3% giới hạn).
   - Chọn **EVM Version** là `shanghai` (hoặc `cancun`), sau đó bấm **Compile AMLCore.sol**.
3. Chuyển sang thẻ **Deploy & Run Transactions**:
   - Tại **Environment**, chọn **Remix VM (Shanghai)**.
   - Giữ **Account** đầu tiên làm quản trị viên (`owner`) và để ô **Value = 0 Wei**.
   - Bấm **Deploy**.

### 5.2. Quy ước thao tác quan trọng trên Remix

- **Đơn vị tiền tệ:** `1.00 coin = 100` đơn vị (`DECIMALS = 2`). Ví dụ muốn chuyển `100.00` coin cần nhập `10000`; muốn chuyển `1000.00` coin cần nhập `100000`.
- **Chuyển đổi tài khoản gọi hàm:** `chuyenTien(denVi, soTien)` lấy người gửi từ `msg.sender`. Khi muốn Bob chuyển tiền cho Carol, cần đổi ô **Account** sang địa chỉ của Bob trước khi bấm gọi hàm.
- **Đồng bộ sau khi đổi watchlist:** mỗi lần `owner` gọi `doiTheoDoi(vi)`, hợp đồng tăng `phienTheoDoi` và yêu cầu phát lại lịch sử theo lô tối đa 100 giao dịch bằng `capNhatLanTruyen(100)` cho đến khi `daDongBoLanTruyen == soLuongGiaoDich`. Khi chưa đồng bộ xong, `chuyenTien` sẽ từ chối với thông báo `Can capNhatLanTruyen.`.
- **Đánh giá lịch sử bất biến:** kết quả `phanTich(txId)` được lưu cố định tại thời điểm giao dịch hoàn tất; việc bật/tắt watchlist về sau không làm thay đổi điểm hay SAR của giao dịch cũ.

Xem hướng dẫn chi tiết từng bước và kịch bản thuyết trình đầy đủ tại:
- [SOLIDITY_GUIDE.md](SOLIDITY_GUIDE.md): giải thích cơ chế đồng bộ F1/F2, lưu đánh giá lịch sử và chi phí gas.
- [KICH_BAN_DEMO_SOLIDITY.md](KICH_BAN_DEMO_SOLIDITY.md): kịch bản thực hành liên tục đủ 8 luật AML trên cùng một hợp đồng đã deploy.

---

## 6. Kết quả kiểm chứng thực nghiệm

### 6.1. Phiên bản Python (`aml_core.py`)

- **Kiểm thử đơn vị (`test_aml.py`):** 17/17 ca đạt (khởi tạo genesis, tạo ví, cấp coin, chuyển tiền, chữ ký ECDSA, đóng băng hai chiều, mempool, các luật AML và ánh xạ giai đoạn).
- **Kiểm chứng mở rộng theo báo cáo:** 26/26 ca đạt, bao phủ đủ 8 mã quy tắc, lan truyền F1/F2, biên thời gian 60/61 giây, trần 100 điểm, đào nguyên tử trên `ban_tam` và phát hiện 8 dạng can thiệp dữ liệu (sửa số tiền, sửa chữ ký, phá liên kết hash, sửa số dư, cắt ghép block...).

### 6.2. Phiên bản Solidity (`AMLCore.sol`)

Biên dịch với `solc 0.8.28`, kiểm thử tự động 34/34 ca đạt trên máy ảo EVM cục bộ (`web3.py 7.3.0`, `eth-tester 0.14.0b1`, `py-evm 0.12.1b1`, `EVM = shanghai`):

| Cấu hình biên dịch | Creation Bytecode | Runtime Bytecode | Tỷ lệ so với trần EIP-170 (24.576 B) | Gas triển khai (`Deploy`) |
|---|---:|---:|---:|---:|
| `Shanghai`, Optimizer OFF | 24.560 B | 24.457 B | 99,5% | 5.374.529 gas |
| `Shanghai`, Optimizer ON (`runs=200`) | 14.862 B | 14.809 B | 60,3% | 3.301.722 gas (-38,6%) |
| `Cancun`, Optimizer ON (`runs=200`) | 14.841 B | 14.788 B | 60,2% | - |

Một số mức tiêu thụ gas tiêu biểu khi bật Optimizer (`runs=200`):
- `taoVi` (từ ví thứ 2): `77.284` gas; `capCoin`: `75.185` gas; `doiTheoDoi`: `57.180` gas; `doiDongBang`: `49.856` gas.
- `chuyenTien` bình thường (0 điểm): `306.041` gas; kích hoạt 1 luật không sinh SAR (`GIA_TRI_LON` / `CHUYEN_TIEP_NHANH`): `376.014` - `407.857` gas; kích hoạt nhiều luật và lập SAR (75 - 100 điểm): `1.020.789` - `1.081.083` gas.
- `capNhatLanTruyen` đồng bộ theo lô `10 / 50 / 100` giao dịch: `203.334 / 436.154 / 727.179` gas (~5.800 gas cho mỗi giao dịch tăng thêm trong lô).

---

## 7. Hạn chế của mô phỏng và hướng phát triển

- **Môi trường cục bộ:** phiên bản Python chạy trong một tiến trình trên RAM, chưa có mạng ngang hàng P2P, đồng bộ nhiều nút hay lưu trữ bền vững vào cơ sở dữ liệu; phiên bản Solidity kiểm chứng trên Remix VM / PyEVM.
- **Thuật toán chấm điểm:** sử dụng bộ luật cố định kết hợp truy vết đồ thị tối đa 2 bước (F1/F2), chưa tích hợp mô hình học máy trên tập dữ liệu giao dịch có nhãn thực tế nên chưa đo precision/recall hay tỷ lệ báo động giả ngoài dữ liệu mô phỏng.
- **Khả năng mở rộng:** các hàm đọc lịch sử toàn phần như `timDuongDi()` và `kiemTraChuoi()` trên Solidity phù hợp cho quy mô mô phỏng; khi dữ liệu lớn cần kết hợp lập chỉ mục ngoài chuỗi (indexer / event log).

---

## 8. Tài liệu tham khảo chính

1. V. Chandola, A. Banerjee, and V. Kumar, "Anomaly Detection: A Survey," *ACM Computing Surveys*, vol. 41, no. 3, art. 15, Jul. 2009.
2. FATF, *Virtual Assets Red Flag Indicators of Money Laundering and Terrorist Financing*, Paris, France: FATF, Sep. 2020.
3. FINTRAC, *Money laundering and terrorist financing indicators - Virtual currency transactions*, Ottawa, Canada.
4. NIST, *Secure Hash Standard (SHS)*, FIPS PUB 180-4, Aug. 2015.
5. T. Pornin, *Deterministic Usage of the Digital Signature Algorithm (DSA) and Elliptic Curve Digital Signature Algorithm (ECDSA)*, IETF RFC 6979, Aug. 2013.
6. Ethereum Foundation, *Solidity Documentation (v0.8.20+)* và *EIP-170: Contract Code Size Limit*.
