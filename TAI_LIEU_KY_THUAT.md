# Tài liệu kỹ thuật – AML Blockchain Simulator

Mô phỏng blockchain (ECDSA + Merkle Tree + Proof-of-Work) tích hợp engine phát hiện rửa tiền (AML) với 8 quy tắc và tự động lập báo cáo SAR.

| Thành phần | File | Vai trò |
|---|---|---|
| Lõi | `aml_core.py` | Toàn bộ logic blockchain + AML. Không phụ thuộc giao diện. |
| Giao diện | `aml_observatory.py` | CLI tương tác + kịch bản demo. Chỉ gọi API của lõi. |

---

## 1. Môi trường & phụ thuộc

- Python 3 (dùng f-string, `decimal`, `argparse`).
- Thư viện ngoài: **`ecdsa`** (`pip install ecdsa`) — đường cong `SECP256k1`.
- Thư viện chuẩn: `hashlib` (SHA-256), `json`, `decimal`, `argparse`, `sys`.

```
python aml_observatory.py           # menu tương tác, có dữ liệu mẫu
python aml_observatory.py --demo     # in toàn bộ báo cáo mẫu rồi thoát
python aml_observatory.py --trong    # khởi tạo rỗng (chỉ genesis block)
python aml_core.py                   # chạy ví dụ nội bộ của lõi
python -m pytest test_aml.py -v      # chạy bộ kiểm thử (17 test)
python test_aml.py                   # chạy test không cần cài pytest
```

`sys.stdout.reconfigure(encoding="utf-8")` được gọi để in Unicode (tiếng Việt) trên Windows console.

---

## 2. Hằng số cấu hình (`aml_core.py:22-28`)

| Hằng số | Giá trị | Ý nghĩa |
|---|---|---|
| `getcontext().prec` | `40` | Độ chính xác `Decimal` (40 chữ số có nghĩa). |
| `DON_VI` | `Decimal("0.01")` | Đơn vị làm tròn số tiền (2 chữ số thập phân). |
| `GIOI_HAN_TIEN` | `Decimal("1e12")` | Trần số tiền mỗi giao dịch: 1.000 tỷ coin. |
| `NGUONG_LON` | `Decimal("1000")` | Ngưỡng "giao dịch lớn". |
| `CUA_SO` | `60` | Cửa sổ thời gian (giây) để xét hành vi, **bao gồm cả 2 biên**. |
| `DO_KHO_MAC_DINH` | `3` | Độ khó PoW mặc định → hash phải bắt đầu bằng `"000"`. |

**Lý do dùng `Decimal` thay `float`:** tránh sai số dấu phẩy động của IEEE-754 (ví dụ `0.1 + 0.2 != 0.3`). Mọi phép tính tiền đều dùng `Decimal` và được `quantize(DON_VI)`.

---

## 3. Cấu trúc dữ liệu

### 3.1. Block

```jsonc
{
  "index":        int,       // vị trí trong chuỗi, bắt đầu từ 0
  "time":         int,       // mốc thời gian mô phỏng (giây)
  "prev_hash":    str,       // hash block trước; "0" nếu là genesis
  "merkle_root":  str,       // 64 hex – gốc Merkle của transactions
  "nonce":        int,       // số mò được khi đào PoW
  "transactions": [tx, ...], // danh sách giao dịch
  "hash":         str        // 64 hex – hash của header (thêm sau khi đào)
}
```

> **Quan trọng:** `hash` băm từ *header* gồm đúng 5 trường `index, time, prev_hash, merkle_root, nonce` — **không** băm trực tiếp `transactions` (đã được đại diện bởi `merkle_root`) và **không** băm chính `hash`.

### 3.2. Các loại giao dịch (`loai`)

| `loai` | Trường | Có chữ ký? | Bị AML phân tích? |
|---|---|---|---|
| `GENESIS` | `tx_id(=0), time(=0), loai` | Không | Không |
| `TAO_VI` | `tx_id, time, loai, vi, public_key` | Không | Không |
| `CAP_COIN` | `tx_id, time, loai, to, amount` | Không | Không |
| `CHUYEN_TIEN` | `tx_id, time, loai, from, to, amount, signature` | **Có (ECDSA)** | **Có** |

