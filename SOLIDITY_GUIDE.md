# AMLCore.sol — chạy và kiểm thử trên Remix

**Để trình diễn từng bước:** mở [kịch bản demo đầy đủ 8 luật trên Remix](KICH_BAN_DEMO_SOLIDITY.md).
Tài liệu có một luồng liên tục trên cùng hợp đồng, account cho từng thao tác,
tham số nhập, điểm dự kiến, SAR, truy vết và cách xử lý lỗi.

Hợp đồng mô phỏng giữ 8 luật AML và trọng số cũ. Hai thay đổi chính là giảm
chi phí duyệt lịch sử trong `chuyenTien` và lưu đánh giá AML cho từng giao dịch.
File Python và demo 8 luật Python không thay đổi trong lần sửa này.

## Biên dịch và triển khai

1. Mở `AMLCore.sol` trong Remix, chọn Solidity **0.8.20**.
2. Bật **Optimization**, đặt **runs = 200**, rồi Compile.
3. Trong Deploy & Run Transactions, chọn Remix VM và Deploy `AMLCore`.
4. Account triển khai là `owner`, có quyền cấp coin, đổi watchlist, đóng băng và tăng thời gian mô phỏng.

Nếu đã triển khai phiên bản trước, cần triển khai hợp đồng mới để sử dụng bản sửa.
Code trong file không tự cập nhật hợp đồng đã tồn tại; dữ liệu phiên cũ không tự chuyển sang phiên mới.

## Đơn vị tiền và tài khoản

- `taoVi(address)`: đăng ký địa chỉ. Không sinh private key; sử dụng tài khoản Remix có sẵn.
- `capCoin(address, amount)`: owner cấp coin giả.
- **1 coin = 100 đơn vị**. Nhập `10000` là 100 coin; nhập `100000` là 1.000 coin.
- `chuyenTien(receiver, amount)`: chuyển từ account đang được chọn trong Remix.
- Muốn chuyển từ Bob, phải đổi Account sang địa chỉ Bob trước khi gọi.
- Mỗi lần chuyển tiền thành công tăng đồng hồ logic 10 giây. `tangThoiGian(seconds)`
  cộng thêm giây; đây là đồng hồ mô phỏng, không phải thời gian thực Ethereum.

## Bước mới khi thay đổi watchlist

`doiTheoDoi(address)` vẫn bật/tắt watchlist, nhưng khởi tạo một phiên chính sách
mới. Hợp đồng cần phát lại lịch sử cho phiên này để tính lại khoảng cách F1/F2.
Việc phát lại diễn ra theo thứ tự giao dịch, theo từng đợt tối đa 100 giao dịch.

Sau khi gọi `doiTheoDoi`:

1. Đọc `soLuongGiaoDich` và `daDongBoLanTruyen`.
2. Nếu hai số chưa bằng nhau, gọi **`capNhatLanTruyen(100)`**.
3. Lặp lại đến khi `daDongBoLanTruyen == soLuongGiaoDich`, rồi chuyển tiền tiếp.

Ví dụ: lịch sử có 230 giao dịch thì cần 3 lần gọi, lần lượt xử lý 100, 100 và 30.
Nếu chưa có giao dịch thì không cần gọi đồng bộ. Mọi account đều có thể gọi hàm
đồng bộ; việc này không cấp quyền sửa watchlist hay số dư. Tham số phải từ 1 đến 100.
Gọi khi đã đồng bộ hết là an toàn và không tạo thêm SAR.

Trong thời gian chưa đồng bộ xong, `chuyenTien` bị chặn với thông báo
`Can capNhatLanTruyen.` để tránh chấm điểm trên trạng thái thiếu dữ liệu.
Nếu đổi watchlist lần nữa giữa quá trình đồng bộ, phiên mới bắt đầu lại từ đầu.
Thay đổi watchlist thường xuyên sẽ cần nhiều công việc đồng bộ; nên gom các lần
thay đổi trước khi bắt đầu đồng bộ. Đồng bộ không tiến đồng hồ, không chuyển tiền,
không sửa đánh giá cũ và không sinh lại SAR cho lịch sử.

## Đánh giá lịch sử không thay đổi

`phanTich(txId)` giữ nguyên chữ ký hàm và cấu trúc trả về:

```text
(diem, muc, lyDo[])
```

Hàm hiện **đọc đánh giá đã lưu lúc giao dịch được ghi nhận**, thay vì tính lại
bằng watchlist hiện tại. Điểm, mức, mã luật, điểm từng luật, giai đoạn và mô tả
được lưu cho mọi giao dịch, kể cả giao dịch không có SAR.

`layPhienDanhGia(txId)` cho biết phiên watchlist dùng cho đánh giá đó.
`phienTheoDoi` là phiên hiện tại. Đổi watchlist hay đồng bộ không ghi đè đánh giá
cũ, không đổi SAR đã phát hành và không tạo SAR trùng lặp cho giao dịch cũ.

Ví dụ minh họa:

1. Đăng ký Alice, Bob và cấp coin cho Alice.
2. Alice gửi Bob 1 coin: `phanTich(1)` trả 0 điểm.
3. Owner gọi `doiTheoDoi(Alice)` rồi `capNhatLanTruyen(100)`.
4. `phanTich(1)` **vẫn trả 0 điểm**.
5. Alice gửi Bob thêm 1 coin: giao dịch mới có luật `VI_THEO_DOI`, +60 điểm và tạo SAR.

## Cách giảm chi phí gas

- Các luật trong cửa sổ 60 giây tìm điểm bắt đầu bằng cách duyệt ngược và dừng
  ngay khi gặp giao dịch quá cũ. Các mảng tạm chỉ chứa phần lịch sử đó.
- Phát hiện vòng tròn vẫn duyệt phần lịch sử theo chiều thời gian tăng, giữ
  đúng điều kiện đường đi của bản cũ.
- Vì mỗi giao dịch tăng ít nhất 10 giây, cửa sổ chỉ có tối đa 6 giao dịch trước
  đó cùng giao dịch hiện tại; không phải quét toàn bộ sổ cái để xử lý các luật này.
- Khoảng cách F1/F2 được cập nhật bằng số lượng thao tác cố định sau từng giao
  dịch. Khi chấm điểm, cache chỉ chứa các giao dịch trước giao dịch hiện tại.
- Khi đổi watchlist, phát lại theo đợt giúp tránh một lần gọi phải xử lý toàn
  bộ lịch sử. Khoảng cách được đặt lại theo phiên để không giữ taint từ watchlist cũ.

Chi phí lưu giao dịch, đánh giá và SAR vẫn tồn tại, và thay đổi tùy luật kích
hoạt. Việc đo một mẫu ổn định không chứng minh mọi giao dịch có cùng gas.
`timDuongDi()` và `kiemTraChuoi()` vẫn đọc toàn bộ lịch sử khi được gọi riêng;
hai hàm này không nằm trong luồng chuyển tiền và có thể cần phân trang cho dữ liệu lớn.
`kiemTraChuoi()` kiểm tra hash-chain và thời gian, không phát lại việc cấp coin
để kiểm chứng toàn bộ số dư như phiên bản Python.

## Kiểm thử tự động trên EVM cục bộ

[`test_solidity_aml.py`](test_solidity_aml.py) dùng `unittest`, Web3 và eth-tester
với PyEVM. Không gửi giao dịch đến mạng thật và không cần ETH thật.

Các công cụ kiểm thử tùy chọn, không phải dependency của demo Python:

```powershell
python -m pip install web3 "eth-tester[py-evm]"
# Cài solc 0.8.20 riêng, rồi chỉ đường dẫn tới executable:
$env:AML_SOLC_PATH = 'C:\tools\solc.exe'
python -X utf8 -m unittest test_solidity_aml -v
```

Nếu cài công cụ bằng `pip --target`, đặt `AML_TEST_DEPS` trỏ đến thư mục đó.
Nếu thiếu công cụ, bộ kiểm thử Solidity báo **SKIP**, không phải PASS.

Phạm vi kiểm thử gồm đủ 8 luật và cả F1/F2, biên 60/61 giây, giới hạn điểm,
SAR, quyền quản trị, đóng băng hai chiều, giao dịch bị revert, đánh giá bất biến,
đồng bộ nhiều đợt, xóa watchlist, đổi phiên giữa lúc đồng bộ, thứ tự thời gian,
kích thước mã chạy và gas khi lịch sử tăng từ 20 đến 160 giao dịch.

Kết quả đã chạy ngày 14/12/2026 trên Solidity 0.8.20 và EVM cục bộ:

| Kiểm chứng | Kết quả |
|---|---|
| Bộ Solidity | 11 kiểm thử đạt, 0 lỗi. |
| Hai bộ Python hiện có | 39 kiểm thử đạt, 0 lỗi. |
| Chạy kết hợp | **50 đạt, 0 lỗi**, thêm 39 subtest đạt. |
| Mã chạy, không optimizer | 24.479 byte, dưới giới hạn 24.576 byte nhưng còn ít dư địa. |
| Mã chạy, optimizer runs=200 | 14.906 byte. |
| Gas của mẫu chuyển tiền sau 20 / 80 / 160 giao dịch | 498.367 / 498.367 / 498.367 gas. |

Mẫu đo gas có một ví theo dõi không liên quan và nhiều giao dịch 1 coin từ cùng
một nguồn đến cùng một đích, sau giai đoạn khởi tạo. Đây là phép kiểm tra tăng
trưởng chi phí theo lịch sử cho mẫu đó, không phải mức gas cố định cho mọi luồng.
Các bộ công cụ kiểm thử được cài vào thư mục tạm riêng, không thêm dependency
vào các chương trình Python của dự án. Nên dùng optimizer vì bản không tối ưu
còn ít dư địa; thay đổi compiler hoặc thêm tính năng cần kiểm tra lại kích thước.

Đây vẫn là mô hình học thuật với coin giả. Điểm AML không chứng minh hành vi
rửa tiền. `msg.sender` là bên gọi trực tiếp và có thể là contract; không nên mô
tả mọi lời gọi là chữ ký ECDSA của chính người dùng cuối. EVM tự revert toàn
bộ thay đổi khi giao dịch thất bại, gồm số dư, cache, đánh giá, SAR và events.
