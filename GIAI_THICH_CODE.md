# Giải thích chi tiết mã nguồn — AML Blockchain Simulator

Tài liệu này giải thích từng phần mã nguồn của 3 file Python trong dự án theo đúng thứ tự đọc code, kèm giải thích **vì sao viết như vậy** để dễ nắm bắt và trình bày khi bảo vệ đồ án.

---

## 1. Bức tranh tổng thể

Dự án tách rõ 3 vai trò vào 3 file:

| File | Số dòng | Vai trò |
|---|---:|---|
| `aml_core.py` | 537 | **Lõi xử lý (Core Engine)**: toàn bộ logic Blockchain (ECDSA, Merkle Tree, Mempool, Proof-of-Work), Engine AML 8 quy tắc, SAR, đóng băng ví, truy vết và kiểm tra toàn vẹn chuỗi. |
| `aml_observatory.py` | 286 | **Giao diện CLI & Demo**: nhập/xuất terminal, dựng 7 kịch bản mẫu và menu tương tác 0–9. Chỉ gọi API từ `aml_core.py`, không chứa logic nghiệp vụ. |
| `test_aml.py` | 256 | **Kiểm thử tự động**: 17 test case kiểm chứng Blockchain, ràng buộc giao dịch, chống giả mạo, các quy tắc AML và trường giai đoạn rửa tiền. |

Luồng phụ thuộc rất sạch (một chiều):

```text
aml_observatory.py ──┐
                     ├──▶ aml_core.py ──▶ ecdsa (SECP256k1) + thư viện chuẩn Python
test_aml.py        ──┘
```

---

## 2. Giải thích chi tiết `aml_core.py`

### 2.1. Import & Cấu hình (dòng 15–48)

- **Thư viện dùng**:
  - `hashlib`: băm `SHA-256` cho Merkle Tree, header block và nội dung ký giao dịch.
  - `json`: chuyển dict Python thành chuỗi byte chuẩn hóa trước khi băm/ký.
  - `decimal` (`Decimal`, `InvalidOperation`, `getcontext`): tính toán số tiền chính xác tuyệt đối, tránh lỗi làm tròn của `float` (ví dụ `0.1 + 0.2 = 0.30000000000000004`).
  - `ecdsa` (`SigningKey`, `VerifyingKey`, `SECP256k1`, `BadSignatureError`): tạo cặp khóa và ký/xác minh chữ ký số theo chuẩn đường cong `SECP256k1` (cùng đường cong với Bitcoin/Ethereum).
- **Hằng số cấu hình**:
  - `getcontext().prec = 40`: độ chính xác 40 chữ số có nghĩa cho `Decimal`.
  - `DON_VI = Decimal("0.01")`: số tiền chỉ lấy tối đa 2 chữ số thập phân.
  - `GIOI_HAN_TIEN = Decimal("1000000000000")`: trần 1.000 tỷ coin/giao dịch để tránh tràn số hoặc dữ liệu bất thường.
  - `NGUONG_LON = Decimal("1000")`: ngưỡng đánh dấu giao dịch giá trị lớn và tính chia nhỏ.
  - `CUA_SO = 60`: cửa sổ trượt 60 giây khi phân tích hành vi AML.
  - `DO_KHO_MAC_DINH = 3`: yêu cầu hash block bắt đầu bằng `"000"` (3 chữ số 0 hex ≈ trung bình $16^3 = 4096$ lần thử nonce, đủ nhanh để demo trực tiếp).
- **Ánh xạ giai đoạn rửa tiền `GIAI_DOAN_RUA_TIEN` (dòng 39–48)**:
  - Gắn mỗi mã quy tắc AML với giai đoạn tương ứng theo khung FATF:
    - `Placement` (đưa tiền vào hệ thống): `GIA_TRI_LON`, `CHIA_NHO`.
    - `Layering` (phân tán/che giấu dòng tiền): `LAN_TRUYEN_RUI_RO`, `PHAN_TAN`, `TAN_SUAT`, `CHUYEN_TIEP_NHANH`, `VONG_TRON`.
    - `Định danh đối tượng`: `VI_THEO_DOI`.
    - (`Integration` — hợp thức hóa tiền ra tài sản sạch — nằm ngoài phạm vi mô phỏng on-chain).