- `amount` luôn lưu dạ**chuỗi** (`str(Decimal)`) để tuần tự hóa/băm tất định.
- `tx_id` sinh tăng dần từ 1 qua `_sinh_tx_id()`; riêng genesis có `tx_id = 0`.

### 3.3. Trạng thái của `AMLCore` (`aml_core.py:137-150`)

| Thuộc tính | Kiểu | Nội dung |
|---|---|---|
| `do_kho` | `int (0..5)` | Độ khó PoW. |
| `so_du` | `dict[str, Decimal]` | Số dư **đã xác nhận** theo ví. |
| `khoa_cong_khai` | `dict[str, str]` | Public key hex theo ví. |
| `khoa_bi_mat` | `dict[str, SigningKey]` | Private key (chỉ trong RAM, không lên chuỗi). |
| `chuoi` | `list[block]` | Blockchain. |
| `mempool` | `list[tx]` | Giao dịch chờ đào. |
| `vi_theo_doi` | `set[str]` | Danh sách theo dõi (blacklist). |
| `vi_dong_bang` | `set[str]` | Ví bị cấm chuyển tiền. |
| `bao_cao_sar` | `list[dict]` | Báo cáo SAR tự động. |
| `thoi_gian` | `int` | Đồng hồ mô phỏng (giây). |
| `_tx_counter` | `int` | Bộ đếm cấp `tx_id`. |

---

## 4. Nguyên thủy mã hóa (crypto primitives)

### 4.1. Tuần tự hóa tất định — `chuan_hoa_json` (`aml_core.py:40`)

```python
json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
```

- `sort_keys=True`: **bắt buộc** — đảm bảo cùng một dict luôn ra cùng một chuỗi byte → cùng một hash. Không có nó, thứ tự khóa khác nhau sẽ cho hash khác nhau.
- `separators=(",", ":")`: bỏ khoảng trắng thừa, chuỗi gọn và ổn định.

### 4.2. `sha256_hex(data_bytes) -> str` (`aml_core.py:36`)

Wrapper quanh `hashlib.sha256().hexdigest()`, trả 64 ký tự hex.

### 4.3. Kiểm tra số tiền — `doc_so_tien(gia_tri) -> Decimal` (`aml_core.py:44`)

Chấp nhận khi và chỉ khi: hữu hạn, `0 < x <= GIOI_HAN_TIEN`, tối đa 2 chữ số thập phân. Trả về giá trị đã `quantize`. Sai → `ValueError`. Bắt `InvalidOperation` khi chuỗi không parse được thành số.

---

## 5. Merkle Tree — `tinh_merkle_root(cac_tx) -> str` (`aml_core.py:57`)

**Thuật toán** (bottom-up, nhân đôi phần tử lẻ):

```
nếu rỗng: return sha256("")
tang = [ sha256(chuan_hoa_json(tx)) for tx in cac_tx ]   # tầng lá
while len(tang) > 1:
    nếu len(tang) lẻ: tang.append(tang[-1])              # duplicate phần tử cuối
    tang = [ sha256(tang[i] + tang[i+1]) for i in step 2 ]
return tang[0]
```

```
        ROOT
       /    \
     H12     H34
     / \     / \
   H1  H2  H3  H4      ← sha256(chuan_hoa_json(tx_i))
```

- Độ phức tạp: `O(n)` phép băm, chiều cao cây `O(log n)`.
- Tác dụng: sửa **bất kỳ** giao dịch nào trong block → đổi lá → đổi root → `kiem_tra_chuoi` phát hiện.
- **Lưu ý thiết kế:** kiểu nhân đôi phần tử lẻ (giống Bitcoin) có nhược điểm lý thuyết là second-preimage/CVE-2012-2459 nhưng không ảnh hưởng mục đích mô phỏng.

---

## 6. Hash block & Proof-of-Work

### 6.1. `tinh_hash_block(block) -> str` (`aml_core.py:69`)

Băm header = `sha256(chuan_hoa_json({index, time, prev_hash, merkle_root, nonce}))`.

### 6.2. Đào — `_dao_va_them_block(cac_tx)` (`aml_core.py:161`)

