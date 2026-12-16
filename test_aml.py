"""Bộ kiểm thử tự động cho lõi Blockchain + AML (aml_core.py).

Chạy bằng pytest:        python -m pytest test_aml.py -v
Hoặc chạy trực tiếp:      python test_aml.py

Mỗi test dựng một AMLCore riêng (độ khó PoW = 1 cho nhanh) để độc lập nhau.
"""

from decimal import Decimal

from aml_core import AMLCore, GIAI_DOAN_RUA_TIEN


def he_moi():
    """Hệ thống mới, độ khó PoW thấp để test chạy nhanh."""
    return AMLCore(do_kho=1)


def _nem_loi(ham, *args, **kwargs):
    """Trả True nếu ham(...) ném ValueError."""
    try:
        ham(*args, **kwargs)
    except ValueError:
        return True
    return False


def _ma_ly_do(danh_gia):
    """Tập mã quy tắc đã bật trong một kết quả phân tích."""
    return {bo[0] for bo in danh_gia["ly_do"]}


# ---------------------------------------------------------------------------
# 1. Blockchain cơ bản
# ---------------------------------------------------------------------------

def test_genesis_va_chuoi_hop_le_ban_dau():
    he = he_moi()
    assert len(he.chuoi) == 1                 # chỉ có genesis
    assert he.chuoi[0]["transactions"][0]["loai"] == "GENESIS"
    hop_le, _ = he.kiem_tra_chuoi()
    assert hop_le


def test_tao_vi_va_chong_trung_ten():
    he = he_moi()
    he.tao_vi("Alice")
    assert "Alice" in he.so_du
    assert he.so_du["Alice"] == Decimal("0.00")
    assert "Alice" in he.khoa_cong_khai
    assert _nem_loi(he.tao_vi, "Alice")        # tạo trùng -> lỗi


def test_cap_coin_tang_so_du():
    he = he_moi()
    he.tao_vi("Alice")
    he.cap_coin("Alice", "500.00")
    assert he.so_du["Alice"] == Decimal("500.00")


def test_chuyen_tien_cap_nhat_so_du_va_co_chu_ky():
    he = he_moi()
    he.tao_vi("Alice")
    he.tao_vi("Bob")
    he.cap_coin("Alice", "500.00")
    tx = he.chuyen_tien("Alice", "Bob", "200.00")
    assert he.so_du["Alice"] == Decimal("300.00")
    assert he.so_du["Bob"] == Decimal("200.00")
    assert tx["signature"]                     # có chữ ký ECDSA
    assert he.kiem_tra_chuoi()[0]


# ---------------------------------------------------------------------------
# 2. Ràng buộc giao dịch
# ---------------------------------------------------------------------------

def test_khong_du_so_du_bi_tu_choi():
    he = he_moi()
    he.tao_vi("Alice")
    he.tao_vi("Bob")
    he.cap_coin("Alice", "100.00")
    assert _nem_loi(he.chuyen_tien, "Alice", "Bob", "200.00")


def test_khong_tu_gui_chinh_minh():
    he = he_moi()
    he.tao_vi("Alice")
    he.cap_coin("Alice", "100.00")
    assert _nem_loi(he.chuyen_tien, "Alice", "Alice", "10.00")


def test_dong_bang_chan_ben_gui():
    he = he_moi()
    he.tao_vi("Alice")
    he.tao_vi("Bob")
    he.cap_coin("Alice", "100.00")
    he.doi_dong_bang("Alice")
    assert _nem_loi(he.chuyen_tien, "Alice", "Bob", "10.00")


def test_dong_bang_chan_ben_nhan():
    """Đóng băng 2 chiều: ví bị đóng băng cũng không nhận được tiền."""
    he = he_moi()
    he.tao_vi("Alice")
    he.tao_vi("Bob")
    he.cap_coin("Alice", "100.00")
    he.doi_dong_bang("Bob")
    assert _nem_loi(he.chuyen_tien, "Alice", "Bob", "10.00")


def test_chong_double_spend_trong_mempool():
    he = he_moi()
    for ten in ("X", "Y", "Z"):
        he.tao_vi(ten)
    he.cap_coin("X", "100.00")
    he.chuyen_tien("X", "Y", "80.00", tu_dong_dao=False)      # vào mempool
    # Còn dự kiến 20 coin, không thể gửi thêm 80 nữa.
    assert _nem_loi(he.chuyen_tien, "X", "Z", "80.00", tu_dong_dao=False)


# ---------------------------------------------------------------------------
# 3. Tính toàn vẹn & chống giả mạo
# ---------------------------------------------------------------------------

def test_phat_hien_gia_mao_giao_dich():
    he = he_moi()
    he.tao_vi("Alice")
    he.tao_vi("Bob")
    he.cap_coin("Alice", "500.00")
    tx = he.chuyen_tien("Alice", "Bob", "100.00")
    assert he.kiem_tra_chuoi()[0] is True
    he.gia_mao_giao_dich(tx["tx_id"], "999.00")               # sửa lén
    assert he.kiem_tra_chuoi()[0] is False                    # phải phát hiện