---

### 2.2. Các hàm tiện ích & nguyên thủy mật mã (dòng 51–113)

1. **`sha256_hex(du_lieu_bytes)` (dòng 51–52)**
   - Băm mảng byte bằng SHA-256 và trả về chuỗi 64 ký tự hex.

2. **`chuan_hoa_json(doi_tuong)` (dòng 55–56)**
   - Gọi `json.dumps(..., sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")`.
   - **Vì sao quan trọng**: Trong mật mã, chỉ cần đổi thứ tự 2 khóa trong dict hoặc thêm 1 dấu cách là hash SHA-256 thay đổi hoàn toàn. `sort_keys=True` và `separators=(",", ":")` đảm bảo cùng một dữ liệu luôn sinh ra đúng 1 chuỗi byte duy nhất (tất định — deterministic).

3. **`doc_so_tien(gia_tri)` (dòng 59–69)**
   - Chuyển đầu vào sang `Decimal(str(gia_tri))`.
   - Kiểm tra 3 điều kiện:
     - Hữu hạn (`is_finite()`, chặn `NaN`, `Infinity`).
     - Nằm trong khoảng `(0, GIOI_HAN_TIEN]`.
     - Không vượt quá 2 chữ số thập phân (`so_tien == so_tien.quantize(DON_VI)`).
   - Trả về số đã chuẩn hóa dạng `xx.xx` (ví dụ `10` → `Decimal('10.00')`).

4. **`tinh_merkle_root(cac_tx)` (dòng 72–81)**
   - Nếu danh sách rỗng → trả `sha256_hex(b"")`.
   - **Tầng lá**: băm từng giao dịch `sha256_hex(chuan_hoa_json(tx))`.
   - **Vòng lặp gom cặp**: chừng nào tầng hiện tại còn > 1 phần tử:
     - Nếu số phần tử lẻ → nhân đôi phần tử cuối (`tang.append(tang[-1])`, giống cơ chế Bitcoin).
     - Ghép từng cặp `(tang[i] + tang[i + 1])` rồi băm SHA-256 để tạo tầng cha.
   - Phần tử duy nhất còn lại `tang[0]` chính là **Merkle Root**. Chỉ cần sửa 1 ký tự của bất kỳ giao dịch nào trong block, Merkle Root sẽ đổi hoàn toàn.

5. **`tinh_hash_block(block)` (dòng 84–90)**
   - Chỉ lấy 5 trường của **Block Header**: `index`, `time`, `prev_hash`, `merkle_root`, `nonce`.
   - Không đưa `transactions` vào trực tiếp vì `merkle_root` đã đại diện toàn vẹn cho tất cả giao dịch; và tất nhiên không đưa trường `hash` vào dữ liệu cần băm.

6. **`noi_dung_ky_tx`, `ky_giao_dich`, `xac_minh_chu_ky` (dòng 93–113)**
   - `noi_dung_ky_tx(tx)`: lọc bỏ khóa `"signature"` rồi chuẩn hóa JSON thành byte.
   - `ky_giao_dich(khoa_bi_mat, tx)`: dùng `sign_deterministic(..., hashfunc=hashlib.sha256)` (chuẩn RFC 6979 — tránh rủi ro rò rỉ khóa riêng do số ngẫu nhiên `k` yếu) và trả về chuỗi hex.
   - `xac_minh_chu_ky(khoa_cong_khai_hex, tx)`: khôi phục `VerifyingKey` từ chuỗi hex lưu trên chuỗi, rồi gọi `vk.verify(...)`. Nếu thiếu chữ ký, hex hỏng hoặc chữ ký sai (`BadSignatureError`), hàm bắt ngoại lệ và trả `False` an toàn.

---

### 2.3. Hai thuật toán đồ thị phục vụ AML (dòng 116–148)