```python
muc_tieu = "0" * self.do_kho              # vd do_kho=3 → "000"
block = {index, time, prev_hash, merkle_root, nonce:0, transactions}
while True:
    h = tinh_hash_block(block)
    if h.startswith(muc_tieu):            # đạt độ khó?
        block["hash"] = h; break
    block["nonce"] += 1                   # chưa đạt → tăng nonce, băm lại
self.chuoi.append(block)
```

- `prev_hash = chuoi[-1]["hash"]` nếu đã có block, ngược lại `"0"`.
- PoW = brute-force `nonce` cho đến khi hash có tiền tố đủ số `0`. Kỳ vọng ~`16^do_kho` lần thử.
- Độ khó giới hạn `0..5` để demo chạy nhanh (`do_kho=0` → chấp nhận mọi hash).

---

## 7. Chữ ký số ECDSA (SECP256k1)

| Hàm | Mô tả |
|---|---|
| `noi_dung_ky_tx(tx)` (`:78`) | Dữ liệu ký = `chuan_hoa_json` của tx **trừ** trường `signature`. |
| `ky_giao_dich(sk, tx)` (`:84`) | `sk.sign_deterministic(payload, hashfunc=sha256).hex()`. Dùng RFC 6979 (ký tất định, không cần RNG ngoài). |
| `xac_minh_chu_ky(pub_hex, tx)` (`:89`) | Dựng `VerifyingKey` từ public key hex, `verify(...)`. Bắt `ValueError`/`BadSignatureError` → trả `False` thay vì ném lỗi. |

Cơ chế: chỉ **private key** của ví gửi ký được giao dịch; bất kỳ ai có **public key** (lưu công khai trên chuỗi trong tx `TAO_VI`) đều xác minh được. Sửa `amount`/`from`/`to` sau khi ký → payload đổi → `verify` thất bại.

---

## 8. Thuật toán đồ thị phục vụ AML

### 8.1. `tim_duong_di(cac_giao_dich, vi_dau, vi_cuoi)` (`aml_core.py:101`)

BFS theo trình tự thời gian; mỗi ví chỉ đạt tới một lần (`dich not in duong_da_biet`) nên đường đi tiến đơn điệu theo thời gian. Trả về danh sách tx của đường **sớm nhất**, hoặc `[]`.

### 8.2. `tim_khoang_cach_rui_ro(txs_truoc, vi_theo_doi, vi_muc_tieu, toi_da_buoc=2)` (`aml_core.py:113`)

Lan truyền "vết nhơ" (taint propagation) tối đa `toi_da_buoc` chặng:

```
khoang_cach = { vi: (0, vi) for vi in vi_theo_doi }   # nguồn = bước 0
for tx theo thứ tự thời gian:
    nếu from ∈ khoang_cach và (buoc_from + 1) <= toi_da_buoc:
        cập nhật to = (buoc_from + 1, goc) nếu ngắn hơn
return khoang_cach[vi_muc_tieu] nếu bước > 0, ngược lại (None, None)
```

Trả `(so_buoc, vi_theo_doi_goc)`. `so_buoc = 1` → F1 (nhận trực tiếp), `= 2` → F2 (bậc 2).

---

## 9. API lớp `AMLCore`

