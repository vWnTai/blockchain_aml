# Kịch bản demo đầy đủ AMLCore.sol trên Remix

Tài liệu này hướng dẫn **một buổi demo liên tục trên cùng một hợp đồng**, minh
họa đủ **8 luật AML**, có điểm dự kiến, báo cáo SAR và phần giải thích để thuyết trình.
Thêm một giao dịch bình thường ở đầu để có kết quả đối chiếu.

**Làm lần lượt từ phần chuẩn bị đến hết kịch bản 8. Không Reset hoặc Deploy lại
giữa các kịch bản.** Số giao dịch, số dư và SAR bên dưới áp dụng cho đúng thứ tự này.
Các lời gọi được mô tả bằng tên hàm để bạn điền vào ô tham số và bấm nút trong Remix.

## Mục lục

- [Chuẩn bị tài khoản và hợp đồng](#chuan-bi).
- [Cách nhập tiền, chọn account và đọc kết quả](#cach-doc).
- [0. Giao dịch bình thường](#demo-0).
- [1. Giao dịch giá trị lớn](#demo-1).
- [2. Chia nhỏ giao dịch](#demo-2).
- [3. Phân tán tiền](#demo-3).
- [4. Tần suất chuyển tiền cao](#demo-4).
- [5. Nhận rồi chuyển tiếp nhanh](#demo-5).
- [6. Vòng tiền quay lại ví ban đầu](#demo-6).
- [7. Ví thuộc watchlist và đánh giá lịch sử](#demo-7).
- [8. Lan truyền rủi ro F1 và F2](#demo-8).
- [Tổng kết, SAR, truy vết và kiểm tra chuỗi](#tong-ket).
- [Thử đóng băng và các giao dịch bị từ chối](#dong-bang).
- [Làm lại demo và xử lý lỗi](#xu-ly-loi).
- [Lời dẫn thuyết trình và kiểm chứng](#thuyet-trinh).

<a id="chuan-bi"></a>

## Chuẩn bị: chọn đúng owner, tạo 5 ví và cấp coin

### Biên dịch và Deploy

1. Mở bản `AMLCore.sol` hiện tại trong Remix.
2. Chọn compiler **0.8.20**. Bật **Optimizer**, đặt **Runs = 200**, rồi Compile.
3. Sang **Deploy & Run Transactions**, chọn **Remix VM** để dùng tài khoản và ETH giả.
4. Chọn account đầu tiên làm **Alice**, sau đó mới bấm **Deploy**.
5. Trong `Deployed Contracts`, mở hợp đồng vừa xuất hiện. Các bước tiếp theo đều
   dùng **cùng hợp đồng này**.
6. Bấm `owner` và đối chiếu địa chỉ với Alice. Nếu khác, bạn đã Deploy bằng account
   khác: có thể dùng account đó làm owner, nhưng để làm đúng bảng này hãy chọn Alice
   rồi Deploy một hợp đồng mới.

Optimizer là cách compiler tối ưu mã để cân bằng chi phí triển khai và chi phí
gọi hợp đồng. `200` là tham số ước lượng phục vụ tối ưu; không phải giới hạn 200 giao dịch.
Trong ô **Value** của Remix để **0 Wei**; bài này dùng coin giả trong hợp đồng,
không yêu cầu gửi ETH vào các hàm.

### Quy ước địa chỉ

Sao chép địa chỉ thực của 5 account Remix vào bảng ghi chú của bạn:

| Ký hiệu trong tài liệu | Vai trò | Account gợi ý |
|---|---|---|
| `A` | Alice, đồng thời là owner vì Alice Deploy | Account thứ nhất |
| `B` | Bob | Account thứ hai |
| `C` | Carol | Account thứ ba |
| `D` | Dave | Account thứ tư |
| `E` | Eve | Account thứ năm |

**A/B/C/D/E chỉ là ký hiệu hướng dẫn, không phải giá trị nhập vào ô `address`.**
Ví dụ `taoVi(A)` nghĩa là điền địa chỉ Alice dạng `0x...` vào hàm `taoVi`.
Không cần nhập cả chuỗi `taoVi(...)` vào ô địa chỉ. Tên hiển thị Alice/Bob trong
Remix giúp nhận biết account; hợp đồng nhận diện bằng địa chỉ, không bằng tên.

### Đăng ký và cấp coin

Giữ account đang chọn là **Alice** và làm lần lượt:

| Account thao tác | Hàm | Ý nghĩa |
|---|---|---|
| Alice | `taoVi(A)` | Đăng ký Alice |
| Alice | `taoVi(B)` | Đăng ký Bob |
| Alice | `taoVi(C)` | Đăng ký Carol |
| Alice | `taoVi(D)` | Đăng ký Dave |
| Alice | `taoVi(E)` | Đăng ký Eve |
| Alice | `capCoin(A, 1000000)` | Cấp **10.000 coin** cho Alice |

`taoVi` cho phép bất kỳ account nào đăng ký địa chỉ khác, nhưng không cho account
đó quyền chuyển tiền của địa chỉ được đăng ký. `capCoin` chỉ owner được gọi.
Các thao tác chuẩn bị **không làm tăng mã giao dịch chuyển tiền**.

Kiểm tra trước khi bắt đầu:

| Hàm đọc | Kết quả |
|---|---|
| `owner()` | Địa chỉ Alice |
| `soLuongVi()` | `5` |
| `soDu(A)` | `1000000`, tương đương 10.000 coin |
| `soDu(B)`, `soDu(C)`, `soDu(D)`, `soDu(E)` | Đều `0` |
| `tongCung()` | `1000000` |
| `soLuongGiaoDich()` | `0` |
| `soLuongSAR()` | `0` |
| `thoiGian()` | `0` |

<a id="cach-doc"></a>

## Cách thao tác và đọc kết quả

### Chọn account trước khi chuyển tiền

Hàm `chuyenTien` chỉ có **địa chỉ nhận** và **số tiền**. Người gửi là account
đang chọn trong ô **Account** của Remix.

Ví dụ dòng “Bob — `chuyenTien(C, 9000)`” yêu cầu chọn account Bob trước, rồi điền
địa chỉ Carol và số `9000`, sau đó bấm **Transact**. Nếu vẫn đứng ở Alice thì
đó sẽ thành Alice gửi Carol, làm sai toàn bộ dữ liệu demo tiếp theo.

### Đơn vị tiền

| Tiền cần chuyển | Số nhập trong Remix |
|---|---:|
| 1 coin | `100` |
| 10 coin | `1000` |
| 80 coin | `8000` |
| 90 coin | `9000` |
| 100 coin | `10000` |
| 400 coin | `40000` |
| 1.500 coin | `150000` |
| 10.000 coin | `1000000` |

Nhập số nguyên **không có dấu chấm hoặc dấu phẩy phân cách hàng nghìn**.
ETH hiển thị cạnh account là ETH trả gas của Remix VM, khác với số coin trong `soDu`.

### Đọc đánh giá

Sau mỗi lần chuyển thành công, gọi `phanTich(txId)` với mã trong bảng.
Hàm trả về `(diem, muc, lyDo[])`:

| Trường | Cách hiểu |
|---|---|
| `diem` | Tổng điểm AML, giới hạn 100 |
| `muc = 0` | THẤP, 0–29 điểm |
| `muc = 1` | TRUNG BÌNH, 30–59 điểm |
| `muc = 2` | CAO, 60–100 điểm |
| `lyDo[]` | Danh sách luật kích hoạt; mỗi mục có mã, điểm, giai đoạn và mô tả |

**Điểm từ 60 trở lên tạo SAR.** Luật kích hoạt không đồng nghĩa tự động tạo SAR,
và tạo SAR cũng không tự đóng băng ví. Một giao dịch có thể cộng điểm từ nhiều luật.

Trong `lyDo`, mã giai đoạn là `0 = Định danh đối tượng`, `1 = Placement`,
`2 = Layering`. Enum của giai đoạn và enum mức rủi ro là hai loại dữ liệu khác nhau.

### Đồng hồ mô phỏng

Mỗi giao dịch chuyển tiền thành công tự cộng 10 giây. Hàm `tangThoiGian(61)`
chỉ owner được gọi, giúp tách các tình huống để lịch sử ngắn hạn không chồng nhau.
**Chờ 61 giây ngoài đời không thay thế việc gọi hàm này.**
Đọc dữ liệu, tạo ví, cấp coin, đổi watchlist và đồng bộ không làm đồng hồ tiến thêm.

<a id="demo-0"></a>

## 0. Đối chiếu: giao dịch bình thường

**Mục đích:** minh họa một giao dịch chưa có dấu hiệu theo các luật hiện tại.

| Account | Hàm | Tiền thực | Mã giao dịch |
|---|---|---:|---:|
| Alice | `chuyenTien(B, 10000)` | 100 coin | 1 |

Gọi `phanTich(1)`:

```text
diem = 0
muc = 0
lyDo = []
```

`soLuongSAR()` bằng `0`. Có thể nói: “Giao dịch 100 coin này chưa thỏa điều kiện
của luật cảnh báo nào. Kết quả không có cảnh báo không phải chứng nhận tiền hợp pháp.”

<a id="demo-1"></a>

## 1. Giao dịch giá trị lớn — GIA_TRI_LON / LARGE_AMOUNT

**Mục đích:** một giao dịch đạt ngưỡng 1.000 coin trở lên, cộng 30 điểm.

| Account | Hàm | Tiền thực | Mã giao dịch |
|---|---|---:|---:|
| Alice | `chuyenTien(B, 150000)` | 1.500 coin | 2 |

Gọi `phanTich(2)`: `diem = 30`, `muc = 1`, có `GIA_TRI_LON` **+30**.
`soLuongSAR()` vẫn bằng `0` vì chưa đạt 60 điểm.

Lời giải thích: “Hệ thống dùng ngưỡng mô phỏng 1.000 coin. Khoản 1.500 coin
vượt ngưỡng nên được đánh dấu để xem xét, chưa đủ điểm lập SAR.”

<a id="demo-2"></a>

## 2. Chia nhỏ giao dịch — CHIA_NHO / STRUCTURING

**Chuẩn bị:** chọn Alice và gọi **`tangThoiGian(61)` một lần**.

| Account | Hàm | Tiền thực | Mã giao dịch | Điểm dự kiến |
|---|---|---:|---:|---:|
| Alice | `chuyenTien(B, 40000)` | 400 coin | 3 | 0 |
| Alice | `chuyenTien(B, 40000)` | 400 coin | 4 | 0 |
| Alice | `chuyenTien(B, 40000)` | 400 coin | 5 | 35 |

Gọi `phanTich(5)`: `diem = 35`, `muc = 1`, có `CHIA_NHO` **+35**.
Ba giao dịch ở giây 91, 101 và 111: từng khoản dưới 1.000 coin, tổng 1.200 coin
trong cửa sổ 60 giây. `soLuongSAR()` vẫn `0`.

Lời giải thích: “Xét riêng từng khoản 400 coin thì chưa lớn. Khi gom lịch sử,
hệ thống thấy ít nhất ba khoản nhỏ có tổng vượt 1.000 coin nên phát hiện dấu hiệu chia nhỏ.”

<a id="demo-3"></a>

## 3. Phân tán đến nhiều ví — PHAN_TAN / FAN_OUT

**Chuẩn bị:** chọn Alice và gọi **`tangThoiGian(61)` một lần**.

| Account | Hàm | Tiền thực | Mã giao dịch | Điểm dự kiến |
|---|---|---:|---:|---:|
| Alice | `chuyenTien(B, 1000)` | 10 coin | 6 | 0 |
| Alice | `chuyenTien(C, 1000)` | 10 coin | 7 | 0 |
| Alice | `chuyenTien(D, 1000)` | 10 coin | 8 | 20 |

Gọi `phanTich(8)`: `diem = 20`, `muc = 0`, có `PHAN_TAN` **+20**.
Alice gửi đến ba địa chỉ khác nhau trong 60 giây. Tổng mới 30 coin nên không
kích hoạt chia nhỏ theo ngưỡng tổng 1.000 coin. `soLuongSAR()` vẫn `0`.

Lời giải thích: “Luật này quan tâm số ví đích khác nhau, không đòi hỏi giao dịch lớn.”

<a id="demo-4"></a>

## 4. Tần suất chuyển tiền cao — TAN_SUAT / HIGH_FREQUENCY

**Chuẩn bị:** chọn Alice và gọi **`tangThoiGian(61)` một lần**.

| Account | Hàm | Tiền thực | Mã giao dịch | Điểm dự kiến |
|---|---|---:|---:|---:|
| Alice | `chuyenTien(B, 100)` | 1 coin | 9 | 0 |
| Alice | `chuyenTien(B, 100)` | 1 coin | 10 | 0 |
| Alice | `chuyenTien(B, 100)` | 1 coin | 11 | 0 |
| Alice | `chuyenTien(B, 100)` | 1 coin | 12 | 0 |
| Alice | `chuyenTien(B, 100)` | 1 coin | 13 | 20 |

Gọi `phanTich(13)`: `diem = 20`, `muc = 0`, có `TAN_SUAT` **+20**.
Năm lần gửi nằm ở giây 273–313, chỉ cách nhau tổng cộng 40 giây.
`soLuongSAR()` vẫn `0`.

Lời giải thích: “Cùng một người gửi thực hiện năm lần chuyển trong 60 giây.
Chuyển cùng một ví nhận vẫn có thể có tần suất cao; không cần phân tán đến nhiều ví.”

<a id="demo-5"></a>

## 5. Nhận rồi chuyển tiếp nhanh — CHUYEN_TIEP_NHANH / PASS_THROUGH

**Chuẩn bị:** chọn Alice và gọi **`tangThoiGian(61)` một lần**.

| Account | Hàm | Tiền thực | Mã giao dịch | Điểm dự kiến |
|---|---|---:|---:|---:|
| Alice | `chuyenTien(B, 10000)` | 100 coin | 14 | 0 |
| **Bob** | `chuyenTien(C, 9000)` | 90 coin | 15 | 35 |

**Nhớ đổi Account từ Alice sang Bob ở dòng thứ hai.**
Gọi `phanTich(15)`: `diem = 35`, `muc = 1`, có `CHUYEN_TIEP_NHANH` **+35**.
Bob nhận 100 coin rồi gửi 90 coin sau 10 giây. Tỷ lệ chuyển tiếp là 90%, đạt
điều kiện ít nhất 80% tổng tiền vừa nhận. `soLuongSAR()` vẫn `0`.

Lời giải thích: “Đây là quan hệ giữa khoản vừa nhận và khoản gửi đi trong thời
gian ngắn. Hệ thống chưa chứng minh đó là cùng một lượng coin cụ thể.”

<a id="demo-6"></a>

## 6. Vòng tiền quay về ví ban đầu — VONG_TRON / ROUND_TRIP

**Chuẩn bị:** đổi về Alice và gọi **`tangThoiGian(61)` một lần**.

```text
Alice --100 coin--> Bob --90 coin--> Carol --80 coin--> Alice
```

| Account | Hàm | Tiền thực | Mã giao dịch | Điểm dự kiến |
|---|---|---:|---:|---:|
| Alice | `chuyenTien(B, 10000)` | 100 coin | 16 | 0 |
| **Bob** | `chuyenTien(C, 9000)` | 90 coin | 17 | 35 |
| **Carol** | `chuyenTien(A, 8000)` | 80 coin | 18 | 70 |

Gọi `phanTich(18)`:

```text
diem = 70
muc = 2
CHUYEN_TIEP_NHANH: +35
VONG_TRON:        +35
```

Carol vừa nhận 90 coin và chuyển 80 coin, vượt ngưỡng chuyển tiếp 80%. Giao dịch cuối còn
khép đường đi theo thời gian Alice → Bob → Carol → Alice, nên cộng thêm 35 điểm.
`soLuongSAR()` lúc này là **1**. Gọi `baoCaoSAR(0)` và `layLyDoSAR(1)` để xem.

Lời giải thích: “Một giao dịch có thể kích hoạt nhiều luật. 35 điểm chuyển tiếp
nhanh cộng 35 điểm vòng tròn thành 70 điểm, đủ tạo báo cáo đáng ngờ.”

<a id="demo-7"></a>

## 7. Ví thuộc watchlist — VI_THEO_DOI / WATCHLIST

### Đổi chính sách và đồng bộ

Chọn **Alice, owner**, rồi làm đúng thứ tự:

| Hàm | Kết quả dự kiến |
|---|---|
| `doiTheoDoi(A)` | Bật watchlist cho Alice |
| `viTheoDoi(A)` | `true` |
| `daDongBoLanTruyen()` | `0` ngay sau khi đổi watchlist |
| `soLuongGiaoDich()` | `18` |
| `capNhatLanTruyen(100)` | Đồng bộ đủ 18 giao dịch trong một lần |
| `daDongBoLanTruyen()` | `18`, bằng số giao dịch hiện có |

`doiTheoDoi` là **bật/tắt**: chỉ gọi một lần ở đây. Gọi lần hai sẽ tắt watchlist.
Đồng bộ phát lại quan hệ F1/F2 theo watchlist mới, không tạo giao dịch chuyển tiền
hay sửa SAR cũ. Chưa đồng bộ xong thì chuyển tiền sẽ bị chặn.

### Minh họa giữ nguyên đánh giá cũ

Gọi `phanTich(1)`: vẫn **0 điểm** dù Alice hiện bị theo dõi.
`phanTich(18)` vẫn **70 điểm**, `soLuongSAR()` vẫn **1**.
`layPhienDanhGia(1)` trả `1`, còn `phienTheoDoi()` hiện là `2`.

Lời giải thích: “Điểm đã được lưu tại thời điểm ghi nhận. Thay đổi watchlist
không viết lại đánh giá của giao dịch cũ.”

### Tạo giao dịch mới của ví theo dõi

Vẫn chọn Alice, gọi **`tangThoiGian(61)` một lần**, rồi:

| Account | Hàm | Tiền thực | Mã giao dịch | Điểm dự kiến |
|---|---|---:|---:|---:|
| Alice | `chuyenTien(D, 100)` | 1 coin | 19 | 60 |

Gọi `phanTich(19)`: `diem = 60`, `muc = 2`, có `VI_THEO_DOI` **+60**.
`soLuongSAR()` tăng thành **2**. `layPhienDanhGia(19)` trả `2`.

Lời giải thích: “Khoản tiền chỉ 1 coin nhưng người gửi nằm trong watchlist,
nên giao dịch mới được chấm 60 điểm và lập SAR.”

<a id="demo-8"></a>

## 8. Lan truyền rủi ro — LAN_TRUYEN_RUI_RO / TAINT_PROPAGATION

**Không tăng thời gian và không đổi watchlist ở phần này.**
Alice vẫn bị theo dõi. Dave vừa nhận trực tiếp từ Alice ở giao dịch 19.
Eve chưa nhận tiền trực tiếp từ Alice, nên dùng Eve để minh họa F2 rõ ràng.

```text
Alice [watchlist] --1 coin--> Dave [F1] --1 coin--> Eve [F2] --1 coin--> Bob
                    TX19                 TX20                TX21
```

| Account | Hàm | Tiền thực | Mã giao dịch | Điểm dự kiến |
|---|---|---:|---:|---:|
| **Dave** | `chuyenTien(E, 100)` | 1 coin | 20 | 75 |
| **Eve** | `chuyenTien(B, 100)` | 1 coin | 21 | 55 |

**F1 — gọi `phanTich(20)`:**

```text
LAN_TRUYEN_RUI_RO: +40  (người gửi Dave có liên hệ trực tiếp với Alice)
CHUYEN_TIEP_NHANH: +35  (vừa nhận 1 coin, gửi tiếp 1 coin)
Tổng: 75 điểm, mức CAO, tạo SAR
```

**F2 — gọi `phanTich(21)`:**

```text
LAN_TRUYEN_RUI_RO: +20  (người gửi Eve liên hệ với Alice qua Dave)
CHUYEN_TIEP_NHANH: +35  (vừa nhận 1 coin, gửi tiếp 1 coin)
Tổng: 55 điểm, mức TRUNG BÌNH, không tạo SAR mới
```

`soLuongSAR()` là **3**, không phải 4. Luật lan truyền chấm cho **người gửi**
của giao dịch đang xét, nên cần Eve gửi tiếp ở giao dịch 21 để thấy điểm F2.
F1 và F2 là hai mức của cùng **một luật**, không phải hai luật riêng.

Lời giải thích: “Dave và Eve không nằm trong watchlist. Hệ thống dựa vào lịch sử
chuyển tiền đúng thứ tự để xác định quan hệ trực tiếp và gián tiếp với Alice.”

<a id="tong-ket"></a>

## Tổng kết để chụp màn hình và đối chiếu

### Đủ 8 luật

| Luật Solidity | Tên tiếng Anh tương ứng | Giao dịch minh họa | Tổng điểm giao dịch |
|---|---|---:|---:|
| `GIA_TRI_LON` | LARGE_AMOUNT | 2 | 30 |
| `CHIA_NHO` | STRUCTURING | 5 | 35 |
| `PHAN_TAN` | FAN_OUT | 8 | 20 |
| `TAN_SUAT` | HIGH_FREQUENCY | 13 | 20 |
| `CHUYEN_TIEP_NHANH` | PASS_THROUGH | 15 | 35 |
| `VONG_TRON` | ROUND_TRIP | 18 | 70, gồm cả chuyển tiếp nhanh |
| `VI_THEO_DOI` | WATCHLIST | 19 | 60 |
| `LAN_TRUYEN_RUI_RO` | TAINT_PROPAGATION | 20 / 21 | 75 / 55, gồm cả chuyển tiếp nhanh |

Các mã Solidity dùng tên tiếng Việt không dấu; đó là các luật tương ứng trong
phiên bản API tiếng Anh, không phải các luật bổ sung.

### Đối chiếu toàn bộ giao dịch

| TX | Giây mô phỏng | Điểm | TX | Giây mô phỏng | Điểm | TX | Giây mô phỏng | Điểm |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 0 | 8 | 202 | 20 | 15 | 394 | 35 |
| 2 | 20 | 30 | 9 | 273 | 0 | 16 | 465 | 0 |
| 3 | 91 | 0 | 10 | 283 | 0 | 17 | 475 | 35 |
| 4 | 101 | 0 | 11 | 293 | 0 | 18 | 485 | 70 |
| 5 | 111 | 35 | 12 | 303 | 0 | 19 | 556 | 60 |
| 6 | 182 | 0 | 13 | 313 | 20 | 20 | 566 | 75 |
| 7 | 192 | 0 | 14 | 384 | 0 | 21 | 576 | 55 |

### Ba báo cáo SAR

| Hàm đọc báo cáo | sarId | txId | Điểm | Hàm đọc lý do |
|---|---:|---:|---:|---|
| `baoCaoSAR(0)` | 1 | 18 | 70 | `layLyDoSAR(1)` |
| `baoCaoSAR(1)` | 2 | 19 | 60 | `layLyDoSAR(2)` |
| `baoCaoSAR(2)` | 3 | 20 | 75 | `layLyDoSAR(3)` |

Mảng `baoCaoSAR` bắt đầu từ **index 0**, nhưng `sarId` bắt đầu từ **1**.
Tham số `layLyDoSAR` là **sarId**, không phải txId.
Tương tự, `cacGiaoDich(0)` là giao dịch số 1, còn `phanTich(1)` dùng trực tiếp txId.

Trong báo cáo, `muc = 2` là CAO, `trangThai = CHO_XU_LY` là chờ xem xét.
Hợp đồng không tự kết luận người gửi phạm tội và không tự đóng băng vì có SAR.

### Trạng thái cuối

| Hàm đọc | Kết quả |
|---|---|
| `soLuongVi()` | `5` |
| `soLuongGiaoDich()` | `21` |
| `soLuongSAR()` | `3` |
| `thoiGian()` | `576` giây |
| `daDongBoLanTruyen()` | `21` |
| `phienTheoDoi()` | `2` |
| `tongCung()` | `1000000` đơn vị = 10.000 coin |
| `soDu(A)` | `704400` đơn vị = 7.044 coin |
| `soDu(B)` | `283600` đơn vị = 2.836 coin |
| `soDu(C)` | `11000` đơn vị = 110 coin |
| `soDu(D)` | `1000` đơn vị = 10 coin |
| `soDu(E)` | `0` |
| `kiemTraChuoi()` | `true`, thông báo hash-chain và thời gian hợp lệ |

Tổng số dư vẫn bằng tổng coin đã cấp. `kiemTraChuoi()` kiểm tra liên kết hash
và thứ tự thời gian; nó không tự phát lại toàn bộ cấp coin để đối chiếu số dư.

### Truy vết đường đi

Gọi `timDuongDi(D, B)` bằng địa chỉ Dave và Bob. Kết quả dự kiến:

```text
[20, 21]
Dave --TX20--> Eve --TX21--> Bob
```

Đây là đường liên hệ giao dịch theo thời gian, không chứng minh chính xác cùng
một lượng coin đã đi qua cả hai giao dịch.

<a id="dong-bang"></a>

## Phần bổ sung: đóng băng, phân quyền và giao dịch bị từ chối

Thực hiện **sau khi đã đối chiếu trạng thái cuối**, để không làm sai dữ liệu phần chính.
Các giao dịch cố tình thất bại dưới đây không tạo TX mới, không tiến đồng hồ hay tạo SAR.

### Đóng băng cả chiều gửi và nhận

| Account | Hàm | Kết quả dự kiến |
|---|---|---|
| Alice | `doiDongBang(B)` | Bob bị đóng băng |
| Bất kỳ | `viDongBang(B)` | `true` |
| **Bob** | `chuyenTien(A, 100)` | Bị từ chối: `Vi gui dang dong bang.` |
| **Alice** | `chuyenTien(B, 100)` | Bị từ chối: `Vi nhan dang dong bang.` |
| Alice | `doiDongBang(B)` | Mở khóa Bob |
| Bất kỳ | `viDongBang(B)` | `false` |

`doiDongBang` là bật/tắt; gọi lại sẽ mở khóa. Đọc lại `soLuongGiaoDich` vẫn `21`
và `soLuongSAR` vẫn `3`. Không cần tạo thêm giao dịch thành công ở phần này.

### Chỉ owner được cấp coin

Chọn **Bob**, gọi `capCoin(A, 100)`. Kết quả: **`Chi owner duoc thuc hien.`**
Đây là thất bại có chủ đích để chứng minh phân quyền. Chọn Alice mới có quyền
cấp coin; không cần cấp thêm ở đây vì sẽ làm thay đổi tổng cung dùng trong bảng đối chiếu.

### Không đủ số dư

Chọn **Eve**, gọi `chuyenTien(B, 100)`. Eve đang có 0 coin nên giao dịch bị từ
chối với `Vi gui khong du so du.`. `phanTich(22)` không có kết quả vì không có TX22.
EVM revert thay đổi của giao dịch thất bại; phí gas của lời gọi thất bại vẫn có
thể bị tiêu hao, dù số coin mô phỏng không thay đổi.

<a id="xu-ly-loi"></a>

## Làm lại demo từ đầu và xử lý lỗi thường gặp

### Bắt đầu lại

1. Chọn account Alice **trước khi Deploy** để Alice là owner.
2. Bấm Deploy tạo hợp đồng mới; mở đúng instance mới trong `Deployed Contracts`.
3. Kiểm tra `owner`, `soLuongVi = 0`, `soLuongGiaoDich = 0`, `soLuongSAR = 0`.
4. Tạo lại 5 ví, cấp coin cho Alice và làm từ phần 0.

Không cần Compile lại nếu không sửa code. Nếu dùng Reset của Remix VM thì sau
đó vẫn cần Deploy và chuẩn bị lại dữ liệu. Không chỉ xóa màn hình console rồi
chạy tiếp: xóa output không xóa trạng thái hợp đồng. Cũng không nên trộn thao tác
giữa instance cũ và mới.

### Bảng lỗi

| Biểu hiện | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `Chi owner duoc thuc hien.` | Account đang chọn không phải owner | Bấm `owner`, đối chiếu địa chỉ rồi chọn đúng Account. Nếu owner là Bob, hợp đồng đã được Deploy bằng Bob. |
| `Vi da ton tai.` | Đăng ký cùng địa chỉ lần nữa trên cùng hợp đồng | Không gọi `taoVi` lặp; nếu làm lại toàn bộ thì Deploy instance mới. |
| `Vi gui chua ton tai.` / `Vi nhan chua ton tai.` | Chưa đăng ký hoặc đang thao tác nhầm instance | Kiểm tra `viTonTai(address)` và địa chỉ hợp đồng. |
| `Vi gui khong du so du.` | Sai account gửi hoặc nhập sai đơn vị tiền | Đọc `soDu` của người gửi; nhớ 1 coin = 100 đơn vị. |
| `Can capNhatLanTruyen.` | Watchlist vừa đổi nhưng cache chưa đồng bộ đủ | Gọi `capNhatLanTruyen(100)` đến khi hai bộ đếm bằng nhau. |
| `Dong bo tu 1 den 100.` | Số lượng đồng bộ ngoài giới hạn | Nhập `100`; dữ liệu nhiều hơn thì gọi nhiều lần. |
| `Khong tim thay giao dich.` | txId chưa tồn tại, dùng 0 hoặc có giao dịch trước bị revert | Đọc `soLuongGiaoDich`; `phanTich` dùng ID từ 1. |
| `Khong tim thay SAR.` | Dùng txId/index thay cho sarId hoặc chưa có SAR | Đọc `soLuongSAR`; `layLyDoSAR` dùng sarId từ 1. |
| Lỗi `address` khi nhập tham số | Nhập A/B hoặc tên Alice thay cho địa chỉ | Dán địa chỉ `0x...` thực đã sao chép từ account. |
| Điểm khác bảng | Quên đổi Account, gọi thừa giao dịch, quên tăng đồng hồ hoặc còn watchlist từ trước | Đối chiếu TX, thời gian, account và watchlist; nếu dữ liệu đã khác thì bắt đầu lại. |
| Hết gas / triển khai thất bại | Gas Limit chưa đủ, chưa bật optimizer hoặc khác compiler | Chọn 0.8.20, optimizer runs=200; dùng ước lượng gas hoặc tăng Gas Limit phù hợp. Đọc reason cụ thể trước khi kết luận do gas. |

Thông báo gợi ý tăng gas trong console có thể là thông báo chung. Nếu reason là
`Chi owner duoc thuc hien.`, tăng gas không cấp quyền owner cho account đang chọn.

Nếu một giao dịch đã thành công, **không bấm lại chỉ để xem output**: dùng
`phanTich(txId)` để đọc. Bấm chuyển tiền lại sẽ tạo TX mới và làm lệch mã trong tài liệu.

<a id="thuyet-trinh"></a>

## Lời dẫn gợi ý và phạm vi kiểm chứng

Có thể trình bày theo thứ tự:

1. “Đây là hợp đồng mô phỏng coin và tám luật AML. Account Deploy là owner;
   account đang chọn là người gửi khi chuyển tiền.”
2. “Em tạo một giao dịch bình thường để đối chiếu, rồi minh họa ngưỡng tiền lớn,
   chia nhỏ, phân tán và tần suất cao.”
3. “Tiếp theo là nhận rồi chuyển tiếp nhanh, sau đó khép vòng về ví ban đầu.
   Giao dịch vòng đạt 70 điểm và tạo SAR.”
4. “Khi đưa Alice vào watchlist, hệ thống đồng bộ lịch sử theo từng đợt. Điểm
   giao dịch cũ không bị ghi đè; giao dịch mới của Alice được chấm 60 điểm.”
5. “Dave và Eve không có tên trong watchlist, nhưng có liên hệ trực tiếp F1 và
   gián tiếp F2. Luật này cộng 40 hoặc 20 điểm, có thể kết hợp với chuyển tiếp nhanh.”
6. “Kết thúc có 21 giao dịch, ba báo cáo SAR, đủ tám luật đã được minh họa và
   chuỗi hash hợp lệ. SAR là cảnh báo để xem xét, không chứng minh rửa tiền.”

Luồng chính của tài liệu đã được chạy trên EVM cục bộ với Solidity 0.8.20,
optimizer runs=200: đối chiếu điểm của cả 21 giao dịch, thời gian, số dư cuối,
SAR gắn TX18/TX19/TX20, đường đi `[20, 21]`, đánh giá cũ sau đổi watchlist và
kết quả kiểm tra chuỗi. Đây là kiểm chứng logic bằng EVM cục bộ; không phải ghi
nhận một buổi bấm thủ công trên giao diện Remix.

Xem thêm [hướng dẫn kỹ thuật Solidity](SOLIDITY_GUIDE.md),
[mã hợp đồng](AMLCore.sol) và [bộ kiểm thử EVM](test_solidity_aml.py).