1. **`tim_duong_di(cac_giao_dich, vi_dau, vi_cuoi)` (dòng 116–125)**
   - Đầu vào `cac_giao_dich` đã sắp theo thứ tự thời gian từ cũ đến mới.
   - Duyệt tuyến tính 1 lần, giữ dict `duong_da_biet = {vi_dau: []}`.
   - Khi gặp giao dịch `nguon -> dich`: nếu `nguon` đã có đường tới và `dich` chưa được thăm, ghi nhận `duong_da_biet[dich] = duong_da_biet[nguon] + [tx]`.
   - **Điểm hay**: Do duyệt đúng thứ tự thời gian, mọi bước sau trong đường đi chắc chắn xảy ra *sau* bước trước (không bị lỗi dùng giao dịch quá khứ nối sau giao dịch tương lai như BFS đồ thị tĩnh thông thường).
   - Dùng ở 2 nơi: quy tắc `VONG_TRON` (tìm đường `dich -> ... -> nguon` trong 60s) và chức năng truy vết giữa 2 ví ở menu mục `5`.

2. **`tim_khoang_cach_rui_ro(cac_giao_dich_truoc, vi_theo_doi, vi_muc_tieu, toi_da_buoc=2)` (dòng 128–148)**
   - Phục vụ quy tắc **Lan truyền rủi ro (Taint / Multi-hop)**: tìm xem ví `vi_muc_tieu` có từng nhận tiền từ một ví trong `vi_theo_doi` qua tối đa 2 chặng (`F1` hoặc `F2`) hay không.
   - Khởi tạo mọi ví theo dõi ở khoảng cách `0`: `khoang_cach[vi] = (0, vi)`.
   - Duyệt lần lượt các giao dịch quá khứ: nếu `nguon` đã "nhiễm rủi ro" ở bậc `buoc_nguon`, thì `dich` nhận bậc `buoc_nguon + 1` (nếu `<= toi_da_buoc` và ngắn hơn bậc hiện có của `dich`).
   - Trả về `(so_buoc, vi_theo_doi_goc)` hoặc `(None, None)`.

---

### 2.4. Lớp `AMLCore` (dòng 151–506)

#### A. Khởi tạo & Trạng thái (dòng 152–174)
- `__init__(self, do_kho=DO_KHO_MAC_DINH)`:
  - Kiểm tra `do_kho` là số nguyên trong `0..5` và chặn `bool` (vì trong Python `isinstance(True, int)` là `True`).
  - Khởi tạo các cấu trúc dữ liệu trong RAM:
    - `so_du`: số dư **đã xác nhận** trên chuỗi.
    - `khoa_cong_khai` (lưu công khai trên chuỗi qua `TAO_VI`) và `khoa_bi_mat` (chỉ giữ trong RAM để mô phỏng ví tự ký).
    - `chuoi`: danh sách các block đã đào.
    - `mempool`: hàng đợi các giao dịch mới tạo đang chờ đào.
    - `vi_theo_doi`, `vi_dong_bang`, `bao_cao_sar`.
    - `thoi_gian = 0` (đồng hồ logic), `_tx_counter = 0`.
  - Gọi `self._tao_genesis()` để đào ngay Block `#0` chứa duy nhất giao dịch `{"tx_id": 0, "time": 0, "loai": "GENESIS"}`.

#### B. Đào block & Cơ chế 2 lớp trạng thái Mempool vs Đã xác nhận (dòng 176–251)
- **`_dao_va_them_block(self, cac_tx)` (dòng 176–194)**:
  - Tạo dict `block` với `merkle_root = tinh_merkle_root(cac_tx)` và `nonce = 0`.
  - Vòng lặp `while True`: tính `tinh_hash_block(block)`; nếu bắt đầu bằng `"0" * self.do_kho` thì lưu `block["hash"]` và dừng, ngược lại tăng `nonce += 1`.
  - Đưa block vào `self.chuoi`.
- **`_trang_thai_du_kien(self)` (dòng 196–209)**:
  - Sao chép `self.so_du` rồi cộng/trừ tạm toàn bộ giao dịch đang nằm trong `self.mempool`.
  - **Mục đích**: Chống **double-spend trong mempool**. Ví dụ ví `X` có 100 coin, đưa giao dịch chuyển 80 coin vào mempool (chưa đào); nếu `X` tạo tiếp giao dịch 80 coin nữa, `_trang_thai_du_kien()` thấy `X` chỉ còn 20 coin dự kiến nên từ chối ngay.