| Phương thức | Mô tả | Lỗi chính (`ValueError`) |
|---|---|---|
| `__init__(do_kho=3)` | Khởi tạo + tạo genesis. Chặn `bool` (vì `True==1`). | `do_kho` ngoài `0..5`. |
| `tao_vi(ten, tu_dong_dao=True)` | Sinh cặp khóa ECDSA, phát tx `TAO_VI`. | Tên rỗng/>24 ký tự/không in được; ví đã tồn tại. |
| `cap_coin(ten, gia_tri, tu_dong_dao=True)` | Faucet test, phát tx `CAP_COIN`. | Ví chưa tồn tại; số tiền sai. |
| `chuyen_tien(vi_gui, vi_nhan, gia_tri, tu_dong_dao=True)` | Phát tx `CHUYEN_TIEN` có ký ECDSA. `thoi_gian += 10`. | Ví không tồn tại; cùng ví; **ví gửi hoặc ví nhận đóng băng**; không đủ số dư. |
| `dao_block()` | Đóng toàn bộ mempool thành 1 block. | Mempool rỗng. |
| `tang_thoi_gian(so_giay)` | Cộng đồng hồ mô phỏng. | Không phải int >= 0. |
| `doi_theo_doi(ten)` / `doi_dong_bang(ten)` | Bật/tắt theo dõi / đóng băng (toggle). | Ví không tồn tại. |
| `lay_giao_dich(gom_mempool=False)` | Danh sách `(block_index, tx)` các `CHUYEN_TIEN` theo thứ tự thời gian. | — |
| `phan_tich(tx) -> {diem, muc, ly_do}` | Chấm điểm AML (mục 10). | tx không phải `CHUYEN_TIEN`. |
| `gia_mao_giao_dich(tx_id, so_tien_moi)` | **Demo:** sửa lén `amount` một tx đã đào. | Không tìm thấy tx. |
| `xuat_bao_cao_sar(duong_dan)` | Ghi `bao_cao_sar` ra file JSON. | — |
| `kiem_tra_chuoi() -> (bool, str)` | Xác minh toàn vẹn toàn chuỗi (mục 12). | — (trả về tuple). |

### 9.1. Hai hàm tính trạng thái (dễ nhầm)

- `_trang_thai_du_kien()` (`:181`): số dư **dự kiến** = `so_du` đã xác nhận **+** hiệu ứng các tx trong `mempool`. Dùng để **kiểm tra hợp lệ trước khi nhận tx mới** (chống tiêu vượt số dư khi block chưa đào).
- `_ap_dung_tx(tx, block_index)` (`:196`): cập nhật số dư **thật** khi block đã đào; đồng thời **chạy `phan_tich` và lập SAR** nếu `diem >= 60`.

### 9.2. Vòng đời một giao dịch chuyển tiền

```
chuyen_tien()
 ├─ _trang_thai_du_kien(): kiểm tra tồn tại / đóng băng / đủ số dư
 ├─ thoi_gian += 10
 ├─ tạo tx, ký ECDSA (khoa_bi_mat[vi_gui])
 ├─ mempool.append(tx)
 └─ dao_block()  (nếu tu_dong_dao)
      ├─ _dao_va_them_block(): merkle_root + PoW(nonce)
      └─ _ap_dung_tx() cho từng tx:
           ├─ cập nhật so_du
           └─ CHUYEN_TIEN → phan_tich() → nếu diem>=60: lập SAR
```

---

## 10. Engine AML — `phan_tich(tx)` (`aml_core.py:341-403`)

### 10.1. Tập dữ liệu xét (chống rò rỉ tương lai)

```python
tat_ca_truoc = [gd for gd in <mọi CHUYEN_TIEN đã xác nhận> if gd.tx_id < tx.tx_id]
gan_day      = [gd for gd in tat_ca_truoc if 0 <= tx.time - gd.time <= CUA_SO]   # 60s, 2 biên
cac_lan_gui  = [gd for gd in gan_day if gd.from == nguon] + [tx]                 # gồm cả tx hiện tại
```

Chỉ xét giao dịch **trước** tx đang phân tích (theo `tx_id`) → không "nhìn trộm" dữ liệu tương lai.

### 10.2. Bảng 8 quy tắc

| `ma` (mã lý do) | Điều kiện (chính xác theo code) | Điểm |
|---|---|---|
| `VI_THEO_DOI` | `nguon ∈ vi_theo_doi` **hoặc** `dich ∈ vi_theo_doi` | **+60** |
| `LAN_TRUYEN_RUI_RO` (F1) | *(chỉ khi không dính quy tắc trên)* `tim_khoang_cach_rui_ro(...) == 1` | **+40** |
| `LAN_TRUYEN_RUI_RO` (F2) | *(nt)* khoảng cách `== 2` | **+20** |
| `GIA_TRI_LON` | `so_tien >= 1000` | **+30** |
| `CHIA_NHO` | `so_tien < 1000` **và** `len(khoản_nhỏ) >= 3` **và** `tổng_khoản_nhỏ >= 1000` *(trong `cac_lan_gui`)* | **+35** |
| `PHAN_TAN` | số ví nhận phân biệt trong `cac_lan_gui` `>= 3` | **+20** |
| `TAN_SUAT` | `len(cac_lan_gui) >= 5` | **+20** |
| `CHUYEN_TIEP_NHANH` | `tong_vua_nhan > 0` **và** `so_tien >= 0.8 * tong_vua_nhan` *(tong_vua_nhan = coin `nguon` nhận trong `gan_day`)* | **+35** |
| `VONG_TRON` | tồn tại đường `dich → ... → nguon` trong `gan_day` (`tim_duong_di`) | **+35** |

