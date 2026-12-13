# 🔎 AML Observatory — Mô phỏng Blockchain và phát hiện giao dịch bất thường

> **Tài liệu dành cho người mới:** đọc từ trên xuống để hiểu chương trình làm gì, dữ liệu đi đâu, mỗi hàm giải quyết việc gì và vì sao kết quả xuất hiện như vậy.
>
> Hướng dẫn CLI sử dụng [`aml_core.py`](aml_core.py) và [`aml_observatory.py`](aml_observatory.py). Phiên bản API tiếng Anh [`aml_core_en.py`](aml_core_en.py) được giới thiệu ở phần 1.4 và là phiên bản đối chiếu trong báo cáo. Các con số AML là tham số mô phỏng, không phải ngưỡng pháp lý hoặc xác suất rửa tiền.

**Báo cáo mới nhất:** [Báo cáo hoàn chỉnh](baocao_hoan_chinh.docx), có cơ sở lý thuyết về phát hiện bất thường, danh mục từ viết tắt, danh mục hình ảnh, danh mục 18 bảng và tài liệu tham khảo. Xem [phạm vi kiểm chứng](#kiem-chung) trước khi sử dụng số liệu trong thuyết trình.

```mermaid
flowchart LR
    U["👤 Người dùng"] --> CLI["🖥️ aml_observatory.py<br/>Menu và kịch bản mẫu"]
    CLI --> CORE["⚙️ aml_core.py<br/>Ví, giao dịch và số dư"]
    CORE --> BC["⛓️ Blockchain<br/>ECDSA · Merkle · PoW"]
    CORE --> AML["🔎 Phân tích AML<br/>8 quy tắc chấm điểm"]
    AML --> SAR["📋 SAR<br/>Báo cáo giao dịch đáng ngờ"]
    BC --> OUT["📊 Hiển thị và kiểm tra"]
    SAR --> OUT
    OUT --> CLI
    classDef ui fill:#dbeafe,stroke:#2563eb,color:#172554;
    classDef engine fill:#ede9fe,stroke:#7c3aed,color:#2e1065;
    classDef ledger fill:#dcfce7,stroke:#16a34a,color:#14532d;
    classDef alert fill:#ffedd5,stroke:#ea580c,color:#7c2d12;
    class U,CLI,OUT ui;
    class CORE engine;
    class BC ledger;
    class AML,SAR alert;
```

## Mục lục và lộ trình đọc

| Nếu bạn muốn… | Đọc phần… |
|---|---|
| Chạy được ngay | [1. Cài đặt và chạy](#cai-dat) |
| Hiểu từ vựng trước khi đọc code | [2. Các khái niệm](#khai-niem) |
| Nắm cách hai file phối hợp | [3. Kiến trúc và điểm bắt đầu](#kien-truc) |
| Hiểu biến, dictionary và cấu trúc dữ liệu | [4. Bản đồ dữ liệu](#du-lieu) |
| Hiểu một giao dịch từ lúc nhập đến khi có báo cáo | [5. Vòng đời giao dịch](#vong-doi) |
| Hiểu chữ ký, Merkle Tree và đào block | [6. Các cơ chế mật mã](#mat-ma) |
| Tự tính được điểm rủi ro | [7. Tám quy tắc AML](#quy-tac) |
| Hiểu truy vết và lan truyền rủi ro | [8. Thuật toán đồ thị](#do-thi) |
| Hiểu chương trình phát hiện sửa dữ liệu thế nào | [9. Kiểm tra toàn vẹn](#toan-ven) |
| Đọc và sửa từng hàm | [10. Tra cứu hàm trong lõi](#ham-core), [11. Tra cứu giao diện](#ham-cli) |
| Đối chiếu với kết quả chạy thật | [12. Giải mã dữ liệu mẫu](#demo) |
| Thực hành từng bước | [13. Bài thực hành](#thuc-hanh) |
| Tránh hiểu nhầm và xử lý lỗi | [14. Giới hạn](#gioi-han), [15. Câu hỏi thường gặp](#hoi-dap) |
| Phân biệt kiểm thử hai phiên bản lõi | [16. Kiểm chứng và tái lập](#kiem-chung) |
| Tìm báo cáo và nguồn học thuật | [17. Báo cáo và tài liệu tham khảo](#tai-lieu) |

**Lộ trình khuyên dùng:** chạy demo → đọc khái niệm → theo một giao dịch → học mật mã → tự tính AML → mở code theo bảng hàm.

<a id="cai-dat"></a>

## 1. Cài đặt và chạy

### 1.1. Những file cần biết

```text
blockchain_aml/
├── aml_core.py                  # Lõi có tên API tiếng Việt, được CLI sử dụng
├── aml_core_en.py               # Lõi có tên API tiếng Anh, dùng đối chiếu báo cáo
├── aml_observatory.py           # Menu dòng lệnh và kịch bản demo
├── test_aml.py                  # 17 bài kiểm thử cho aml_core.py
├── AMLCore.sol                 # Bản chuyển thể Solidity riêng
├── web_hoc/                    # Trang minh họa học tập, có engine JavaScript riêng
├── README.md                   # Hướng dẫn chạy và đọc chương trình
├── TAI_LIEU_KY_THUAT.md         # Tài liệu kỹ thuật bổ sung
├── baocao_hoan_chinh.docx       # Báo cáo đã cập nhật các danh mục và nguồn
├── GHI_CHU_CAI_THIEN_BAO_CAO.md # Các điểm cần nắm khi bảo vệ
└── .report_review/             # Tập lệnh và bằng chứng kiểm chứng đi kèm báo cáo
```

Phần 2–15 dùng tên API tiếng Việt để khớp CLI; phần 1.4 giúp tra sang phiên bản tiếng Anh. Solidity và trang web là các bản triển khai riêng, chưa nằm trong phạm vi kiểm chứng Python bên dưới. `__pycache__/` là cache do Python tạo.

### 1.2. Chuẩn bị môi trường

Môi trường đã kiểm chứng tài liệu: **Python 3.11.9**, **ecdsa 0.18.0**. Hai file dùng thêm các thư viện có sẵn trong Python: `hashlib`, `json`, `decimal`, `argparse`, `sys`.

Nếu vừa tải repository về, chạy trong PowerShell:

```powershell
git clone https://github.com/vWnTai/blockchain_aml.git
cd blockchain_aml
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ecdsa==0.18.0
.\.venv\Scripts\python.exe aml_observatory.py --demo
```

Các lệnh tiếp theo dùng `python` để ngắn gọn. Nếu dùng môi trường ảo nhưng chưa kích hoạt, thay `python` bằng `.\.venv\Scripts\python.exe` như trên.

### 1.3. Các cách chạy chính

| Lệnh | Hành vi |
|---|---|
| `python aml_observatory.py` | Tạo dữ liệu mẫu, in tổng quan, mở menu tương tác. |
| `python aml_observatory.py --demo` | Tạo dữ liệu mẫu, in toàn bộ báo cáo và kiểm tra chuỗi, rồi kết thúc. |
| `python aml_observatory.py --trong` | Chỉ tạo genesis block, sau đó mở menu để bạn tự thao tác. |
| `python aml_core.py` | Chạy ví dụ ngắn Alice → Bob → Carol → Alice trong file lõi. |
| `python aml_core_en.py` | Chạy ví dụ ba ví bằng phiên bản API tiếng Anh: điểm 0, 35, 70 và 1 SAR. |
| `python test_aml.py` | Chạy 17 bài kiểm thử độc lập cho `aml_core.py`; không cần cài pytest. |

Có thể dùng `python aml_observatory.py --trong --demo` để in hệ thống rỗng rồi thoát. `python aml_observatory.py --help` hiển thị trợ giúp tham số.

Khi chạy demo đầy đủ, các số liệu ổn định phải là:

```text
Thời gian mô phỏng: 1950s
Ví: 17 | Block: 12 | Giao dịch chuyển tiền: 15 | Báo cáo SAR: 3
Cảnh báo từ 30 điểm: 9 | Rủi ro cao: 3
Tổng coin đang lưu: 18100.00
Kiểm tra blockchain: HỢP LỆ
```

Khóa được sinh mới mỗi lần chạy nên chữ ký, hash và nonce của những block phụ thuộc khóa có thể khác nhau. Số lượng ví, số tiền, thời gian và điểm trong demo vẫn đối chiếu được.

### 1.4. Đối chiếu API tiếng Việt và tiếng Anh

CLI hiện import `aml_core.py`, không tự chuyển sang `aml_core_en.py`. Hai mô-đun cùng có lớp `AMLCore`, nhưng tên tham số, trường giao dịch và mã lý do khác nhau; cần dùng đúng API của mô-đun đã import.

| Nghiệp vụ | `aml_core.py` | `aml_core_en.py` |
|---|---|---|
| Khởi tạo với độ khó thấp | `AMLCore(do_kho=1)` | `AMLCore(difficulty=1)` |
| Tạo ví | `tao_vi(ten)` | `create_wallet(name)` |
| Cấp coin giả | `cap_coin(ten, gia_tri)` | `mint_coins(name, value)` |
| Chuyển tiền | `chuyen_tien(vi_gui, vi_nhan, gia_tri)` | `transfer(sender, receiver, value)` |
| Giữ giao dịch trong pool | `tu_dong_dao=False` | `auto_mine=False` |
| Đào pool | `dao_block()` | `mine_block()` |
| Phân tích AML | `phan_tich(tx)` | `analyze(tx)` |
| Tăng thời gian | `tang_thoi_gian(so_giay)` | `advance_time(seconds)` |
| Bật/tắt theo dõi | `doi_theo_doi(ten)` | `toggle_watchlist(name)` |
| Bật/tắt đóng băng | `doi_dong_bang(ten)` | `toggle_freeze(name)` |
| Lấy lịch sử chuyển tiền | `lay_giao_dich(gom_mempool=False)` | `get_transfers(include_mempool=False)` |
| Kiểm tra chuỗi | `kiem_tra_chuoi()` | `verify_chain()` |
| Xuất SAR JSON | `xuat_bao_cao_sar(duong_dan)` | `export_sar_reports(file_path)` |
| Số dư, chuỗi, SAR | `so_du`, `chuoi`, `bao_cao_sar` | `balances`, `chain`, `sar_reports` |

| Dữ liệu | Phiên bản tiếng Việt | Phiên bản tiếng Anh |
|---|---|---|
| Khóa chỉ loại giao dịch | `loai` | `type` |
| Tạo ví / cấp coin / chuyển tiền | `TAO_VI`, `CAP_COIN`, `CHUYEN_TIEN` | `CREATE_WALLET`, `MINT`, `TRANSFER` |
| Tên ví trong giao dịch tạo ví | `vi` | `wallet` |
| Kết quả đánh giá | `diem`, `muc`, `ly_do` | `score`, `risk_level`, `reasons` |
| Mỗi lý do trả về | `(ma, diem, giai_doan, mo_ta)` | `(code, points, stage, description)` |

Ví dụ tối thiểu dùng phiên bản tiếng Anh:

```python
from aml_core_en import AMLCore

system = AMLCore(difficulty=1)
for name in ("Alice", "Bob", "Carol"):
    system.create_wallet(name, auto_mine=False)
system.mint_coins("Alice", "2000", auto_mine=False)
system.mine_block()

scores = []
for sender, receiver, amount in (
    ("Alice", "Bob", "100"),
    ("Bob", "Carol", "90"),
    ("Carol", "Alice", "80"),
):
    tx = system.transfer(sender, receiver, amount)
    scores.append(system.analyze(tx)["score"])

assert scores == [0, 35, 70]
assert len(system.sar_reports) == 1
assert system.verify_chain()[0]
print(scores)  # [0, 35, 70]
```

<a id="khai-niem"></a>

## 2. Các khái niệm, hiểu bằng ví dụ đời thường

Hãy tưởng tượng chương trình là một cuốn sổ chuyển tiền có thêm bộ phận kiểm tra dấu hiệu bất thường.

| Khái niệm | Hiểu đơn giản | Trong code |
|---|---|---|
| Ví | Một tài khoản có tên, số dư và cặp khóa | Tên như `Alice`, tra trong các dictionary |
| Private key — khóa bí mật | Công cụ tạo chữ ký của chủ ví | `khoa_bi_mat[ten]` |
| Public key — khóa công khai | Công cụ kiểm tra chữ ký | `khoa_cong_khai[ten]` và giao dịch `TAO_VI` |
| Giao dịch — transaction, viết tắt `tx` | Một bản ghi sự kiện: tạo ví, cấp coin, chuyển tiền… | Một `dict` Python |
| Mempool | Khay chứa hồ sơ đang chờ đóng vào sổ | `self.mempool` |
| Block | Một nhóm giao dịch đã được đóng gói | Một `dict` có `transactions`, `hash`… |
| Blockchain | Danh sách block, mỗi block liên kết block trước | `self.chuoi` |
| Hash — mã băm | Dấu vân tay được tính từ dữ liệu | Chuỗi SHA-256 dài 64 ký tự hex |
| Merkle Root | Dấu vân tay tổng hợp của các giao dịch trong block | `block["merkle_root"]` |
| Nonce | Con số thử đi thử lại khi đào | `block["nonce"]` |
| Proof-of-Work — PoW | Thử nonce để hash có tiền tố yêu cầu | Mặc định hash bắt đầu bằng `000` |
| AML — Anti-Money Laundering | Phân tích dấu hiệu giao dịch đáng ngờ | `phan_tich(tx)` |
| SAR — Suspicious Activity Report | Hồ sơ lưu một giao dịch bị đánh giá rủi ro cao | Một phần tử của `bao_cao_sar` |
| Genesis | Block mở đầu, có index bằng 0 | `_tao_genesis()` |

**Ba câu hỏi khác nhau mà chương trình trả lời:**

1. **Có được tạo lệnh chuyển không?** Kiểm tra ví tồn tại, cả ví gửi lẫn ví nhận không bị đóng băng, số tiền hợp lệ và đủ số dư dự kiến.
2. **Lịch sử có nhất quán không?** Kiểm tra liên kết hash, Merkle Root, PoW, chữ ký và phát lại số dư.
3. **Hành vi có đáng chú ý không?** Chấm điểm bằng các quy tắc AML.

Một giao dịch có chữ ký hợp lệ vẫn có thể bị chấm rủi ro cao. Ngược lại, điểm AML bằng 0 không thay thế việc kiểm tra chữ ký hay số dư.

### 2.1. Phát hiện giao dịch bất thường là gì?

Phát hiện bất thường tìm những quan sát hoặc mẫu hành vi khác với cơ sở so sánh đã chọn. Trong đề tài, cơ sở này là các luật và ngưỡng đặt sẵn; chương trình chưa học hồ sơ giao dịch bình thường cho từng ví.

| Dạng bất thường | Cách hiểu | Liên hệ với mô hình |
|---|---|---|
| Đơn lẻ | Một quan sát khác biệt khi xét riêng | Giá trị chuyển lớn; luật `GIA_TRI_LON` chỉ dùng ngưỡng chung 1000 coin, chưa so với lịch sử cá nhân. |
| Theo ngữ cảnh | Cần bối cảnh để hiểu ý nghĩa của một giao dịch | Chuyển 80 coin sau khi vừa nhận 90 coin; `CHUYEN_TIEP_NHANH` xét dòng tiền vào gần đây. |
| Tập thể | Nhiều giao dịch liên quan tạo thành mẫu đáng chú ý | Chia nhỏ 3 khoản 400 coin hoặc một chuỗi chuyển tiền khép vòng. |

Cách phân loại tham khảo [Chandola, Banerjee và Kumar (2009), mục 2.2](https://arindam.cs.illinois.edu/papers/09/anomaly.pdf); các ví dụ trong bảng được liên hệ với code của đề tài.

Các hướng tiếp cận gồm luật cố định, mô hình thống kê và học máy. Học có giám sát dùng dữ liệu có nhãn; phát hiện ngoại lệ không giám sát tìm các quan sát khác biệt trong dữ liệu chưa có nhãn; phát hiện tính mới xây dựng mô hình từ dữ liệu bình thường rồi đánh giá quan sát mới. Tham khảo [phân biệt outlier detection và novelty detection](https://scikit-learn.org/stable/modules/outlier_detection.html). Hai lõi Python hiện dùng **luật cố định kết hợp truy vết đồ thị**, không huấn luyện mô hình học máy.

Một giao dịch bất thường chưa phải bằng chứng rửa tiền. Cần xem bối cảnh, nhiều dấu hiệu và kết quả thẩm định; [FINTRAC](https://fintrac-canafe.canada.ca/guidance-directives/transaction-operation/indicators-indicateurs/vc_mltf-eng) cũng phân biệt dấu hiệu cảnh báo với việc xác lập nghi vấn. Điểm cao trong mô phỏng chỉ kích hoạt SAR nội bộ.

### 2.2. Một ít Python cần biết

```python
tx = {"from": "Alice", "to": "Bob", "amount": "25.00"}
tx["from"]                 # Lấy giá trị theo khóa: "Alice"
ds = [tx]                  # list: danh sách có thứ tự
theo_doi = {"Alice"}        # set: tập hợp không có phần tử trùng
"Alice" in theo_doi         # True: kiểm tra thành viên
```

- `class AMLCore` mô tả một hệ thống; `AMLCore()` tạo một hệ thống cụ thể.
- `self` là chính hệ thống đang được thao tác. `self.so_du` thuộc hệ thống đó.
- `return` trả kết quả cho nơi gọi hàm; `print` chỉ in ra màn hình.
- `raise ValueError(...)` báo đầu vào không hợp lệ; giao diện bắt lỗi và in thông báo.
- Tiền tố `_` trong `_ap_dung_tx` là quy ước hàm nội bộ; Python không tự cấm gọi nó.
- `tu_dong_dao=True` là giá trị mặc định: bỏ qua tham số này thì giao dịch được đào ngay.

<a id="kien-truc"></a>

## 3. Kiến trúc hai file và điểm bắt đầu chương trình

### 3.1. Phân chia trách nhiệm

**`aml_core.py`** giữ trạng thái và thực hiện nghiệp vụ. File này không yêu cầu người dùng nhập bằng `input()`; vì vậy có thể import vào chương trình khác.

**`aml_observatory.py`** tạo dữ liệu mẫu, nhận lựa chọn, gọi lõi và trình bày kết quả. Ngoài định dạng đầu ra, nó còn điều phối truy vết bằng `tim_duong_di` và gọi lại `phan_tich` khi in báo cáo. Quy tắc chấm điểm vẫn nằm trong lõi.

```mermaid
flowchart TD
    START["Chạy aml_observatory.py"] --> MAIN["main(): đọc tham số"]
    MAIN --> EMPTY{"Có --trong?"}
    EMPTY -->|Có| NEW["AMLCore(): chỉ genesis"]
    EMPTY -->|Không| SAMPLE["tao_du_lieu_mau(): 7 kịch bản"]
    NEW --> SUMMARY["in_tong_quan()"]
    SAMPLE --> SUMMARY
    SUMMARY --> DEMO{"Có --demo?"}
    DEMO -->|Có| REPORT["In block, số dư, giao dịch,<br/>SAR, truy vết, quy tắc, kiểm tra"]
    REPORT --> STOP["Kết thúc"]
    DEMO -->|Không| MENU["chay_menu()"]
    MENU --> ACTION["Nhận lựa chọn và gọi lõi"]
    ACTION --> MENU
    MENU -->|Chọn 0| STOP
    style MAIN fill:#dbeafe,stroke:#2563eb
    style SAMPLE fill:#dcfce7,stroke:#16a34a
    style MENU fill:#ede9fe,stroke:#7c3aed
    style REPORT fill:#ffedd5,stroke:#ea580c
```

### 3.2. Ý nghĩa của `if __name__ == "__main__"`

Cuối cả hai file đều có điều kiện này:

```python
if __name__ == "__main__":
    ...
```

Khi chạy `python aml_core.py`, Python thực hiện ví dụ cuối file. Khi `aml_observatory.py` dùng `from aml_core import AMLCore, tim_duong_di`, Python nạp định nghĩa nhưng không chạy ví dụ đó. Nhờ vậy hai chương trình không vô tình in chồng kết quả.

<a id="du-lieu"></a>

## 4. Bản đồ dữ liệu: chương trình nhớ những gì?

### 4.1. Các thuộc tính trong `AMLCore.__init__`

| Thuộc tính | Kiểu và giá trị ban đầu | Vai trò và thời điểm thay đổi |
|---|---|---|
| `do_kho` | `int`, mặc định `3` | Số ký tự `0` đầu hash cần đạt; đầu vào cho phép `0..5`, loại `bool`. |
| `so_du` | `dict`, `{}` | Số dư đã xác nhận; chỉ thay đổi khi áp dụng giao dịch đã đào. |
| `khoa_cong_khai` | `dict`, `{}` | Khóa công khai của ví đã xác nhận. |
| `khoa_bi_mat` | `dict`, `{}` | Đối tượng khóa bí mật được lưu ngay khi gọi `tao_vi`. |
| `chuoi` | `list`, `[]` | Danh sách block; constructor lập tức thêm genesis. |
| `mempool` | `list`, `[]` | Các giao dịch chờ, giữ thứ tự thêm vào. |
| `vi_theo_doi` | `set`, rỗng | Danh sách ví được gắn cờ thủ công. |
| `vi_dong_bang` | `set`, rỗng | Danh sách ví bị chặn tham gia lệnh chuyển tiền mới ở cả chiều gửi và nhận. |
| `bao_cao_sar` | `list`, `[]` | Các báo cáo tự sinh lúc áp dụng giao dịch có điểm từ 60. |
| `thoi_gian` | `int`, `0` | Đồng hồ mô phỏng, đơn vị giây. |
| `_tx_counter` | `int`, `0` | Cấp mã giao dịch tăng dần, bắt đầu từ 1 sau genesis. |

Mỗi đối tượng `AMLCore()` có trạng thái riêng. Không có cơ sở dữ liệu hay kết nối node khác trong hai file này.

### 4.2. Bốn loại giao dịch

| `loai` | Nội dung chính | Ký ECDSA? | Phân tích AML? |
|---|---|---|---|
| `GENESIS` | `tx_id=0`, `time=0`, loại sự kiện | Không | Không |
| `TAO_VI` | Tên ví `vi`, `public_key` | Không | Không |
| `CAP_COIN` | Ví nhận `to`, số tiền `amount` | Không | Không |
| `CHUYEN_TIEN` | `from`, `to`, `amount`, `signature` | Có | Có |

Ví dụ một giao dịch chuyển tiền; phần chữ ký chỉ là chỗ giữ chỗ minh họa:

```json
{
  "tx_id": 25,
  "time": 10,
  "loai": "CHUYEN_TIEN",
  "from": "Alice",
  "to": "Bob",
  "amount": "25.00",
  "signature": "<chu-ky-hex-thuc-te>"
}
```

`tx_id` đếm tất cả loại giao dịch, không chỉ chuyển tiền. Vì vậy demo có 15 lần chuyển tiền nhưng mã chuyển đầu tiên là 25.

### 4.3. Cấu trúc một block

```python
{
    "index": 2,                       # Vị trí trong chuỗi
    "time": 20,                       # Thời điểm đào theo đồng hồ mô phỏng
    "prev_hash": "<hash-block-1>",    # Liên kết block trước
    "merkle_root": "<64-ky-tu-hex>",  # Đại diện danh sách giao dịch
    "nonce": 123,                     # Ví dụ minh họa, không phải kết quả cố định
    "transactions": [tx_25, tx_26],   # Các giao dịch theo thứ tự
    "hash": "000<phan-con-lai>"       # Hash header đạt PoW
}
```

`time` của block có thể khác `time` của giao dịch. Trong block #2 của demo, giao dịch xảy ra ở giây 10 và 20; block được đào ở giây 20.

```mermaid
flowchart LR
    G["Block #0 · Genesis<br/>prev_hash = 0<br/>hash = H0"]
    B1["Block #1 · Khởi tạo ví<br/>prev_hash = H0<br/>hash = H1"]
    B2["Block #2 · Chuyển tiền<br/>prev_hash = H1<br/>hash = H2"]
    G -->|"H0 được ghi vào block sau"| B1
    B1 -->|"H1 được ghi vào block sau"| B2
    style G fill:#dbeafe,stroke:#2563eb
    style B1 fill:#dcfce7,stroke:#16a34a
    style B2 fill:#ede9fe,stroke:#7c3aed
```

Mũi tên minh họa quá trình xây chuỗi; trường `prev_hash` trong mỗi block chứa hash của block đứng trước nó.

### 4.4. Tiền dùng `Decimal`, còn JSON lưu chuỗi

```python
Decimal("0.10") + Decimal("0.20") == Decimal("0.30")
```

`Decimal` biểu diễn số thập phân phù hợp với các phép cộng trừ tiền trong mô phỏng. `getcontext().prec = 40` đặt độ chính xác tính toán là 40 chữ số có nghĩa; `DON_VI = Decimal("0.01")` quy định bước tiền 0,01 coin.

`doc_so_tien` chuyển đầu vào qua `Decimal(str(gia_tri))`, kiểm tra rồi chuẩn hóa về hai chữ số thập phân:

| Đầu vào | Kết quả |
|---|---|
| `"25"`, `"25.5"`, `"25.50"` | `25.00`, `25.50`, `25.50` |
| `"1.230"` | Chấp nhận thành `1.23`, vì phần 0 cuối không làm đổi giá trị. |
| `"0"`, `"-5"` | Từ chối: số tiền phải dương. |
| `"1.001"` | Từ chối: giá trị không biểu diễn đúng bằng bước 0,01. |
| `"NaN"`, `"Infinity"` | Từ chối: phải là số hữu hạn. |
| `"1,50"`, `"abc"` | Từ chối: không đọc được theo định dạng số sử dụng. |
| `"1000000000000.01"` | Từ chối: vượt giới hạn mỗi lần nhập tiền. |

`GIOI_HAN_TIEN = 1000000000000` là trần mỗi khoản tiền đưa qua hàm này, không phải trần tổng số dư của ví. Truyền chuỗi như `"0.30"` giúp tránh mang sai số từ phép tính `float` bên ngoài vào đầu vào.

Trong giao dịch, tiền được lưu bằng `str(so_tien)`, ví dụ `"25.00"`. Trong bảng số dư, tiền vẫn là `Decimal`. Cách này giúp JSON xử lý được dữ liệu và giữ cách biểu diễn tiền ổn định để băm, ký.

### 4.5. Đồng hồ mô phỏng

- Tạo ví, cấp coin và đào block không tự cộng thời gian.
- Mỗi lệnh `chuyen_tien` vượt qua kiểm tra đầu vào cộng **10 giây**, kể cả khi chưa đào.
- `tang_thoi_gian(n)` cộng thêm số giây nguyên không âm; không chấp nhận `bool`.
- Không có `sleep`, thời gian thực hay lịch tự động trong cơ chế này.

Vì vậy đứng chờ ngoài đời một phút không làm cửa sổ AML dịch chuyển. Muốn dịch chuyển phải tạo giao dịch tiếp hoặc gọi `tang_thoi_gian`.

<a id="vong-doi"></a>

## 5. Theo sát vòng đời một giao dịch

### 5.1. Nhìn toàn bộ luồng trước

```mermaid
sequenceDiagram
    actor User as Người dùng
    participant CLI as aml_observatory.py
    participant Core as AMLCore
    participant Pool as mempool
    participant Chain as chuoi
    participant AML as phan_tich
    User->>CLI: Nhập Alice, Bob, 25
    CLI->>Core: chuyen_tien(Alice, Bob, 25)
    Core->>Core: Tính số dư dự kiến và kiểm tra
    Core->>Core: Cộng 10 giây, cấp tx_id, ký ECDSA
    Core->>Pool: Thêm giao dịch đã ký
    alt tu_dong_dao=True
        Core->>Pool: Sao chép toàn bộ giao dịch chờ, rồi xóa pool
        Core->>Chain: Tính Merkle, tìm nonce, thêm block
        loop Từng giao dịch theo thứ tự
            Core->>Core: Áp dụng thay đổi số dư
            Core->>AML: Phân tích giao dịch chuyển tiền
            AML-->>Core: Điểm, mức, lý do
            opt Điểm từ 60
                Core->>Core: Thêm báo cáo SAR
            end
        end
    else tu_dong_dao=False
        Note right of Core: Giữ tx trong pool, chờ lệnh đào sau
    end
    Core-->>CLI: Trả giao dịch
    CLI-->>User: In thông tin tương ứng
```

### 5.2. Bước 1 — Kiểm tra bằng trạng thái dự kiến

`chuyen_tien` gọi `_trang_thai_du_kien()`. Hàm này sao chép `so_du` rồi lần lượt giả lập tất cả giao dịch trong mempool.

Ví dụ Alice có 100 coin đã xác nhận:

| Thao tác | `so_du` đã xác nhận | Số dư dự kiến |
|---|---|---|
| Ban đầu | Alice 100, Bob 0 | Alice 100, Bob 0 |
| Xếp Alice → Bob 70 vào mempool | Alice 100, Bob 0 | Alice 30, Bob 70 |
| Thử Alice → Bob thêm 50 | Vẫn Alice 100, Bob 0 | Bị từ chối vì Alice chỉ còn 30 dự kiến. |
| Đào block | Alice 30, Bob 70 | Alice 30, Bob 70 |

Nếu chỉ nhìn số dư đã xác nhận, lệnh thứ hai có thể tưởng Alice vẫn đủ 100. Tính số dư dự kiến giúp tránh chi vượt tiền đang có trong luồng giao dịch chờ do các API cung cấp.

Nó cũng cho phép tạo ví → cấp coin → chuyển tiền trong cùng một mempool, miễn thứ tự hợp lý. Một ví có thể dùng khoản nhận đang chờ để tạo giao dịch tiếp theo trong cùng block.

### 5.3. Bước 2 — Xác nhận điều kiện tạo lệnh

Theo thứ tự trong `chuyen_tien`:

1. Ví gửi tồn tại trong trạng thái dự kiến.
2. Ví nhận tồn tại trong trạng thái dự kiến.
3. Hai tên ví khác nhau.
4. Ví gửi không nằm trong `vi_dong_bang`.
5. Ví nhận không nằm trong `vi_dong_bang`.
6. Số tiền đi qua `doc_so_tien` thành công.
7. Số dư dự kiến của ví gửi đủ để trả.

Trong các trường hợp bị từ chối tại đây, chưa cộng 10 giây, chưa cấp mã và chưa thêm giao dịch.

### 5.4. Bước 3 — Tạo, ký và xếp hàng

Sau kiểm tra, chương trình tăng thời gian, lấy mã mới, tạo dictionary giao dịch và ký bằng `khoa_bi_mat[vi_gui]`. Chữ ký được thêm vào trường `signature`, rồi giao dịch được đưa vào mempool.

**Chưa đào thì chưa đổi `so_du`, chưa có SAR cho giao dịch đó.** Phần đánh giá tự động nằm trong bước áp dụng giao dịch sau đào.

### 5.5. Bước 4 — Đào toàn bộ mempool

`dao_block()` thực hiện:

```python
cac_tx = list(self.mempool)
self.mempool.clear()
block = self._dao_va_them_block(cac_tx)
for tx in cac_tx:
    self._ap_dung_tx(tx, block["index"])
```

Ba chi tiết cần nhớ:

- **Đào toàn bộ giao dịch đang chờ.** Một lệnh có `tu_dong_dao=True` cũng đào các giao dịch đã chờ từ trước.
- Block được thêm vào chuỗi trước khi `_ap_dung_tx` chạy. Vì vậy AML có thể đọc những giao dịch trước đó trong cùng block.
- `list(...)` chỉ sao chép danh sách, không sao chép sâu từng dictionary giao dịch. Không nên sửa trực tiếp đối tượng `tx` đã được trả về.

### 5.6. Bước 5 — Cập nhật số dư và lập SAR

Với `CHUYEN_TIEN`, `_ap_dung_tx` trừ ví gửi, cộng ví nhận, sau đó gọi `phan_tich(tx)`. Nếu điểm từ 60 trở lên, nó lưu một báo cáo.

**Điểm cao không hủy lệnh và không tự đóng băng ví.** Giao dịch lúc này đã được đưa vào block và cập nhật số dư. Đóng băng là thao tác riêng trong menu 7.

<a id="mat-ma"></a>

## 6. Các cơ chế mật mã: mỗi cơ chế bảo vệ phần nào?

| Cơ chế | Dữ liệu liên quan | Mục đích trong chương trình |
|---|---|---|
| ECDSA | Nội dung giao dịch chuyển tiền, trừ `signature` | Xác minh giao dịch phù hợp với chữ ký của khóa gửi. |
| Merkle Tree | Toàn bộ dictionary của từng giao dịch, có cả chữ ký | Phát hiện danh sách giao dịch bị thay đổi so với root đã lưu. |
| Hash header và `prev_hash` | Header của block và liên kết trước đó | Kiểm tra header và liên kết chuỗi. |
| PoW | Hash header, thay đổi bằng nonce | Kiểm tra block đạt tiền tố độ khó. |
| Phát lại số dư | Các giao dịch theo thứ tự | Kiểm tra lịch sử và bảng số dư hiện tại khớp nhau. |

### 6.1. Chuẩn hóa JSON trước khi băm hoặc ký

Hàm `chuan_hoa_json`:

```python
json.dumps(
    doi_tuong,
    sort_keys=True,
    ensure_ascii=False,
    separators=(",", ":"),
).encode("utf-8")
```

- `sort_keys=True`: sắp khóa dictionary để hai dictionary cùng nội dung nhưng khác thứ tự chèn khóa vẫn được biểu diễn giống nhau.
- `ensure_ascii=False`: giữ ký tự Unicode trong văn bản JSON.
- `separators=(",", ":")`: bỏ khoảng trắng ngăn cách không cần thiết.
- `.encode("utf-8")`: đổi văn bản thành byte để hàm mật mã xử lý.

Ví dụ `{"b": 2, "a": 1}` và `{"a": 1, "b": 2}` đều trở thành các byte của `{"a":1,"b":2}`. Thứ tự phần tử trong **list** vẫn được giữ; đổi thứ tự giao dịch có thể đổi Merkle Root.

`sha256_hex` nhận byte và trả `hashlib.sha256(...).hexdigest()`: 64 ký tự hex. Băm không phải mã hóa có thể giải ngược để lấy nội dung ban đầu.

### 6.2. Chữ ký ECDSA

Khi tạo ví, `SigningKey.generate(curve=SECP256k1)` sinh khóa bí mật. Từ nó lấy khóa công khai qua `get_verifying_key()`, chuyển thành hex và ghi vào giao dịch tạo ví.

```mermaid
flowchart LR
    TX["Nội dung tx<br/>bỏ signature"] --> JSON["JSON chuẩn hóa<br/>byte UTF-8"]
    SK["🔐 Khóa bí mật ví gửi"] --> SIGN["sign_deterministic<br/>ECDSA + SHA-256"]
    JSON --> SIGN
    SIGN --> SIG["signature dạng hex"]
    JSON --> VERIFY["verify"]
    SIG --> VERIFY
    PK["🔓 Khóa công khai ví gửi"] --> VERIFY
    VERIFY --> RESULT["Đúng hoặc sai"]
    style SK fill:#fee2e2,stroke:#dc2626
    style PK fill:#dbeafe,stroke:#2563eb
    style SIGN fill:#ede9fe,stroke:#7c3aed
    style RESULT fill:#dcfce7,stroke:#16a34a
```

`noi_dung_ky_tx(tx)` lấy mọi trường trừ `signature`. Nếu đưa chính chữ ký vào nội dung ký thì thêm chữ ký xong nội dung lại thay đổi; vì thế phải loại trường này.

`ky_giao_dich` dùng `sign_deterministic(..., hashfunc=hashlib.sha256)`. Với cùng khóa và cùng nội dung, phương thức ký này cho kết quả tất định. Việc sinh khóa ví ban đầu vẫn là ngẫu nhiên.

`xac_minh_chu_ky` đọc public key và chữ ký từ hex, dựng `VerifyingKey`, gọi `verify`. Thiếu chữ ký/khóa hoặc gặp các lỗi `ValueError`, `BadSignatureError` thì trả `False`.

Sửa `amount`, `to`, `from`, `time` hay `tx_id` sau ký sẽ làm nội dung cần xác minh thay đổi. Chữ ký cũ không còn phù hợp.

**Vị trí xác minh trong thiết kế hiện tại:** `chuyen_tien` tự ký bằng khóa lưu trong hệ thống; `dao_block` không gọi lại `xac_minh_chu_ky` trước khi thêm block. Việc kiểm tra chữ ký lịch sử nằm trong `kiem_tra_chuoi()`. Đây chưa phải cơ chế nhận và kiểm duyệt giao dịch từ các máy khách bên ngoài.

### 6.3. Merkle Tree: gom nhiều dấu vân tay thành một

`tinh_merkle_root(cac_tx)` bắt đầu bằng hash JSON của từng giao dịch, rồi ghép từng cặp hash để băm tiếp. Nếu một tầng có số phần tử lẻ, hash cuối được nhân đôi.

Ví dụ block có ba giao dịch:

```mermaid
flowchart BT
    T1["TX1"] --> H1["H1 = SHA256 JSON TX1"]
    T2["TX2"] --> H2["H2 = SHA256 JSON TX2"]
    T3["TX3"] --> H3["H3 = SHA256 JSON TX3"]
    T3 -. "Dùng lại H3 vì tầng có 3 hash" .-> H3B["H3 bản sao"]
    H1 --> H12["H12 = SHA256 H1 nối H2"]
    H2 --> H12
    H3 --> H33["H33 = SHA256 H3 nối H3"]
    H3B --> H33
    H12 --> ROOT["🌳 Merkle Root<br/>SHA256 H12 nối H33"]
    H33 --> ROOT
    classDef leaf fill:#dbeafe,stroke:#2563eb,color:#172554;
    classDef branch fill:#ede9fe,stroke:#7c3aed,color:#2e1065;
    classDef root fill:#dcfce7,stroke:#16a34a,color:#14532d;
    class T1,T2,T3,H1,H2,H3,H3B leaf;
    class H12,H33 branch;
    class ROOT root;
```

Đọc đúng theo code:

1. Lá là `SHA256(chuan_hoa_json(tx))`, bao gồm cả chữ ký nếu giao dịch có chữ ký.
2. Nút cha là SHA-256 của **hai chuỗi hex nối nhau, rồi encode UTF-8**. Không ghép trực tiếp hai digest nhị phân.
3. Một giao dịch duy nhất: root chính là hash lá đó.
4. Danh sách rỗng: trả `SHA256(b"")`. Tuy nhiên `dao_block` không cho đào mempool rỗng và bộ kiểm tra không chấp nhận block rỗng.

Đổi một số tiền trong giao dịch → hash lá thay đổi → tính lại root không khớp root đã lưu. Bộ kiểm tra phát hiện tại bước này trước khi đến kiểm tra chữ ký.

Hàm chỉ tính root; chương trình chưa cung cấp Merkle proof để chứng minh một giao dịch thuộc block bằng một nhánh cây.

### 6.4. Hash của block

`tinh_hash_block` lấy đúng năm trường:

```python
header = {
    "index": block["index"],
    "time": block["time"],
    "prev_hash": block["prev_hash"],
    "merkle_root": block["merkle_root"],
    "nonce": block["nonce"],
}
```

Sau đó chuẩn hóa JSON và SHA-256. Trường `hash` không nằm trong dữ liệu băm để tránh tự tham chiếu. `transactions` không được băm trực tiếp ở đây mà được ràng buộc qua `merkle_root`.

### 6.5. Proof-of-Work: tại sao phải tăng nonce?

```mermaid
flowchart TD
    S["Lập header, nonce = 0"] --> H["Tính SHA-256 của header"]
    H --> Q{"Hash bắt đầu bằng<br/>đủ số 0?"}
    Q -->|Chưa| N["nonce += 1"]
    N --> H
    Q -->|Đạt| SAVE["Lưu hash và thêm block vào chuỗi"]
    style S fill:#dbeafe,stroke:#2563eb
    style N fill:#ffedd5,stroke:#ea580c
    style SAVE fill:#dcfce7,stroke:#16a34a
```

`muc_tieu = "0" * self.do_kho`. Mặc định `do_kho=3`, nên một hash hợp lệ có dạng `000a...`. Điều kiện tính theo **ký tự hex**, không phải ba bit 0.

Nếu xem các hash thử có phân bố đều, xác suất đạt mỗi lần khoảng `1 / 16**do_kho`; số lần thử kỳ vọng khoảng `16**do_kho`. Độ khó 3 tương ứng khoảng 4096 lần thử trung bình, không bảo đảm lần chạy nào cũng đúng 4096.

Nonce bắt đầu từ 0 nên số lần thử thực tế bằng **`nonce + 1`**. Đo thời gian `_dao_va_them_block` hoặc `_mine_and_append_block` chỉ đo bước đóng gói và đào, không bao gồm toàn bộ chi phí ký, xác minh và phân tích AML.

Độ khó 0 tạo tiền tố rỗng `""`; mọi chuỗi đều bắt đầu bằng tiền tố rỗng nên nonce 0 được chấp nhận. Chế độ này tiện cho thực hành nhanh. Chương trình không có thưởng đào, phí giao dịch hay điều chỉnh độ khó tự động.

<a id="quy-tac"></a>

## 7. Tám quy tắc AML, giải thích đúng điều kiện trong code

### 7.1. Trước khi chấm: chọn đúng lịch sử

`phan_tich(tx)` chỉ nhận `CHUYEN_TIEN`. Nó tạo ba tập dữ liệu:

```python
tat_ca_truoc = [gd for _, gd in self.lay_giao_dich(False)
               if gd["tx_id"] < tx["tx_id"]]

gan_day = [gd for gd in tat_ca_truoc
           if 0 <= tx["time"] - gd["time"] <= 60]

cac_lan_gui = [gd for gd in gan_day if gd["from"] == tx["from"]] + [tx]
```

| Tập | Bao gồm | Dùng ở đâu? |
|---|---|---|
| `tat_ca_truoc` | Chuyển tiền đã lên chuỗi, có mã nhỏ hơn mã đang xét | Lan truyền rủi ro F1/F2. |
| `gan_day` | Phần lịch sử trên cách thời điểm tx từ 0 đến 60 giây, gồm hai biên | Nhận gần đây, tìm vòng tròn, chọn các lần gửi gần đây. |
| `cac_lan_gui` | Các lần gửi gần đây của cùng ví nguồn, cộng tx hiện tại | Chia nhỏ, phân tán, tần suất. |

Ví dụ đang xét tx ở giây 100: giao dịch giây 40 được tính, giây 39 bị loại. Đây là cửa sổ trượt theo thời điểm **giao dịch đang xét**, không phải theo đồng hồ hiện tại khi bạn mở báo cáo.

Khi phân tích sau đào, các tx trước trong cùng block cũng thuộc lịch sử đã xác nhận. Nếu tự gọi `phan_tich` cho một tx còn ở mempool, các tx chờ khác không được tính vào lịch sử của nó.

### 7.2. Bảng quy tắc

Thứ tự dưới đây khớp phần in quy tắc trong giao diện. Cột tiếng Anh giúp đối chiếu với `aml_core_en.py` và báo cáo.

| STT | Mã tiếng Việt | Mã tiếng Anh | Điều kiện chính xác | Điểm |
|---|---|---|---|---|
| 1 | `VI_THEO_DOI` | `WATCHLIST` | Ví gửi **hoặc** ví nhận nằm trong danh sách theo dõi hiện tại. | +60 |
| 2 | `LAN_TRUYEN_RUI_RO` | `TAINT_PROPAGATION` | Không có bên nào bị theo dõi trực tiếp; ví gửi có đường tiền lịch sử từ ví theo dõi dài 1 hoặc 2 bước. | F1 +40; F2 +20 |
| 3 | `GIA_TRI_LON` | `LARGE_AMOUNT` | Khoản hiện tại từ 1000 coin trở lên. | +30 |
| 4 | `CHIA_NHO` | `STRUCTURING` | Khoản hiện tại dưới 1000; có ít nhất 3 khoản gửi dưới 1000 và tổng các khoản nhỏ từ 1000, trong `cac_lan_gui`. | +35 |
| 5 | `PHAN_TAN` | `FAN_OUT` | Gửi đến ít nhất 3 ví nhận phân biệt trong `cac_lan_gui`. | +20 |
| 6 | `TAN_SUAT` | `HIGH_FREQUENCY` | Ít nhất 5 lần gửi trong `cac_lan_gui`. | +20 |
| 7 | `CHUYEN_TIEP_NHANH` | `PASS_THROUGH` | Tổng vừa nhận trong `gan_day` lớn hơn 0 và khoản gửi hiện tại ít nhất bằng 80% tổng đó. | +35 |
| 8 | `VONG_TRON` | `ROUND_TRIP` | Có đường theo thời gian từ ví nhận về ví gửi trong `gan_day`; tx hiện tại đóng vòng. | +35 |

`VI_THEO_DOI` và `LAN_TRUYEN_RUI_RO` nằm trong `if/else`, nên không cộng cùng nhau. F1 và F2 là hai mức của cùng một quy tắc. Các quy tắc khác cộng độc lập.

`GIAI_DOAN_RUA_TIEN` / `ML_STAGE_MAP` gắn nhãn giải thích cho từng mã: giá trị lớn và chia nhỏ được gắn Placement; taint, phân tán, tần suất, chuyển tiếp và vòng tròn được gắn Layering; theo dõi trực tiếp là “Định danh đối tượng”. Đây là ánh xạ của đề tài, không phải bảng phân loại tự động do FATF ban hành. Các luật có thể cùng phản ánh một chuỗi hành vi, nên điểm cộng không đồng nghĩa với các bằng chứng độc lập.

### 7.3. Tổng hợp điểm và hành động

```python
diem = min(100, sum(item[1] for item in ly_do))
muc = "CAO" if diem >= 60 else "TRUNG BINH" if diem >= 30 else "THAP"
```

```mermaid
flowchart LR
    RULE["Các quy tắc kích hoạt"] --> SUM["Cộng điểm<br/>chặn tối đa 100"]
    SUM --> LOW["🟢 0–29<br/>THAP"]
    SUM --> MID["🟠 30–59<br/>TRUNG BINH"]
    SUM --> HIGH["🔴 60–100<br/>CAO"]
    HIGH --> SAR["Khi áp dụng tx đã đào:<br/>lưu báo cáo SAR"]
    style LOW fill:#dcfce7,stroke:#16a34a
    style MID fill:#ffedd5,stroke:#ea580c
    style HIGH fill:#fee2e2,stroke:#dc2626
    style SAR fill:#ede9fe,stroke:#7c3aed
```

Giá trị trả về có dạng:

```python
{
    "diem": 75,
    "muc": "CAO",
    "ly_do": [
        ("CHIA_NHO", 35, "Placement", "..."),
        ("PHAN_TAN", 20, "Layering", "..."),
        ("TAN_SUAT", 20, "Layering", "..."),
    ],
}
```

Chỉ gọi `phan_tich(tx)` không tạo thêm SAR. Hàm này trả kết quả; `_ap_dung_tx` mới là nơi quyết định ghi báo cáo.

### 7.4. Ví dụ chia nhỏ: tại sao lần thứ ba chỉ có 55 điểm?

`ChiaNho` gửi 400 coin lần lượt cho `Nhan1` đến `Nhan5`, cách nhau 10 giây:

| Lần gửi | Tổng khoản nhỏ đã tính | Số ví nhận | Số lần gửi | Quy tắc kích hoạt | Điểm |
|---|---|---|---|---|---|
| 1 | 400 | 1 | 1 | Chưa có | 0 |
| 2 | 800 | 2 | 2 | Chưa có | 0 |
| 3 | 1200 | 3 | 3 | Chia nhỏ + phân tán | 35 + 20 = **55** |
| 4 | 1600 | 4 | 4 | Chia nhỏ + phân tán | **55** |
| 5 | 2000 | 5 | 5 | Chia nhỏ + phân tán + tần suất | 35 + 20 + 20 = **75** |

Do đó chỉ lần thứ năm trong chuỗi này sinh SAR. Chia nhỏ không bắt buộc nhiều ví nhận; gửi 3 khoản 400 cho cùng một ví vẫn có thể được +35 chia nhỏ, nhưng chưa có +20 phân tán.

```mermaid
flowchart LR
    A["ChiaNho"] -->|"400 · lần 1"| N1["Nhan1"]
    A -->|"400 · lần 2"| N2["Nhan2"]
    A -->|"400 · lần 3 · 55 điểm"| N3["Nhan3"]
    A -->|"400 · lần 4 · 55 điểm"| N4["Nhan4"]
    A -->|"400 · lần 5 · 75 điểm"| N5["Nhan5 → SAR"]
    style A fill:#ede9fe,stroke:#7c3aed
    style N3 fill:#ffedd5,stroke:#ea580c
    style N4 fill:#ffedd5,stroke:#ea580c
    style N5 fill:#fee2e2,stroke:#dc2626
```

### 7.5. Ví dụ chuyển tiếp nhanh: so với tổng nhận gần đây

```text
TienNguon --600--> TrungGian --570--> DichDen
```

`TrungGian` vừa nhận 600, ngưỡng 80% là `600 × 0.8 = 480`. Khoản 570 đạt điều kiện nên +35.

Điều kiện dùng **tổng tất cả khoản nhận gần đây**, không chỉ khoản nhận cuối. Nó so khoản gửi hiện tại với tổng nhận này, không cộng dồn các khoản gửi để kiểm tra tỷ lệ. Nó cũng không chứng minh khoản gửi sử dụng chính các coin vừa nhận.

### 7.6. Ví dụ vòng tròn: tại sao tổng là 70?

```mermaid
flowchart LR
    A["VongA"] -->|"300 · giây 1310"| B["VongB"]
    B -->|"280 · giây 1320"| C["VongC"]
    C -->|"250 · giây 1330<br/>+35 chuyển tiếp, +35 vòng"| A
    style A fill:#dbeafe,stroke:#2563eb
    style B fill:#ede9fe,stroke:#7c3aed
    style C fill:#fee2e2,stroke:#dc2626
```

Khi xét `VongC → VongA`, chương trình tìm đường cũ **từ ví nhận `VongA` đến ví gửi `VongC`**. Nó tìm thấy `VongA → VongB → VongC`; thêm giao dịch hiện tại là đủ khép vòng.

Đồng thời `VongC` vừa nhận 280 và gửi 250, lớn hơn `280 × 0.8 = 224`. Vì vậy điểm là `35 + 35 = 70`, tạo SAR.

### 7.7. Lan truyền rủi ro không bị giới hạn 60 giây

```mermaid
flowchart LR
    W["🔴 Ví theo dõi"] -->|"Lịch sử nhận trực tiếp"| F1["Ví A · F1"]
    F1 -->|"Lịch sử bước tiếp"| F2["Ví B · F2"]
    F2 -->|"Bước thứ ba"| F3["Ví C"]
    F1 -. "A gửi lệnh mới: +40" .-> O1["Bên nhận mới"]
    F2 -. "B gửi lệnh mới: +20" .-> O2["Bên nhận mới"]
    F3 -. "Chỉ riêng quan hệ 3 bước:<br/>không được điểm lan truyền" .-> O3["Bên nhận mới"]
    style W fill:#fee2e2,stroke:#dc2626
    style F1 fill:#ffedd5,stroke:#ea580c
    style F2 fill:#fef9c3,stroke:#ca8a04
    style F3 fill:#dbeafe,stroke:#2563eb
```

Quy tắc xem quan hệ lịch sử của **ví gửi** trong giao dịch đang xét. Nếu ví nhận từng nhận từ ví theo dõi nhưng ví gửi không có quan hệ đó, riêng điều này chưa kích hoạt quy tắc lan truyền.

Trong demo, `ViTheoDoi → DichDen` xảy ra ở giây 1340. `DichDen → Alice` xảy ra ở giây 1950, cách 610 giây nhưng vẫn +40 F1 vì hàm sử dụng `tat_ca_truoc`, không dùng `gan_day`.

### 7.8. SAR là bản ghi tại thời điểm áp dụng

Mỗi SAR chứa:

| Nhóm trường | Nội dung |
|---|---|
| Nhận diện | `sar_id`, `block_index`, `tx_id`, `time` |
| Giao dịch | `from`, `to`, `amount` |
| Đánh giá | `diem`, `muc`, `ly_do` gồm `ma`, `diem`, `giai_doan`, `mo_ta` |
| Xử lý | `trang_thai = "CHO_XU_LY"` |

`xuat_bao_cao_sar(duong_dan)` ghi **danh sách SAR hiện có** ra JSON UTF-8, thụt lề 2 khoảng trắng, rồi trả số báo cáo. Nó không xuất toàn bộ blockchain, không chấm lại tất cả giao dịch, không tự gửi báo cáo ra ngoài. Hai file chưa có chức năng cập nhật trạng thái xử lý SAR.

**Một khác biệt quan trọng:** màn hình giao dịch gọi lại `phan_tich` bằng danh sách theo dõi hiện tại; SAR giữ điểm và lý do lúc được lập. Nếu bật/tắt theo dõi sau này, điểm hiển thị của giao dịch cũ có thể đổi nhưng SAR cũ không tự viết lại, cũng không tự tạo bổ sung cho mọi giao dịch lịch sử.

<a id="do-thi"></a>

## 8. Truy vết dòng tiền và thuật toán đồ thị

### 8.1. Vì sao phải quan tâm thứ tự thời gian?

Đồ thị giao dịch có ví là nút, lần chuyển tiền là cạnh có hướng. Nhưng chỉ có cạnh nối đúng tên ví chưa đủ: phải đi theo đúng thứ tự giao dịch.

```mermaid
flowchart LR
    subgraph GOOD["✅ Có đường theo lịch sử"]
        A1["A"] -->|"Giây 10"| B1["B"]
        B1 -->|"Giây 20"| C1["C"]
    end
    subgraph BAD["⛔ Không suy ra được đường A đến C"]
        A2["A"] -->|"Giây 20"| B2["B"]
        B2 -->|"Giây 10, đã xảy ra trước"| C2["C"]
    end
    style GOOD fill:#f0fdf4,stroke:#16a34a
    style BAD fill:#fff1f2,stroke:#dc2626
```

Trường hợp bên phải: khi đọc giao dịch `B → C` ở giây 10, tiền chưa đi từ A tới B theo lịch sử đang duyệt. Không được quay lại dùng cạnh cũ sau khi đọc `A → B` ở giây 20.

### 8.2. `tim_duong_di`: quét một lần theo thứ tự

Hàm không sử dụng hàng đợi BFS. Nó duyệt danh sách được truyền vào theo thứ tự có sẵn:

```python
duong_da_biet = {vi_dau: []}
for tx in cac_giao_dich:
    nguon, dich = tx["from"], tx["to"]
    if nguon in duong_da_biet and dich not in duong_da_biet:
        duong_da_biet[dich] = duong_da_biet[nguon] + [tx]
        if dich == vi_cuoi:
            return duong_da_biet[dich]
return []
```

Giả sử cần tìm A → C, lịch sử là A → B rồi B → C:

| Sau khi đọc | `duong_da_biet` |
|---|---|
| Chưa đọc | `{A: []}` |
| A → B | Thêm `B: [A→B]` |
| B → C | Thêm `C: [A→B, B→C]`, trả đường này. |

Nó tìm đường đến đích ở lần tiếp cận đầu tiên trong luồng lịch sử đã sắp đúng, không bảo đảm đường ít cạnh nhất. Nó không tự sắp xếp theo `time`; nơi gọi phải cung cấp thứ tự đúng. Lịch sử được tạo bình thường qua lõi đáp ứng điều kiện này.

Mỗi ví chỉ ghi đường lần đầu, các giao dịch không giúp mở rộng đường sẽ bị bỏ qua. Không tìm thấy thì trả list rỗng `[]`.

### 8.3. `tim_khoang_cach_rui_ro`: lưu số bước và ví gốc

Hàm khởi tạo:

```python
khoang_cach = {vi: (0, vi) for vi in vi_theo_doi}
```

Sau đó với mỗi giao dịch theo thời gian:

1. Nếu nguồn đã có khoảng cách, thử tính `buoc_moi = buoc_nguon + 1`.
2. Chỉ nhận nếu không vượt `toi_da_buoc`, mặc định 2.
3. Ghi khoảng cách nếu ví đích chưa có hoặc đường mới ngắn hơn.
4. Giữ thêm tên ví theo dõi gốc để đưa vào lý do đánh giá.

Kết quả là `(1, "ViTheoDoi")`, `(2, "ViTheoDoi")`, hoặc `(None, None)` nếu không có quan hệ phù hợp. Nếu mục tiêu chính là ví theo dõi, hàm cũng trả `(None, None)` vì trường hợp theo dõi trực tiếp được xử lý riêng.

### 8.4. Truy vết chứng minh được điều gì?

`in_truy_vet` xác nhận hai ví đã tồn tại trên chuỗi, yêu cầu hai tên khác nhau, lấy các giao dịch chuyển tiền đã xác nhận rồi gọi `tim_duong_di`.

Một đường `A → B → C` cho biết có liên kết chuyển tiền theo lịch sử. Chương trình dùng mô hình số dư tài khoản, chưa gắn định danh cho từng đơn vị coin và chưa phân bổ nguồn tiền trộn lẫn. Vì thế đường này không chứng minh cùng một lượng coin cụ thể đã đi qua tất cả các chặng.

### 8.5. Chi phí xử lý khi dữ liệu lớn dần

Gọi `T` là số giao dịch chuyển tiền đã xác nhận, `M` là số giao dịch chờ:

- `_trang_thai_du_kien` sao chép bảng ví và quét mempool; chi phí tăng theo số ví và `M`.
- `phan_tich` quét lịch sử để lọc tập; các quy tắc sau đó tiếp tục quét các tập liên quan.
- `tim_khoang_cach_rui_ro` quét lịch sử một lần, cập nhật dictionary.
- `tim_duong_di` quét giao dịch nhưng còn **sao chép list đường đi** khi mở một ví mới. Trong chuỗi đường dài, tổng chi phí sao chép có thể bậc hai theo độ dài đường.
- `in_giao_dich` và `in_tong_quan` gọi lại phân tích cho nhiều tx. Riêng việc quét toàn lịch sử cho từng tx đã có thể tạo tổng chi phí bậc hai theo `T`; việc sao chép đường dài có thể làm phần truy vết tốn thêm.
- Tính Merkle Root cần số phép băm tuyến tính theo số tx của block; thời gian băm còn phụ thuộc kích thước dữ liệu. Đào PoW phụ thuộc số nonce phải thử.

Với bài mô phỏng nhỏ, cách viết này dễ theo dõi. Nếu mở rộng, có thể dùng chỉ mục theo ví/thời gian và lưu liên kết cha để dựng đường sau, thay vì sao chép toàn bộ đường ở mỗi bước.

<a id="toan-ven"></a>

## 9. Kiểm tra toàn vẹn và minh họa sửa lén

### 9.1. `kiem_tra_chuoi()` phát lại lịch sử

Hàm tạo hai dictionary rỗng `so_du_tinh_lai`, `khoa_tinh_lai`. Nó đọc chuỗi từ đầu, dựng lại ví, khóa công khai và số dư từ giao dịch, đồng thời kiểm tra các lớp liên kết.

```mermaid
flowchart TD
    S["Bắt đầu từ genesis<br/>bảng số dư và khóa rỗng"] --> A["Index đúng, prev_hash khớp"]
    A --> B["Tính lại Merkle Root"]
    B --> C["Tính lại hash header<br/>kiểm tra tiền tố PoW"]
    C --> D["Kiểm tra thời gian block<br/>block có giao dịch, tx_id tăng"]
    D --> E["Phát lại từng giao dịch<br/>tạo ví / cấp coin / chuyển tiền"]
    E --> F["Chuyển tiền: kiểm tra chữ ký,<br/>khác ví, đủ số dư rồi cộng trừ"]
    F --> NEXT{"Còn block?"}
    NEXT -->|Có| A
    NEXT -->|Không| END["So số dư tính lại với so_du<br/>kiểm tra đồng hồ hiện tại"]
    END --> OK["✅ Trả True và thông báo"]
    ERR["❌ Gặp lỗi: dừng tại lỗi đầu tiên<br/>trả False và lý do"]
    B -. "Nếu không khớp" .-> ERR
    F -. "Nếu không hợp lệ" .-> ERR
    style OK fill:#dcfce7,stroke:#16a34a
    style ERR fill:#fee2e2,stroke:#dc2626
    style S fill:#dbeafe,stroke:#2563eb
```

Các bước cụ thể theo thứ tự:

1. Chuỗi phải tồn tại; mỗi block có `index` đúng vị trí.
2. `prev_hash` bằng hash block trước; block đầu dùng chuỗi `"0"`.
3. Merkle Root lưu trong block bằng root tính lại từ giao dịch.
4. Hash lưu bằng hash header tính lại, đồng thời đạt độ khó hiện tại.
5. `time` của block là số nguyên không âm, không đi lùi so với block trước.
6. Block có ít nhất một tx; `tx_id` tăng nghiêm ngặt xuyên suốt chuỗi.
7. Giao dịch trong block đầu phải có loại `GENESIS`.
8. `TAO_VI` không tạo trùng tên; khóa công khai được đưa vào bảng phát lại.
9. `CAP_COIN` được đọc số tiền hợp lệ rồi cộng vào ví đích.
10. `CHUYEN_TIEN` có số tiền hợp lệ, chữ ký đúng theo khóa phát lại, khác ví và đủ tiền tại đúng bước đó.
11. Cuối cùng, số dư tính lại phải bằng `self.so_du`; đồng hồ hiện tại không nhỏ hơn thời gian block cuối.

Hàm trả `(bool, thong_bao)`. Nó dừng ở lỗi đầu tiên nên kết quả không phải danh sách mọi lỗi trong chuỗi. Các lỗi cấu trúc thuộc nhóm `KeyError`, `TypeError`, `ValueError`, `InvalidOperation` được đổi thành kết quả không hợp lệ.

Nó không chấm lại AML, không đối chiếu SAR hay danh sách theo dõi/đóng băng. Nó cũng không kiểm tra lịch sử mempool. Một chuỗi hợp lệ vẫn có thể chứa giao dịch bị đánh giá AML cao.

### 9.2. `gia_mao_giao_dich` cố tình phá dữ liệu để quan sát

Hàm này tìm một `CHUYEN_TIEN` đã đào theo `tx_id`, đổi `amount`, rồi trả `(block_index, so_cu, so_moi)`. Nó không ký lại, không tính lại Merkle Root/hash và không cập nhật bảng số dư.

```text
Trước sửa:    giao dịch 100.00 → Merkle Root đã lưu → chuỗi hợp lệ
Sau sửa:     giao dịch 999.00 → root tính lại khác root đã lưu
Kiểm tra:    False, "Sai Merkle Root ở block #..."
```

Nếu dùng số tiền mới khác số cũ, phép sửa thông thường này bị bắt trước tiên ở Merkle Root. Nếu sửa root để khớp, còn các lớp hash, PoW, liên kết, chữ ký và số dư phải được xem xét tiếp.

Thao tác demo sửa trực tiếp phiên đang chạy; chưa có nút hoàn tác. Chạy lại chương trình tạo một phiên mới. Nếu nhập đúng số tiền cũ, dữ liệu không thực sự đổi nên không nên kỳ vọng báo gian lận.

### 9.3. Hiểu đúng mức bảo vệ

Đây là một tiến trình Python, không có các node độc lập giữ bản sao hay cơ chế chọn chuỗi giữa các bên. Bộ kiểm tra phát hiện sự không nhất quán với dữ liệu và quy tắc đang có; nó không cung cấp một mốc lịch sử đáng tin bên ngoài để chống người có quyền thay toàn bộ dữ liệu và khóa trong tiến trình.

<a id="ham-core"></a>

## 10. Đọc `aml_core.py` theo từng nhóm hàm

Các phần trước giải thích cơ chế; bảng dưới đây là bản đồ để mở code và tra từng hàm mà không bị lạc.

### 10.1. Hàm độc lập ngoài class

| Hàm | Đầu vào → đầu ra | Cách đọc và điểm cần nhớ |
|---|---|---|
| `sha256_hex` | Byte → chuỗi hash | Bọc SHA-256, trả dạng hex. |
| `chuan_hoa_json` | Đối tượng JSON → byte | Sắp khóa, giữ Unicode, bỏ khoảng trắng ngăn cách, encode UTF-8. |
| `doc_so_tien` | Giá trị nhập → `Decimal` | Kiểm tra hữu hạn, dương, giới hạn và bước 0,01. Sai thì `ValueError`. |
| `tinh_merkle_root` | List tx → root hex | Băm lá, ghép cặp; nhân đôi hash cuối ở tầng lẻ. |
| `tinh_hash_block` | Block → hash hex | Chỉ băm 5 trường header. |
| `noi_dung_ky_tx` | Tx → byte | Loại `signature` rồi chuẩn hóa JSON. |
| `ky_giao_dich` | Khóa bí mật, tx → chữ ký hex | Ký tất định với ECDSA và SHA-256. |
| `xac_minh_chu_ky` | Public key hex, tx → `bool` | Xác minh chữ ký bằng nội dung đã loại `signature`. |
| `tim_duong_di` | Lịch sử có thứ tự, ví đầu/cuối → list tx | Giữ đường tiếp cận đầu tiên; không tìm được trả `[]`. |
| `tim_khoang_cach_rui_ro` | Lịch sử, tập theo dõi, ví mục tiêu, giới hạn bước → tuple | Tìm quan hệ tối đa 2 bước trong cách gọi AML; không có trả `(None, None)`. |

### 10.2. Khởi tạo, đào và cập nhật trạng thái

| Phương thức | Trình tự chính | Kết quả |
|---|---|---|
| `__init__(do_kho=3)` | Kiểm tra độ khó → tạo các bảng/list/set → gọi `_tao_genesis`. | Một hệ thống đã có block #0. |
| `_tao_genesis()` | Tạo tx đặc biệt mã 0, thời gian 0 → đào trực tiếp. | Không đi qua mempool hay tạo ví. |
| `_sinh_tx_id()` | Tăng bộ đếm một đơn vị. | Trả mã mới. |
| `_dao_va_them_block(cac_tx)` | Lập header/root → thử nonce → thêm block. | Trả block; riêng hàm này không cập nhật số dư. |
| `_trang_thai_du_kien()` | Sao chép `so_du` → phát lại mempool theo thứ tự. | Trả dictionary số dư tạm; không ghi đè số dư đã xác nhận. |
| `_ap_dung_tx(tx, block_index)` | Tạo ví/cộng coin/chuyển tiền; nếu chuyển thì chấm AML và có thể lưu SAR. | Thay đổi trạng thái đã xác nhận; không có giá trị trả về rõ ràng. |
| `dao_block()` | Từ chối pool rỗng → lấy pool → xóa pool → đào → áp dụng từng tx. | Trả block mới. |

### 10.3. Các API tạo giao dịch

**`tao_vi(ten, tu_dong_dao=True)`**

1. `strip()` tên để bỏ khoảng trắng đầu cuối.
2. Yêu cầu tên dài 1–24 ký tự và `isprintable()`; không trùng cả ví đã có lẫn ví đang chờ.
3. Sinh cặp khóa SECP256k1, giữ khóa bí mật trong RAM ngay lập tức.
4. Tạo tx `TAO_VI` chứa public key, thêm pool, tùy chọn đào, trả tx.

Tên ví là nhãn trong dictionary, không phải địa chỉ blockchain được suy ra từ public key. `Alice` và `alice` là hai tên khác nhau.

**`kiem_tra_ten_vi(ten, gom_mempool=False)`**

Kiểm tra tồn tại trong `so_du` hoặc trong trạng thái dự kiến nếu bật `gom_mempool`. Hợp lệ thì không trả dữ liệu; không có thì ném `ValueError`.

**`cap_coin(ten, gia_tri, tu_dong_dao=True)`**

Kiểm tra ví kể cả ví đang chờ → đọc số tiền → tạo tx `CAP_COIN` → thêm pool → tùy chọn đào → trả tx. Đây là vòi coin giả do chương trình cho phép gọi; không có kiểm tra tài khoản quản trị, không ký và không phân tích AML.

**`chuyen_tien(vi_gui, vi_nhan, gia_tri, tu_dong_dao=True)`**

Thực hiện vòng đời ở phần 5. Trả tx, không trả trực tiếp điểm AML hay block. Muốn lấy điểm thì gọi `phan_tich(tx)`; muốn biết block vừa đào thì đọc `chuoi[-1]` trong trường hợp đã đào thành công.

### 10.4. Điều khiển thời gian và chính sách

| Phương thức | Hành vi | Lưu ý |
|---|---|---|
| `tang_thoi_gian(so_giay)` | Cộng số nguyên không âm vào đồng hồ. | Không tạo tx/block; số 0 được phép. |
| `doi_theo_doi(ten)` | Nếu có thì bỏ khỏi set, nếu chưa có thì thêm. | Đây là bật/tắt, không phải luôn bật. Kiểm tra ví kể cả mempool. |
| `doi_dong_bang(ten)` | Tương tự, thêm/bỏ khỏi tập đóng băng. | Chặn yêu cầu chuyển tiền mới có ví này ở bên gửi hoặc bên nhận. |

Hai tập theo dõi và đóng băng độc lập. Theo dõi không tự đóng băng, đóng băng không tự gắn cờ theo dõi. Các thao tác này không tạo sự kiện trên blockchain.

Đóng băng được kiểm tra khi gọi `chuyen_tien`, không được kiểm tra lại trong `dao_block`. Vì thế lệnh đã xếp mempool trước khi đóng băng vẫn có thể được đào.

### 10.5. Đọc lịch sử, phân tích và kiểm tra

| Phương thức | Đầu ra và tác dụng |
|---|---|
| `lay_giao_dich(gom_mempool=False)` | List `(block_index, tx)` cho riêng `CHUYEN_TIEN`; nếu gồm pool thì tx chờ có `block_index=None`. Không tự sort, giữ thứ tự duyệt chuỗi rồi pool. |
| `phan_tich(tx)` | Dictionary `diem`, `muc`, `ly_do`; không sửa số dư hay ghi SAR. |
| `gia_mao_giao_dich(tx_id, so_tien_moi)` | Đổi số tiền trong tx đã đào, trả vị trí và giá trị trước/sau; không tìm được thì `ValueError`. |
| `xuat_bao_cao_sar(duong_dan)` | Ghi JSON rồi trả số SAR; đường dẫn tương đối tính từ thư mục đang chạy. File trùng tên được ghi đè theo chế độ `"w"`. |
| `kiem_tra_chuoi()` | Trả `(True/False, thông báo)` sau khi kiểm tra và phát lại; không sửa lại chuỗi lỗi. |

`lay_giao_dich` trả tham chiếu tới các dictionary giao dịch, không tạo bản sao sâu. Những API này phục vụ chương trình mô phỏng trong cùng tiến trình, chưa phải lớp cách ly chống sửa trạng thái từ bên ngoài.

### 10.6. Ví dụ chạy riêng cuối file lõi

File tạo ba ví Alice, Bob, Carol và cấp Alice 2000, gom cả bốn sự kiện vào block #1. Sau đó lần lượt chuyển 100, 90, 80 theo vòng.

| Giao dịch | Điểm | Số dư thay đổi đáng chú ý |
|---|---|---|
| Alice → Bob 100 | 0 | Alice 1900, Bob 100. |
| Bob → Carol 90 | 35 | Bob 10, Carol 90. |
| Carol → Alice 80 | 70 | Carol 10, Alice 1980. |

Kết thúc có **1 SAR**, tổng vẫn 2000 coin và kiểm tra chuỗi hợp lệ.

<a id="ham-cli"></a>

## 11. Đọc `aml_observatory.py`: giao diện điều khiển ra sao?

### 11.1. Các hàm trình bày và điều phối

| Hàm | Nhiệm vụ | Điểm cần hiểu |
|---|---|---|
| `tao_du_lieu_mau()` | Tạo 17 ví, cấp coin cho ví có số tiền dương, đánh dấu `ViTheoDoi`, chạy 7 kịch bản. | Trả một đối tượng `AMLCore` đã có dữ liệu, không chỉ in màn hình. |
| `in_quy_tac()` | In 8 quy tắc, ngưỡng điểm và cơ chế blockchain. | Phần mô tả tổng quát; phạm vi thời gian chính xác phải xem `phan_tich`. |
| `in_tong_quan(he_thong)` | Đếm ví/block/tx/SAR, chấm lại tx để đếm cảnh báo, cộng tổng coin. | Số giao dịch ở đây chỉ tính chuyển tiền. |
| `in_so_du(he_thong)` | In tên ví theo thứ tự sắp xếp, số dư, cờ và public key rút gọn. | Không hiển thị số dư dự kiến của pool. |
| `in_chuoi_block(he_thong)` | In index, giây, số tx, nonce, Merkle Root/hash rút gọn. | Số tx của block gồm cả tạo ví/cấp coin nếu có. |
| `in_giao_dich(he_thong, chi_canh_bao=False)` | Duyệt tx đã xác nhận, chấm lại, in điểm và lý do. | Khi `True`, chỉ in điểm từ 30. Không tự tạo SAR. |
| `in_bao_cao_sar(he_thong)` | In các báo cáo đã lưu và lý do. | Không tính lại điểm như màn hình giao dịch. |
| `in_truy_vet(he_thong, vi_dau, vi_cuoi)` | Kiểm tra tên ví → tìm đường lịch sử → in từng chặng. | Không dùng mempool, không giới hạn cửa sổ 60 giây. |
| `chay_menu(he_thong)` | Lặp nhận input, gọi các thao tác tương ứng. | Tiếp tục dùng cùng đối tượng hệ thống đến khi thoát. |
| `main()` | Cấu hình stdout UTF-8 nếu hỗ trợ, đọc cờ, tạo hệ thống, chọn demo/menu. | Đây là hàm được gọi khi chạy file giao diện trực tiếp. |

### 11.2. Bản đồ menu và hàm được gọi

| Mục | Thao tác | Hàm lõi/hiển thị chính |
|---|---|---|
| `1` | Tổng quan, block, số dư | `in_tong_quan`, `in_chuoi_block`, `in_so_du` |
| `2` | Nhập ví gửi/nhận, tiền, có đào ngay không | `chuyen_tien`; nếu đào thì gọi lại `phan_tich` để in. |
| `3` | Đào tất cả giao dịch chờ | `dao_block` |
| `4` | Xem toàn bộ tx / cảnh báo / SAR | `in_giao_dich` hoặc `in_bao_cao_sar` |
| `5` | Truy vết giữa hai ví | `in_truy_vet` → `tim_duong_di` |
| `6` | Tạo ví / cấp coin | `tao_vi` hoặc `cap_coin`, dùng mặc định đào ngay. |
| `7` | Bật/tắt theo dõi, đóng băng, xuất JSON SAR | `doi_theo_doi`, `doi_dong_bang`, `xuat_bao_cao_sar` |
| `8` | Tăng đồng hồ | `tang_thoi_gian(int(input(...)))` |
| `9` | Kiểm tra chuỗi / cố tình sửa tx | `kiem_tra_chuoi`, `gia_mao_giao_dich` |
| `0` | Thoát | `break` khỏi vòng lặp. |

Ở mục 2, chỉ nhập `n` (sau `strip().lower()`) mới chọn chờ đào. Để trống hoặc nhập giá trị khác sẽ dùng chế độ đào ngay.

`chay_menu` bắt `ValueError` để thông báo thao tác không thực hiện được. Nó cũng bắt `EOFError`, `KeyboardInterrupt` để kết thúc khi hết đầu vào hoặc nhấn Ctrl+C. Không phải mọi lỗi đều được bắt; ví dụ lỗi quyền ghi file SAR là `OSError` có thể thoát ra ngoài.

<a id="demo"></a>

## 12. Giải mã toàn bộ dữ liệu mẫu

### 12.1. Block khởi tạo gồm những gì?

`tao_du_lieu_mau` tạo 17 ví. Trong đó 7 ví có số coin ban đầu dương và nhận thêm một giao dịch `CAP_COIN`:

| Ví được cấp ban đầu | Coin |
|---|---|
| Alice | 2000 |
| Bob | 100 |
| GiaoDichLon | 5000 |
| ChiaNho | 5000 |
| TienNguon | 3000 |
| VongA | 2000 |
| ViTheoDoi | 1000 |
| **Tổng** | **18100** |

17 sự kiện tạo ví + 7 sự kiện cấp coin = **24 tx trong block #1**, có mã 1–24. Genesis nằm riêng ở block #0.

Những ví còn lại bắt đầu ở 0: Carol, Nhan1–Nhan5, TrungGian, DichDen, VongB, VongC. Chương trình bỏ qua cấp coin bằng 0 vì `doc_so_tien` yêu cầu số dương.

### 12.2. Bảng đối chiếu từng giao dịch chuyển tiền

| TX | Block | Giây | Từ → đến | Coin | Điểm và nguyên nhân |
|---|---|---|---|---|---|
| 25 | 2 | 10 | Alice → Bob | 25 | 0 |
| 26 | 2 | 20 | Bob → Carol | 5 | 0; 5 nhỏ hơn 80% khoản vừa nhận 25. |
| 27 | 3 | 30 | GiaoDichLon → DichDen | 1500 | 30, giá trị lớn. |
| 28 | 4 | 40 | ChiaNho → Nhan1 | 400 | 0 |
| 29 | 4 | 50 | ChiaNho → Nhan2 | 400 | 0 |
| 30 | 4 | 60 | ChiaNho → Nhan3 | 400 | 55, chia nhỏ + phân tán. |
| 31 | 4 | 70 | ChiaNho → Nhan4 | 400 | 55, chia nhỏ + phân tán. |
| 32 | 4 | 80 | ChiaNho → Nhan5 | 400 | **75**, thêm tần suất → SAR #1. |
| 33 | 5 | 690 | TienNguon → TrungGian | 600 | 0 |
| 34 | 6 | 700 | TrungGian → DichDen | 570 | 35, chuyển tiếp nhanh. |
| 35 | 7 | 1310 | VongA → VongB | 300 | 0 |
| 36 | 8 | 1320 | VongB → VongC | 280 | 35, chuyển tiếp nhanh. |
| 37 | 9 | 1330 | VongC → VongA | 250 | **70**, chuyển tiếp nhanh + vòng tròn → SAR #2. |
| 38 | 10 | 1340 | ViTheoDoi → DichDen | 50 | **60**, liên quan trực tiếp ví theo dõi → SAR #3. |
| 39 | 11 | 1950 | DichDen → Alice | 100 | 40, F1 từ lịch sử trước. |

Có ba lần tăng thêm 600 giây, trước kịch bản chuyển tiếp, vòng tròn và lan truyền. 15 lệnh chuyển tiền cộng `15 × 10 = 150` giây; thêm `3 × 600 = 1800` giây thành **1950 giây**.

Các bước nhảy 600 giây giúp tách hành vi trong cửa sổ 60 giây giữa những nhóm kịch bản đó. Chúng không xóa quan hệ lan truyền F1/F2 vốn dựa trên toàn bộ lịch sử trước.

### 12.3. Vì sao tổng coin không đổi?

Mỗi `CHUYEN_TIEN` trừ một ví và cộng ví khác cùng số tiền. Không có phí hay thưởng đào. Sau khi cấp 18100 coin ở block khởi tạo, các giao dịch chuyển tiền giữ nguyên tổng này.

Một số số dư cuối để tự kiểm tra:

| Ví | Cách tính | Số dư |
|---|---|---|
| Alice | 2000 − 25 + 100 | 2075.00 |
| Bob | 100 + 25 − 5 | 120.00 |
| ChiaNho | 5000 − 5 × 400 | 3000.00 |
| TrungGian | 600 − 570 | 30.00 |
| DichDen | 1500 + 570 + 50 − 100 | 2020.00 |
| VongA | 2000 − 300 + 250 | 1950.00 |

<a id="thuc-hanh"></a>

## 13. Thực hành để tự kiểm chứng cách hiểu

### 13.1. Tự thao tác từ hệ thống rỗng bằng menu

Chạy:

```powershell
python aml_observatory.py --trong
```

Thực hiện lần lượt:

1. Mục `6` → `1`: tạo ví `Alice`. Lặp lại tạo `Bob`.
2. Mục `6` → `2`: cấp cho `Alice` số tiền `100`.
3. Mục `2`: chuyển Alice → Bob `70`, trả lời `n` ở câu hỏi đào ngay.
4. Mục `1`: số dư xác nhận vẫn Alice 100, Bob 0; pool có 1 giao dịch.
5. Mục `2`: thử Alice → Bob `50`, nhận thông báo không đủ số dư.
6. Mục `3`: đào pool. Mục `1` lúc này hiển thị Alice 30, Bob 70.
7. Mục `9` → `1`: kiểm tra toàn vẹn, kết quả hợp lệ.

Bạn vừa kiểm chứng sự khác nhau giữa số dư xác nhận và số dư dùng để xét một lệnh mới.

### 13.2. Thực hành bằng Python: mempool, AML và sửa lén

Mở Python trong thư mục dự án bằng `python`, rồi dán khối sau. Đây là phiên riêng để thử nghiệm:

```python
from decimal import Decimal
from aml_core import AMLCore, xac_minh_chu_ky

he_thong = AMLCore(do_kho=0)  # Bỏ chi phí thử nonce để tập trung vào luồng
for ten in ["Alice", "Bob", "Carol"]:
    he_thong.tao_vi(ten, tu_dong_dao=False)
he_thong.cap_coin("Alice", "2000", tu_dong_dao=False)
he_thong.dao_block()

tx1 = he_thong.chuyen_tien("Alice", "Bob", "100", tu_dong_dao=False)
assert he_thong.so_du["Bob"] == Decimal("0.00")
assert he_thong._trang_thai_du_kien()["Bob"] == Decimal("100.00")

tx2 = he_thong.chuyen_tien("Bob", "Carol", "90", tu_dong_dao=False)
he_thong.dao_block()  # Xác nhận cả hai tx trong cùng block
assert he_thong.phan_tich(tx1)["diem"] == 0
assert he_thong.phan_tich(tx2)["diem"] == 35

tx3 = he_thong.chuyen_tien("Carol", "Alice", "80")
assert he_thong.phan_tich(tx3)["diem"] == 70
assert len(he_thong.bao_cao_sar) == 1
assert xac_minh_chu_ky(he_thong.khoa_cong_khai["Carol"], tx3)
assert he_thong.kiem_tra_chuoi()[0]

he_thong.gia_mao_giao_dich(tx3["tx_id"], "81")
assert not xac_minh_chu_ky(he_thong.khoa_cong_khai["Carol"], tx3)
hop_le, ly_do = he_thong.kiem_tra_chuoi()
assert not hop_le
print(ly_do)  # Sai Merkle Root ở block #3: ...
```

`assert dieu_kien` yêu cầu điều kiện đúng, sai thì Python báo lỗi. Lệnh `_trang_thai_du_kien` ở đây được gọi để quan sát nội bộ trong bài học.

### 13.3. Thực hành đóng băng hai chiều

Trong một phiên Python mới:

```python
from aml_core import AMLCore

he_thong = AMLCore(do_kho=0)
he_thong.tao_vi("A")
he_thong.tao_vi("B")
he_thong.cap_coin("A", "100")
he_thong.cap_coin("B", "20")
he_thong.doi_dong_bang("B")

for nguon, dich in (("A", "B"), ("B", "A")):
    try:
        he_thong.chuyen_tien(nguon, dich, "1")
    except ValueError as loi:
        print(loi)  # Bị chặn ở cả chiều nhận lẫn chiều gửi
    else:
        raise AssertionError("Ví đóng băng không được tham gia lệnh mới")

he_thong.doi_dong_bang("B")  # Gọi lần hai để mở khóa
he_thong.chuyen_tien("A", "B", "25")
he_thong.chuyen_tien("B", "A", "1")  # Cả hai chiều được phép trở lại
assert he_thong.kiem_tra_chuoi()[0]
```

Đây là chặn yêu cầu mới tại `chuyen_tien`, không phải hủy giao dịch đã chờ trong mempool. `cap_coin` cũng không bị kiểm soát bởi trạng thái đóng băng.

### 13.4. Thử xuất báo cáo mẫu

```python
from aml_observatory import tao_du_lieu_mau

he_thong = tao_du_lieu_mau()
so_bao_cao = he_thong.xuat_bao_cao_sar("sar_report.json")
print(so_bao_cao)  # 3
```

File JSON là bản xuất báo cáo, không phải bản lưu có thể nhập lại để khôi phục toàn bộ ví và blockchain. Dùng tên file mới nếu muốn giữ bản xuất cũ.

<a id="gioi-han"></a>

## 14. Những giới hạn cần hiểu khi đọc hoặc phát triển tiếp

| Phần | Hành vi hiện có | Ý nghĩa khi mở rộng |
|---|---|---|
| Lưu trữ | Trạng thái, khóa, chuỗi và SAR nằm trong RAM; chỉ có xuất SAR JSON. | Muốn giữ phiên phải thiết kế lưu/khôi phục dữ liệu và quản lý khóa. |
| Mạng | Không có P2P, đồng bộ node, đồng thuận phân tán hay chọn nhánh. | PoW ở đây là bài toán đào cục bộ. |
| Quyền truy cập | Cùng tiến trình giữ khóa mọi ví; cấp coin và quản lý AML không có đăng nhập. | Không đại diện cho mô hình người dùng độc lập ngoài thực tế. |
| Nhận giao dịch | API tự tạo và ký tx; đào không có bước xác minh lại trước commit. | Muốn nhận tx từ ngoài cần kiểm tra cấu trúc, chữ ký, số dư và thứ tự trước áp dụng. |
| Tính nguyên tử khi đào | Pool bị xóa và block được thêm trước khi áp dụng xong mọi tx; không có rollback. | Nếu trạng thái bị sửa tay hoặc áp dụng phát sinh lỗi, có thể có trạng thái dở dang. |
| Kiểm tra lịch sử | Kiểm tra các bất biến đã nêu, nhưng chưa phải bộ kiểm tra schema đầy đủ. | Ví dụ chưa đối chiếu thời gian từng tx với block, chưa đối chiếu bảng public key đang lưu với bảng phát lại, chưa khóa chặt cấu trúc genesis thành đúng một tx đặc biệt. |
| Chính sách AML | Danh sách theo dõi/đóng băng ở RAM và có thể thay đổi. | Muốn tái dựng đánh giá đúng chính sách quá khứ cần lưu lịch sử phiên bản chính sách. |
| Đóng băng | Chặn yêu cầu chuyển tiền mới ở cả chiều gửi và nhận; không hủy pool đã tồn tại, không chặn cấp coin. | Nếu muốn chặn cả lệnh chờ, phải kiểm tra lại trước xác nhận và định nghĩa cách xử lý các giao dịch phụ thuộc. |
| Chấm điểm | Quy tắc cố định, không có mô hình ML hay xác suất thống kê. | 70/100 là tổng điểm quy tắc, không có nghĩa xác suất rửa tiền 70%. |
| Truy vết | Liên kết các lần chuyển theo thời gian, tối đa hai bước cho lan truyền AML. | Chưa định danh từng coin hay lượng tiền có nguồn gốc cụ thể. |
| Hiệu năng | Nhiều thao tác quét lại toàn lịch sử; PoW chạy đồng bộ. | Dữ liệu lớn hoặc độ khó cao sẽ làm giao diện chờ lâu. |

Các giới hạn này giúp phân biệt điều đã triển khai với hướng phát triển. Không cần sửa code để chạy các bài thực hành trong tài liệu.

Ba phép thử bổ sung trên `aml_core_en.py` đã làm rõ phạm vi bảo vệ:

| Phép thử | Hành vi quan sát được | Giới hạn cần ghi nhận |
|---|---|---|
| Xếp A → B 10 coin vào pool, đóng băng B rồi đào | B vẫn nhận 10 coin. | `mine_block()` chưa kiểm tra lại freeze. |
| Phân tích một tx 0 điểm, thêm ví gửi vào watchlist rồi phân tích lại | Điểm đổi thành 60; SAR vẫn có 0 bản ghi. | Cạnh giao dịch được lọc theo quá khứ, nhưng chính sách theo dõi là trạng thái hiện tại. |
| Sửa MINT, tính lại Merkle Root, đào lại chuỗi và sửa cả số dư tương ứng | `verify_chain()` có thể trả về `True`. | MINT không ký và chưa kiểm tra quyền phát hành; không có điểm neo lịch sử độc lập. |

Các phép thử này được ghi riêng trong bằng chứng báo cáo, không tính là kết quả chứng minh mô hình chống được mọi cách sửa lịch sử. Xem [tập lệnh kiểm chứng](#kiem-chung) để tái lập.

<a id="hoi-dap"></a>

## 15. Câu hỏi thường gặp và cách tự gỡ lỗi

### `ModuleNotFoundError: No module named 'ecdsa'`

Cài thư viện bằng đúng Python sẽ chạy chương trình:

```powershell
python -m pip install ecdsa==0.18.0
```

Nếu chạy bằng `.venv`, dùng `.\.venv\Scripts\python.exe -m pip ...` để tránh cài sang môi trường khác.

### Vừa tạo giao dịch mà số dư vẫn chưa đổi

Kiểm tra có chọn `n` ở mục 2 hay truyền `tu_dong_dao=False` không. Giao dịch còn ở pool thì bảng số dư xác nhận chưa đổi; mục 3 sẽ đào pool.

### Có 100 coin nhưng gửi 50 lại báo không đủ

Xem các lệnh chờ trước đó. Số dư để tạo lệnh mới là số dư dự kiến sau toàn bộ pool, có thể thấp hơn số dư màn hình đang hiển thị.

### Tại sao giao dịch 1500 coin chỉ 30 điểm, còn 400 coin có thể 75?

1500 kích hoạt riêng giá trị lớn +30. Khoản 400 ở lần gửi thứ năm có thể đồng thời kích hoạt chia nhỏ +35, phân tán +20 và tần suất +20. Điểm xét cả hành vi, không chỉ số tiền của một khoản.

### Ví bị theo dõi sao vẫn chuyển được?

Theo dõi tạo tín hiệu điểm +60. Muốn chặn yêu cầu chuyển tiền mới ở cả chiều gửi và nhận cần dùng thao tác đóng băng riêng. Giao dịch được chấm điểm sau khi đã vào block.

### Điểm cảnh báo đổi nhưng số SAR không đổi

Màn hình phân tích lại bằng danh sách theo dõi hiện tại. SAR chỉ được ghi trong bước áp dụng tx và giữ kết quả lúc đó. Hai con số có thể khác nhau sau khi thay đổi danh sách theo dõi.

### Đã tăng thời gian 600 giây mà giao dịch cũ vẫn có điểm cũ

Khi chấm lại một tx cũ, cửa sổ được tính quanh `tx["time"]` của chính nó. Tăng đồng hồ chỉ thay thời điểm của các giao dịch tạo sau. Riêng quan hệ lan truyền rủi ro còn sử dụng toàn bộ lịch sử trước tx nên không tự hết hạn sau 60 giây.

### Vì sao không tìm thấy đường dù thấy A gửi B và B gửi C?

Kiểm tra thứ tự: B có gửi C trước khi A gửi B không? Đồng thời chỉ giao dịch đã đào mới được đưa vào truy vết từ menu. Hai tên ví cũng phải khác nhau và đã được xác nhận.

### `Mempool đang trống, không có giao dịch để đào`

Các thao tác mặc định đào ngay nên pool thường rỗng. Khi tạo giao dịch chuyển tiền, chọn `n` để giữ chờ, sau đó mới dùng mục 3.

### Sau demo giả mạo, kiểm tra luôn báo lỗi

Bạn đã sửa dữ liệu thật trong phiên mô phỏng. Chương trình không tự phục hồi. Thoát và chạy lại để có phiên mới, hoặc tạo một đối tượng `AMLCore` mới khi thực hành bằng Python.

### Muốn tự giải thích chương trình trước lớp, nên kể theo thứ tự nào?

1. Hai file chia trách nhiệm: lõi và giao diện.
2. Ví giữ số dư và khóa; mọi sự kiện được ghi thành tx.
3. Tx vào mempool, số dư dự kiến giúp kiểm tra các lệnh đang chờ.
4. Đào gom tx thành block: Merkle Root đại diện dữ liệu, nonce giúp đạt PoW, `prev_hash` nối chuỗi.
5. Áp dụng tx cập nhật số dư, chấm 8 quy tắc và lập SAR nếu từ 60 điểm.
6. Truy vết phải theo thời gian; kiểm tra toàn vẹn phát lại lịch sử và kiểm tra chữ ký.
7. Dùng demo để chứng minh từng bước bằng số liệu, rồi nêu rõ các giới hạn của mô phỏng.

<a id="kiem-chung"></a>

## 16. Kiểm chứng tự động và tái lập kết quả

### 16.1. Phân biệt mô-đun được kiểm thử

| Bộ kiểm chứng | Mô-đun đích | Kết quả đối chiếu ngày 13/12/2026 | Phạm vi |
|---|---|---|---|
| [`test_aml.py`](test_aml.py) | `aml_core.py` | **17 PASS, 0 FAIL** | Ví, số dư, chữ ký, đóng băng hai chiều, pool, một số luật AML và trường `giai_doan`. |
| [`.report_review/verify_report.py`](.report_review/verify_report.py) | `aml_core_en.py` | **26 PASS, 0 FAIL** | Đầu vào, chữ ký/số dư, 8 mã luật, F1/F2, biên 60/61 giây, trần 100, pool và đối chiếu gom block với đào riêng. |
| [`.report_review/extra_evidence.py`](.report_review/extra_evidence.py) | `aml_core_en.py` | **8 thao tác sửa dữ liệu bị phát hiện** | Giữ các giả định đối chiếu trong từng bước của kịch bản sửa dữ liệu; kèm block mẫu và SAR. |

`test_aml.py` import `aml_core`, nên **17/17 không phải kết quả kiểm thử trực tiếp phiên bản tiếng Anh**. Ba phép thử giới hạn ở phần 14 được ghi riêng; chúng không làm thay đổi phạm vi bảo đảm của các ca PASS.

Chạy tại thư mục gốc dự án:

```powershell
# Bộ kiểm thử độc lập cho phiên bản tiếng Việt
python -X utf8 test_aml.py

# Bộ kiểm chứng phiên bản tiếng Anh và phép đo PoW
python -X utf8 .report_review/verify_report.py

# Tạo block/SAR mẫu và kiểm tra các bước sửa dữ liệu
python -X utf8 .report_review/extra_evidence.py
```

Hai tập lệnh trong `.report_review/` là bằng chứng bổ sung đi kèm báo cáo. Chúng cần được giữ cùng dự án để các lệnh và liên kết tương ứng hoạt động. Chạy lại sẽ ghi đè các tệp JSON kết quả của chúng.

Kết quả chi tiết:

- [`verification.json`](.report_review/verification.json): danh sách 26 ca, ba phép thử giới hạn, benchmark và SHA-256 của mô-đun được đối chiếu.
- [`extra_evidence.json`](.report_review/extra_evidence.json): block khởi tạo, SAR và thông báo của 8 lần kiểm tra dữ liệu bị sửa.
- [`GHI_CHU_CAI_THIEN_BAO_CAO.md`](GHI_CHU_CAI_THIEN_BAO_CAO.md): diễn giải kết quả và các điểm cần nắm khi bảo vệ.

### 16.2. Hiểu đúng số liệu thực nghiệm

Benchmark dùng số mẫu 30, 30, 30, 20, 10, 5 tương ứng độ khó 0–5; chỉ đo `_mine_and_append_block()` trên giao dịch tổng hợp. Không dùng chuỗi benchmark làm sổ cái nghiệp vụ. Thời gian đo không bao gồm sinh khóa, ký, xác minh chữ ký hoặc phân tích AML; không đại diện cho thông lượng toàn hệ thống.

Khóa ngẫu nhiên, nội dung băm và tải máy khiến hash, nonce và thời gian thay đổi giữa các lần chạy. Số lần thử bằng `nonce + 1`; kỳ vọng lý thuyết là `16**difficulty`, còn trung bình mẫu có thể lệch đáng kể khi ít mẫu.

Kích hoạt đủ 8 mã quy tắc chỉ cho thấy các điều kiện đó đã được chạy trên kịch bản tổng hợp, không phải độ bao phủ mã nguồn hoặc độ chính xác phát hiện rửa tiền. Để đánh giá chất lượng cảnh báo cần nhãn tham chiếu độc lập, tách dữ liệu hiệu chỉnh khỏi dữ liệu đánh giá và đo precision/recall cùng tỷ lệ báo động giả. Các chỉ số này chưa được đo trên dữ liệu thực trong đề tài.

<a id="tai-lieu"></a>

## 17. Báo cáo và tài liệu tham khảo

### 17.1. Tài liệu trong dự án

| Tài liệu | Nội dung |
|---|---|
| [Báo cáo hoàn chỉnh](baocao_hoan_chinh.docx) | Bản cập nhật mới nhất: cơ sở lý thuyết phát hiện bất thường, thiết kế, thực nghiệm, hạn chế, hướng phát triển và tài liệu tham khảo; có danh mục từ viết tắt, 3 hình/biểu đồ và 18 bảng. |
| [Ghi chú cải thiện báo cáo](GHI_CHU_CAI_THIEN_BAO_CAO.md) | Giải thích các sửa đổi và giới hạn được kiểm chứng trong mã nguồn. |
| [Giải thích code](GIAI_THICH_CODE.md) | Tài liệu đọc mã nguồn bổ sung. |
| [Tài liệu kỹ thuật](TAI_LIEU_KY_THUAT.md) | Tài liệu kỹ thuật bổ sung; khi có khác biệt cần đối chiếu phiên bản mã nguồn đang dùng. |

Các bản Word có tên `baocao_cai_thien`, `baocao_co_danh_muc` và `baocao_bo_sung_ly_thuyet` là các bước chỉnh sửa trước đó; dùng `baocao_hoan_chinh.docx` để đọc bản tổng hợp hiện tại.

### 17.2. Nguồn tham khảo

Các nguồn sau được dùng trong báo cáo; ngày đối chiếu 13/12/2026:

1. Chandola, V., Banerjee, A. và Kumar, V. (2009). [Anomaly Detection: A Survey](https://arindam.cs.illinois.edu/papers/09/anomaly.pdf). *ACM Computing Surveys*, 41(3), bài 15. DOI: 10.1145/1541880.1541882. Cơ sở về các dạng bất thường và cách tiếp cận phát hiện.
2. FATF. [Frequently Asked Questions](https://www.fatf-gafi.org/en/pages/frequently-asked-questions.html), mục “How is money laundered?”. Khung giải thích Placement, Layering và Integration.
3. FATF (2020). [Virtual Assets Red Flag Indicators of Money Laundering and Terrorist Financing](https://www.fatf-gafi.org/en/publications/Methodsandtrends/Virtual-assets-red-flag-indicators.html). Tham khảo các nhóm dấu hiệu cảnh báo của tài sản ảo.
4. FINTRAC. [Money laundering and terrorist financing indicators—Virtual currency transactions](https://fintrac-canafe.canada.ca/guidance-directives/transaction-operation/indicators-indicateurs/vc_mltf-eng). Dấu hiệu cần được xem xét cùng bối cảnh giao dịch.
5. NIST (2015). [Secure Hash Standard (SHS), FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final). Cơ sở về thuật toán băm SHA-256.
6. Pornin, T. (2013). [RFC 6979: Deterministic Usage of DSA and ECDSA](https://www.rfc-editor.org/rfc/rfc6979.html). Cơ sở về ký tất định; sinh khóa ban đầu vẫn cần nguồn ngẫu nhiên an toàn.
7. The scikit-learn developers. [Metrics and scoring: quantifying the quality of predictions](https://scikit-learn.org/stable/modules/model_evaluation.html#precision-recall-f-measure-metrics). Giải thích precision, recall và các chỉ số đánh giá.
8. The scikit-learn developers. [Novelty and Outlier Detection](https://scikit-learn.org/stable/modules/outlier_detection.html). Phân biệt phát hiện ngoại lệ và phát hiện tính mới.
9. [Mã nguồn `aml_core_en.py`](aml_core_en.py). Tài liệu nội bộ làm căn cứ đối chiếu thuật toán và hành vi mô phỏng.

FATF/FINTRAC là nguồn tham khảo **nhóm dấu hiệu**; ngưỡng 1000 coin, cửa sổ 60 giây, tỷ lệ 80%, trọng số và ngưỡng SAR 60 điểm do đề tài tự đặt. Các tài liệu scikit-learn phục vụ phần lý thuyết, không phải bằng chứng dự án đã triển khai học máy.