- **`_ap_dung_tx(self, tx, block_index)` (dòng 211–240)**:
  - Chỉ chạy khi block đã được đào trong `dao_block()`.
  - Cập nhật `self.so_du` và `self.khoa_cong_khai` thật.
  - Nếu là `CHUYEN_TIEN`: gọi ngay `self.phan_tich(tx)`. Nếu `diem >= 60` (mức `CAO`), tự động tạo 1 bản ghi **SAR** (gồm mã SAR, block, tx, điểm, danh sách lý do có `giai_doan`, trạng thái `"CHO_XU_LY"`) và thêm vào `self.bao_cao_sar`.
- **`dao_block(self)` (dòng 242–251)**:
  - Lấy toàn bộ giao dịch trong `self.mempool`, xóa trống mempool, gọi `_dao_va_them_block(cac_tx)`, sau đó duyệt từng `tx` để gọi `_ap_dung_tx`.
  - **Lưu ý tinh tế**: Vì `block` đã được nối vào `self.chuoi` trước vòng lặp `_ap_dung_tx`, nhưng `phan_tich(tx)` chỉ lấy các giao dịch có `gd["tx_id"] < tx["tx_id"]`, nên ngay cả khi 5 giao dịch nằm chung 1 block, mỗi giao dịch vẫn chỉ nhìn thấy các giao dịch đứng trước nó.

#### C. Nghiệp vụ Ví, Giao dịch & Quản trị AML (dòng 253–356)
- **`tao_vi(ten, tu_dong_dao=True)` (dòng 253–272)**:
  - Kiểm tra tên hợp lệ (1–24 ký tự in được, không trùng với ví đã có hoặc đang chờ trong mempool).
  - Sinh cặp khóa ECDSA `SECP256k1`, lưu private key vào `self.khoa_bi_mat[ten]`, đưa giao dịch `TAO_VI` (kèm `public_key` hex) vào `mempool` (và đào ngay nếu `tu_dong_dao=True`).
- **`cap_coin(ten, gia_tri, tu_dong_dao=True)` (dòng 279–293)**:
  - Tạo giao dịch `CAP_COIN` (faucet thử nghiệm). Không ký ECDSA và không bị engine AML chấm điểm.
- **`chuyen_tien(vi_gui, vi_nhan, gia_tri, tu_dong_dao=True)` (dòng 295–324)**:
  - Kiểm tra đủ 6 điều kiện trước khi thay đổi bất kỳ trạng thái nào:
    1. Ví gửi tồn tại.
    2. Ví nhận tồn tại.
    3. Không tự chuyển cho chính mình (`vi_gui != vi_nhan`).
    4. **Đóng băng 2 chiều**: chặn cả khi `vi_gui in self.vi_dong_bang` lẫn `vi_nhan in self.vi_dong_bang`.
    5. Số tiền hợp lệ qua `doc_so_tien`.
    6. Đủ số dư dự kiến (`so_du_tam[vi_gui] >= so_tien`).
  - Tăng đồng hồ `self.thoi_gian += 10`, tạo `tx`, ký bằng `ky_giao_dich(self.khoa_bi_mat[vi_gui], tx)`, đưa vào `mempool` (và đào ngay nếu `tu_dong_dao=True`).
- **`tang_thoi_gian`, `doi_theo_doi`, `doi_dong_bang`, `lay_giao_dich` (dòng 326–356)**:
  - `lay_giao_dich(gom_mempool=False)` chỉ trích xuất các giao dịch có `loai == "CHUYEN_TIEN"` kèm `block_index` để phục vụ AML và hiển thị.

#### D. Engine phân tích AML — `phan_tich(self, tx)` (dòng 358–422)
- **Bước 1 — Khoanh vùng dữ liệu quá khứ (dòng 365–373)**:
  - `tat_ca_truoc`: mọi `CHUYEN_TIEN` đã xác nhận có `tx_id < tx["tx_id"]` (đảm bảo không rò rỉ dữ liệu tương lai).
  - `gan_day`: lọc trong `tat_ca_truoc` những giao dịch nằm trong cửa sổ 60 giây (`0 <= tx["time"] - gd["time"] <= 60`, tính cả 2 đầu mút).
  - `cac_lan_gui`: các giao dịch gửi đi từ `nguon` trong `gan_day` cộng thêm chính `tx` hiện tại.