# ---------------------------------------------------------------------------
# 4. Các quy tắc AML
# ---------------------------------------------------------------------------

def test_quy_tac_gia_tri_lon():
    he = he_moi()
    he.tao_vi("Alice")
    he.tao_vi("Bob")
    he.cap_coin("Alice", "5000.00")
    tx = he.chuyen_tien("Alice", "Bob", "1500.00")
    danh_gia = he.phan_tich(tx)
    assert "GIA_TRI_LON" in _ma_ly_do(danh_gia)
    assert danh_gia["diem"] >= 30


def test_quy_tac_vi_theo_doi_va_tu_dong_lap_sar():
    he = he_moi()
    he.tao_vi("Xau")
    he.tao_vi("Bob")
    he.cap_coin("Xau", "500.00")
    he.doi_theo_doi("Xau")
    tx = he.chuyen_tien("Xau", "Bob", "50.00")
    danh_gia = he.phan_tich(tx)
    assert "VI_THEO_DOI" in _ma_ly_do(danh_gia)
    assert danh_gia["diem"] >= 60
    assert danh_gia["muc"] == "CAO"
    assert len(he.bao_cao_sar) == 1                           # SAR tự lập
    assert he.bao_cao_sar[0]["tx_id"] == tx["tx_id"]


def test_quy_tac_chia_nho():
    he = he_moi()
    he.tao_vi("Nguon")
    for i in range(1, 4):
        he.tao_vi(f"Nhan{i}")
    he.cap_coin("Nguon", "5000.00")
    he.chuyen_tien("Nguon", "Nhan1", "400.00")
    he.chuyen_tien("Nguon", "Nhan2", "400.00")
    tx = he.chuyen_tien("Nguon", "Nhan3", "400.00")          # khoản nhỏ thứ 3
    danh_gia = he.phan_tich(tx)
    assert "CHIA_NHO" in _ma_ly_do(danh_gia)


def test_quy_tac_vong_tron():
    he = he_moi()
    for ten in ("A", "B", "C"):
        he.tao_vi(ten)
    he.cap_coin("A", "1000.00")
    he.chuyen_tien("A", "B", "300.00")
    he.chuyen_tien("B", "C", "280.00")
    tx = he.chuyen_tien("C", "A", "250.00")                   # khép vòng về A
    danh_gia = he.phan_tich(tx)
    assert "VONG_TRON" in _ma_ly_do(danh_gia)


def test_giao_dich_binh_thuong_khong_bao_dong_nham():
    he = he_moi()
    he.tao_vi("P")
    he.tao_vi("Q")
    he.cap_coin("P", "500.00")
    tx = he.chuyen_tien("P", "Q", "50.00")
    danh_gia = he.phan_tich(tx)
    assert danh_gia["diem"] == 0
    assert danh_gia["muc"] == "THAP"
    assert len(he.bao_cao_sar) == 0


# ---------------------------------------------------------------------------
# 5. Trường field giai_doan (ánh xạ giai đoạn rửa tiền)
# ---------------------------------------------------------------------------

def test_ly_do_co_field_giai_doan():
    he = he_moi()
    he.tao_vi("Alice")
    he.tao_vi("Bob")
    he.cap_coin("Alice", "5000.00")
    tx = he.chuyen_tien("Alice", "Bob", "1500.00")
    danh_gia = he.phan_tich(tx)
    assert danh_gia["ly_do"]                                  # có ít nhất 1 quy tắc
    for ma, diem, giai_doan, mo_ta in danh_gia["ly_do"]:
        assert giai_doan == GIAI_DOAN_RUA_TIEN[ma]            # giai_doan khớp ánh xạ
    assert GIAI_DOAN_RUA_TIEN["GIA_TRI_LON"] == "Placement"


def test_sar_co_field_giai_doan():
    he = he_moi()
    he.tao_vi("Xau")
    he.tao_vi("Bob")
    he.cap_coin("Xau", "500.00")
    he.doi_theo_doi("Xau")
    he.chuyen_tien("Xau", "Bob", "50.00")
    sar = he.bao_cao_sar[0]
    assert sar["ly_do"][0]["giai_doan"] == "Định danh đối tượng"


# ---------------------------------------------------------------------------
# Bộ chạy độc lập khi không có pytest
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cac_test = [(ten, ham) for ten, ham in sorted(globals().items())
                if ten.startswith("test_") and callable(ham)]
    so_dat, so_hong = 0, 0
    for ten, ham in cac_test:
        try:
            ham()
            print(f"  [PASS] {ten}")
            so_dat += 1
        except AssertionError as loi:
            print(f"  [FAIL] {ten}: {loi!r}")
            so_hong += 1
        except Exception as loi:                              # noqa: BLE001
            print(f"  [ERROR] {ten}: {type(loi).__name__}: {loi}")
            so_hong += 1
    print(f"\nKết quả: {so_dat} đạt / {so_hong} hỏng / {len(cac_test)} test.")
    sys.exit(1 if so_hong else 0)