> `VI_THEO_DOI` và `LAN_TRUYEN_RUI_RO` **loại trừ nhau** (cấu trúc `if/else` ở `:360`). Các quy tắc còn lại cộng dồn độc lập.

### 10.3. Tổng hợp điểm

```python
diem = min(100, sum(diem_từng_quy_tắc))
muc  = "CAO" nếu diem>=60, "TRUNG BINH" nếu diem>=30, ngược lại "THAP"
```

Kết quả: `{"diem": int, "muc": str, "ly_do": [(ma, diem, giai_doan, mo_ta), ...]}`.

**Field `giai_doan`** (ánh xạ từ hằng số `GIAI_DOAN_RUA_TIEN`, `aml_core.py`) gắn mỗi quy tắc vào giai đoạn rửa tiền theo FATF:

| Giai đoạn | Quy tắc | Ý nghĩa |
|---|---|---|
| **Placement** | `GIA_TRI_LON`, `CHIA_NHO` | Đưa tiền bẩn vào hệ thống (nạp lớn / chia nhỏ né ngưỡng khai báo). |
| **Layering** | `LAN_TRUYEN_RUI_RO`, `PHAN_TAN`, `TAN_SUAT`, `CHUYEN_TIEP_NHANH`, `VONG_TRON` | Che giấu nguồn gốc qua nhiều lớp giao dịch. |
| **Integration** | *(không có)* | Hợp thức hóa — khó phát hiện bằng dấu hiệu, nằm ngoài phạm vi mô phỏng. |
| **Định danh đối tượng** | `VI_THEO_DOI` | Khớp danh sách theo dõi, không gắn vào một giai đoạn cụ thể. |

> Ánh xạ sang cách đánh số hiển thị trong `in_quy_tac()` (`aml_observatory.py:67`): 1↔`VI_THEO_DOI`, 2↔`LAN_TRUYEN_RUI_RO`, 3↔`GIA_TRI_LON`, 4↔`CHIA_NHO`, 5↔`PHAN_TAN`, 6↔`TAN_SUAT`, 7↔`CHUYEN_TIEP_NHANH`, 8↔`VONG_TRON`. Comment trong `aml_core.py` dùng cách đánh số khác — bản chất 8 quy tắc là một.

---

## 11. Báo cáo SAR (Suspicious Activity Report)

Lập tự động trong `_ap_dung_tx` khi `diem >= 60` (`aml_core.py:209`). Cấu trúc:

```jsonc
{
  "sar_id":     int,            // tăng dần
  "block_index":int,
  "tx_id":      int,
  "time":       int,
  "from":       str, "to": str, "amount": str,
  "diem":       int, "muc": str,
  "ly_do":      [ {"ma": str, "diem": int, "giai_doan": str, "mo_ta": str}, ... ],
  "trang_thai": "CHO_XU_LY"
}
```

`xuat_bao_cao_sar(duong_dan)` ghi danh sách này ra JSON (`ensure_ascii=False, indent=2`), trả số lượng SAR.

---

## 12. Xác minh toàn vẹn — `kiem_tra_chuoi()` (`aml_core.py:422-486`)

Duyệt tuần tự toàn chuỗi, **tính lại trạng thái từ genesis**. Trả `(False, lý_do)` ngay khi gặp lỗi đầu tiên; cuối cùng `(True, thông_báo)`.

Các bất biến được kiểm:

1. Có genesis; `block.index == vị_trí`.
2. `prev_hash` khớp `hash` block trước (liên kết chuỗi).
3. `merkle_root` tính lại khớp → transactions không bị sửa.
4. `hash` tính lại khớp → header không bị sửa.
5. `hash` thỏa độ khó PoW (`startswith("0"*do_kho)`).
6. `time` là int >= 0 và **không đi lùi** giữa các block.
7. Mỗi block có >= 1 tx; `tx_id` **tăng ngặt** toàn cục.
8. Block 0 phải là `GENESIS`.
9. `TAO_VI`: không trùng ví; nạp public key vào bảng tính lại.
10. `CHUYEN_TIEN`: **chữ ký ECDSA hợp lệ**; `from != to`; `so_du[from] >= so_tien`; cập nhật số dư.
11. Cuối cùng: `so_du_tính_lại == self.so_du` (số dư lưu khớp lịch sử) và đồng hồ không đi lùi so với block cuối.

Bọc `try/except (KeyError, TypeError, ValueError, InvalidOperation)` → dữ liệu dị dạng cũng bị coi là không hợp lệ thay vì làm sập.

---

## 13. Demo chống giả mạo

`gia_mao_giao_dich(tx_id, so_tien_moi)` cố ý sửa `amount` của một tx `CHUYEN_TIEN` đã nằm trên chuỗi. Sau đó gọi `kiem_tra_chuoi()` sẽ phát hiện qua **ít nhất một trong**: Merkle Root sai (bước 3), chữ ký ECDSA sai (bước 10), hoặc số dư không khớp (bước 11). Minh họa tính **bất biến** của blockchain.

---

## 14. Lớp giao diện `aml_observatory.py`

| Hàm | Vai trò |
|---|---|
| `tao_du_lieu_mau()` (`:17`) | Dựng ~17 ví + 7 kịch bản rửa tiền mẫu. Dùng `tang_thoi_gian(600)` để tách kịch bản ra ngoài cửa sổ 60s của nhau. |
| `in_quy_tac()` (`:67`) | In mô tả 8 quy tắc. |
| `in_tong_quan / in_so_du / in_chuoi_block / in_giao_dich / in_bao_cao_sar / in_truy_vet` | Chỉ định dạng & in; không chứa logic. |
| `chay_menu(he_thong)` (`:153`) | Vòng lặp menu 0–9; bọc `try/except ValueError` để nhập sai không sập. |
| `main()` (`:258`) | `argparse` cờ `--demo`, `--trong`; chọn `AMLCore()` rỗng hoặc `tao_du_lieu_mau()`. |

**Menu:** 1 Tổng quan/chuỗi/số dư · 2 Chuyển tiền · 3 Đào mempool · 4 Giao dịch/Cảnh báo/SAR · 5 Truy vết · 6 Tạo ví/Cấp coin · 7 Theo dõi/Đóng băng/Xuất SAR · 8 Tăng thời gian · 9 Kiểm tra chuỗi/Demo giả mạo · 0 Thoát.

---

## 15. Ghi chú & giới hạn (thiết kế)

- **Không bền vững:** toàn bộ trạng thái trong RAM; thoát chương trình là mất.
- **Private key lưu trong RAM** (`khoa_bi_mat`) — chỉ phục vụ demo ký tự động, không đưa lên chuỗi.
- **`thoi_gian` là đồng hồ logic** (mỗi `chuyen_tien` +10s), không phải thời gian thực; `tang_thoi_gian` dùng để điều khiển cửa sổ AML.
- **Ngưỡng/điểm AML tự đặt** cho mô phỏng, tham chiếu nhóm dấu hiệu FATF/FINTRAC (link ở `aml_core.py:31-33`), **không phải ngưỡng pháp lý**.
- **PoW giới hạn độ khó 0..5** để chạy nhanh; không có cơ chế điều chỉnh độ khó động.
- **`phan_tich` là `O(n)` trên số giao dịch đã xác nhận** mỗi lần gọi (quét lại lịch sử) → chi phí tăng tuyến tính khi chuỗi dài.
- `lay_giao_dich` chỉ trả `CHUYEN_TIEN`; `CAP_COIN`/`TAO_VI` không bị AML soi theo thiết kế.