- **Bước 2 — Chấm 8 quy tắc (dòng 376–416)**:
  1. `VI_THEO_DOI` (+60): `nguon` hoặc `dich` thuộc `self.vi_theo_doi`.
  2. `LAN_TRUYEN_RUI_RO` (+40 nếu F1, +20 nếu F2): nằm trong nhánh `else` của quy tắc 1 (tránh cộng trùng khi chính ví đã nằm trong danh sách theo dõi); xét trên `tat_ca_truoc` để vết rủi ro không bị mất sau 60 giây.
  3. `GIA_TRI_LON` (+30): `so_tien >= 1000`.
  4. `CHIA_NHO` (+35): `so_tien < 1000`, có `>= 3` khoản `< 1000` trong `cac_lan_gui` và tổng các khoản nhỏ đó `>= 1000`.
  5. `PHAN_TAN` (+20): trong `cac_lan_gui`, `nguon` gửi tới `>= 3` ví nhận khác nhau.
  6. `TAN_SUAT` (+20): `len(cac_lan_gui) >= 5`.
  7. `CHUYEN_TIEP_NHANH` (+35): tính tổng coin `nguon` vừa nhận trong `gan_day`; nếu `> 0` và `so_tien >= 80%` tổng vừa nhận.
  8. `VONG_TRON` (+35): gọi `tim_duong_di(gan_day, dich, nguon)` — nếu trước đó đã có đường từ `dich` về `nguon` thì giao dịch `nguon -> dich` hiện tại đã khép kín vòng tiền.
- **Bước 3 — Tổng hợp điểm & gắn giai đoạn (dòng 418–422)**:
  - `diem = min(100, sum(...))` (chặn trần 100).
  - `muc`: `>= 60` → `"CAO"`, `>= 30` → `"TRUNG BINH"`, còn lại → `"THAP"`.
  - Biến đổi mỗi phần tử trong `ly_do` thành tuple 4 phần tử `(ma, diem, giai_doan, mo_ta)`.

#### E. Giả mạo, xuất SAR & Kiểm tra toàn vẹn chuỗi (dòng 424–506)
- **`gia_mao_giao_dich(tx_id, so_tien_moi)` (dòng 424–433)**:
  - Tìm trực tiếp `tx` trong `self.chuoi` và ghi đè `tx["amount"]` mà không cập nhật lại chữ ký, Merkle Root hay PoW — dùng để chứng minh tính bất biến của blockchain.
- **`xuat_bao_cao_sar(duong_dan)` (dòng 435–439)**:
  - Ghi `self.bao_cao_sar` ra file JSON UTF-8 định dạng đẹp (`indent=2`).
- **`kiem_tra_chuoi(self)` (dòng 441–505)**:
  - Phát lại (replay) toàn bộ lịch sử từ Block `#0` đến block cuối và kiểm tra lần lượt:
    1. Chuỗi không rỗng, `block["index"]` đúng thứ tự `0, 1, 2...`
    2. `prev_hash` khớp với `hash` của block liền trước (`"0"` với Genesis).
    3. `merkle_root` tính lại từ `block["transactions"]` phải khớp `block["merkle_root"]` → phát hiện ngay nếu nội dung giao dịch bị sửa.
    4. `tinh_hash_block(block)` phải khớp `block["hash"]` → phát hiện nếu header bị sửa.
    5. `block["hash"]` phải bắt đầu bằng `"0" * self.do_kho` → xác minh Proof-of-Work.
    6. `block["time"]` hợp lệ và không giảm dần giữa các block.
    7. Mỗi block có ít nhất 1 giao dịch và `tx_id` tăng nghiêm ngặt trên toàn chuỗi.
    8. Block `#0` chứa giao dịch `GENESIS`.
    9. `TAO_VI` không trùng tên ví, nạp lại `public_key` vào bảng `khoa_tinh_lai`.
    10. `CHUYEN_TIEN`: xác minh **chữ ký ECDSA** bằng `khoa_tinh_lai[nguon]`, kiểm tra `from != to`, đủ số dư, rồi cập nhật `so_du_tinh_lai`.
    11. Cuối cùng: đối chiếu `so_du_tinh_lai == self.so_du` và `self.thoi_gian >= block_cuoi["time"]`.
  - Bọc `try/except` để mọi dữ liệu bị phá hỏng cấu trúc đều trả về `(False, "...")` thay vì crash.

---

## 3. Giải thích chi tiết `aml_observatory.py`

File này chỉ đóng vai trò **tầng giao diện & kịch bản trình diễn**, import trực tiếp `AMLCore` và `tim_duong_di` từ `aml_core.py`.

### 3.1. Bộ dữ liệu mẫu `tao_du_lieu_mau()` (dòng 17–64)
Khởi tạo 17 ví, gom toàn bộ bước tạo ví + cấp coin vào **Block `#1`** (24 giao dịch trong cùng 1 Merkle Tree), đánh dấu theo dõi `ViTheoDoi`, rồi chạy 7 kịch bản tách biệt bằng `tang_thoi_gian(600)` (để các kịch bản không chồng lấn cửa sổ 60 giây):

1. **Kịch bản 1 (Giao dịch bình thường)**: `Alice -> Bob` (25) và `Bob -> Carol` (5), gom vào **Block `#2`** → đều 0 điểm (`THAP`).
2. **Kịch bản 2 (Giá trị lớn)**: `GiaoDichLon -> DichDen` (1500) → bật `GIA_TRI_LON` (+30, `TRUNG BINH`).
3. **Kịch bản 3 (Chia nhỏ + Phân tán + Tần suất)**: `ChiaNho` gửi 5 lần × 400 coin tới `Nhan1..Nhan5`, gom chung vào **Block `#4`** → khoản 3 & 4 đạt 55 điểm (`CHIA_NHO` + `PHAN_TAN`), khoản 5 đạt 75 điểm (`CAO`, thêm `TAN_SUAT` → tự lập `SAR#1`).
4. **Kịch bản 4 (Chuyển tiếp nhanh)**: `TienNguon -> TrungGian` (600) rồi `TrungGian -> DichDen` (570 = 95% ≥ 80%) → bật `CHUYEN_TIEP_NHANH` (+35).
5. **Kịch bản 5 (Vòng tròn)**: `VongA -> VongB` (300) → `VongB -> VongC` (280) → `VongC -> VongA` (250) → giao dịch cuối bật `CHUYEN_TIEP_NHANH` + `VONG_TRON` = 70 điểm (`CAO` → tự lập `SAR#2`).
6. **Kịch bản 6 (Ví theo dõi)**: `ViTheoDoi -> DichDen` (50) → bật `VI_THEO_DOI` (+60, `CAO` → tự lập `SAR#3`).
7. **Kịch bản 7 (Lan truyền rủi ro F1)**: sau 600s, `DichDen -> Alice` (100) → vì `DichDen` từng nhận tiền trực tiếp từ `ViTheoDoi` ở Kịch bản 6, bật `LAN_TRUYEN_RUI_RO` (+40, `TRUNG BINH`).

### 3.2. Các hàm hiển thị (dòng 67–153)
- `in_quy_tac()`: in tóm tắt 8 quy tắc, phân nhóm giai đoạn FATF và 3 cơ chế bảo mật Blockchain.
- `in_tong_quan(he_thong)`: thống kê đồng hồ, độ khó PoW, mempool, số ví/block/tx/SAR, số cảnh báo và tổng cung coin.
- `in_so_du(he_thong)`: bảng số dư, cờ theo dõi, cờ đóng băng và 16 ký tự đầu Public Key của từng ví.
- `in_chuoi_block(he_thong)`: bảng từng block kèm số lượng tx, `nonce`, `merkle_root` và `hash`.
- `in_giao_dich(he_thong, chi_canh_bao=False)`: liệt kê giao dịch kèm điểm, mức rủi ro, mã quy tắc và giai đoạn rửa tiền.
- `in_bao_cao_sar(he_thong)`: in danh sách báo cáo SAR đã lập tự động.
- `in_truy_vet(he_thong, vi_dau, vi_cuoi)`: gọi `tim_duong_di` và in chuỗi liên kết theo thứ tự thời gian.

### 3.3. Vòng lặp menu `chay_menu()` & `main()` (dòng 156–286)
- `chay_menu` cung cấp 10 lựa chọn (`0`–`9`), bọc `try/except ValueError` để nhập sai (ví không tồn tại, thiếu số dư, ví đóng băng, số tiền âm...) chỉ in thông báo lỗi mà không làm sập chương trình.
- `main()` cấu hình `utf-8` cho Windows terminal, đọc 2 cờ dòng lệnh qua `argparse`:
  - `--demo`: in toàn bộ báo cáo mẫu rồi thoát (tiện chụp ảnh báo cáo hoặc kiểm tra nhanh).
  - `--trong`: khởi tạo `AMLCore()` rỗng chỉ có Genesis block.

---

## 4. Giải thích chi tiết `test_aml.py`

File kiểm thử gồm **17 hàm test**, chia thành 5 nhóm:

1. **Blockchain cơ bản (4 test)**: kiểm tra Genesis block, tạo ví + chống trùng tên, cấp coin và chuyển tiền có sinh chữ ký ECDSA + chuỗi hợp lệ.
2. **Ràng buộc giao dịch (5 test)**: chặn thiếu số dư, chặn tự chuyển cho chính mình, chặn ví đóng băng ở **cả bên gửi lẫn bên nhận**, và chặn **double-spend trong mempool**.
3. **Toàn vẹn & chống giả mạo (1 test)**: gọi `gia_mao_giao_dich` rồi kiểm chứng `kiem_tra_chuoi()` trả về `False`.
4. **Các quy tắc AML (5 test)**: kiểm tra `GIA_TRI_LON`, `VI_THEO_DOI` (kèm tự lập SAR), `CHIA_NHO`, `VONG_TRON`, và kiểm tra giao dịch bình thường không bị báo động nhầm (`diem == 0`, không lập SAR).
5. **Trường `giai_doan` (2 test)**: xác nhận cả kết quả `phan_tich()` lẫn báo cáo `SAR` đều gắn đúng giai đoạn rửa tiền khớp với `GIAI_DOAN_RUA_TIEN`.

Mỗi test gọi `he_moi()` trả về `AMLCore(do_kho=1)` để đào PoW cực nhanh và hoàn toàn độc lập nhau. Cuối file (dòng 235–256) có sẵn bộ runner tự quét các hàm `test_*` nên có thể chạy trực tiếp `python test_aml.py` mà không bắt buộc phải cài `pytest`.

---

## 5. Minh họa luồng chạy thực tế (để dễ giải thích khi thuyết trình)

### Ví dụ A: Một giao dịch chuyển tiền đi qua những bước nào?
Khi gọi `he_thong.chuyen_tien("Carol", "Alice", "80.00")`:
1. `_trang_thai_du_kien()` kiểm tra Carol và Alice tồn tại, không đóng băng, Carol đủ số dư (kể cả sau khi trừ các tx đang chờ trong mempool).
2. `thoi_gian` tăng thêm 10 giây, sinh `tx_id` mới.
3. `ky_giao_dich()` dùng `khoa_bi_mat["Carol"]` ký ECDSA lên nội dung giao dịch → gắn vào `tx["signature"]`.
4. Đưa `tx` vào `mempool`, sau đó `dao_block()` tính `merkle_root`, chạy vòng lặp tăng `nonce` đến khi `hash` bắt đầu bằng `"000"`.
5. `_ap_dung_tx()` trừ/cộng `so_du`, gọi `phan_tich(tx)` → phát hiện `CHUYEN_TIEP_NHANH` (+35) và `VONG_TRON` (+35) = 70 điểm (`CAO`) → tự động tạo 1 bản ghi **SAR**.

### Ví dụ B: Điều gì xảy ra khi kẻ tấn công sửa lén 1 giao dịch?
1. Gọi `gia_mao_giao_dich(tx_id, "999.00")` → `tx["amount"]` trong block bị đổi.
2. Gọi `kiem_tra_chuoi()`:
   - **Lớp 1 (Merkle Root)** phát hiện ngay vì hash tầng lá của giao dịch đã đổi → `merkle_root` không còn khớp header block.
   - **Lớp 2 (PoW & Hash Chain)**: nếu kẻ tấn công tính lại `merkle_root` thì `hash` block đổi và vỡ liên kết `prev_hash` của toàn bộ các block phía sau.
   - **Lớp 3 (Chữ ký số ECDSA)**: ngay cả khi kẻ tấn công đào lại PoW toàn bộ chuỗi từ block bị sửa trở đi, hệ thống vẫn chặn đứng vì không có `private_key` của người gửi để tạo chữ ký khớp với số tiền mới.
