"""AML Observatory - giao diện CLI và kịch bản demo cho hệ thống Blockchain + AML.

Chạy thông thường (menu tương tác): python aml_observatory.py
Chạy và in toàn bộ kịch bản mẫu:   python aml_observatory.py --demo
Bắt đầu từ dữ liệu trống:           python aml_observatory.py --trong

Tái sử dụng hoàn toàn lõi Blockchain + AML từ aml_core.py.
"""

import argparse
import sys
from decimal import Decimal

from aml_core import AMLCore, tim_duong_di


def tao_du_lieu_mau():
    he_thong = AMLCore()
    cac_vi = {
        "Alice": 2000, "Bob": 100, "Carol": 0, "GiaoDichLon": 5000,
        "ChiaNho": 5000, "Nhan1": 0, "Nhan2": 0, "Nhan3": 0, "Nhan4": 0,
        "Nhan5": 0, "TienNguon": 3000, "TrungGian": 0, "DichDen": 0,
        "VongA": 2000, "VongB": 0, "VongC": 0, "ViTheoDoi": 1000,
    }
    # Gom bước tạo ví (sinh khóa ECDSA) và cấp coin giả vào 1 block khởi tạo (Merkle Tree).
    for ten, so_tien in cac_vi.items():
        he_thong.tao_vi(ten, tu_dong_dao=False)
        if so_tien > 0:
            he_thong.cap_coin(ten, so_tien, tu_dong_dao=False)
    he_thong.dao_block()
    he_thong.doi_theo_doi("ViTheoDoi")

    # Kịch bản 1: các giao dịch thông thường (gom 2 giao dịch vào 1 block).
    he_thong.chuyen_tien("Alice", "Bob", 25, tu_dong_dao=False)
    he_thong.chuyen_tien("Bob", "Carol", 5, tu_dong_dao=False)
    he_thong.dao_block()

    # Kịch bản 2: một giao dịch giá trị lớn.
    he_thong.chuyen_tien("GiaoDichLon", "DichDen", 1500)

    # Kịch bản 3: nhiều khoản nhỏ, phân tán sang nhiều ví (gom 5 tx vào 1 block).
    for so_thu_tu in range(1, 6):
        he_thong.chuyen_tien("ChiaNho", f"Nhan{so_thu_tu}", 400, tu_dong_dao=False)
    he_thong.dao_block()

    # Tách các kịch bản để cửa sổ thời gian không chồng lên nhau.
    he_thong.tang_thoi_gian(600)
    # Kịch bản 4: chuyển tiếp nhanh (Layering / Pass-through).
    he_thong.chuyen_tien("TienNguon", "TrungGian", 600)
    he_thong.chuyen_tien("TrungGian", "DichDen", 570)

    he_thong.tang_thoi_gian(600)
    # Kịch bản 5: giao dịch khép vòng (Round-tripping).
    he_thong.chuyen_tien("VongA", "VongB", 300)
    he_thong.chuyen_tien("VongB", "VongC", 280)
    he_thong.chuyen_tien("VongC", "VongA", 250)

    # Kịch bản 6: liên quan trực tiếp đến ví trong danh sách theo dõi.
    he_thong.chuyen_tien("ViTheoDoi", "DichDen", 50)

    # Kịch bản 7: lan truyền rủi ro (Taint) - DichDen vừa nhận tiền từ ViTheoDoi rồi chuyển cho Alice.
    he_thong.tang_thoi_gian(600)
    he_thong.chuyen_tien("DichDen", "Alice", 100)
    return he_thong


def in_quy_tac():
    print("\nQUY TẮC AML MÔ PHỎNG - cửa sổ thời gian 60 giây, tính cả thời điểm biên")
    print("1. Ví thuộc danh sách theo dõi: +60 điểm.")
    print("2. Lan truyền rủi ro từ ví theo dõi: F1 +40 điểm; F2 +20 điểm (theo lịch sử trước đó).")
    print("3. Giao dịch giá trị lớn (từ 1000 coin): +30 điểm.")
    print("4. Chia nhỏ (ít nhất 3 khoản < 1000, tổng >= 1000 coin/60s): +35 điểm.")
    print("5. Phân tán (gửi đến >= 3 ví khác nhau/60s): +20 điểm.")
    print("6. Tần suất cao (>= 5 lần gửi/60s): +20 điểm.")
    print("7. Chuyển tiếp nhanh (vừa nhận rồi chuyển >= 80%/60s): +35 điểm.")
    print("8. Vòng tròn (khép vòng giao dịch trong 60s): +35 điểm.")
    print("Giai đoạn rửa tiền (FATF): Placement = QT3 (giá trị lớn), QT4 (chia nhỏ);")
    print("  Layering = QT2,5,6,7,8 (lan truyền, phân tán, tần suất, chuyển tiếp nhanh, vòng tròn);")
    print("  Integration khó phát hiện (ngoài phạm vi); QT1 (theo dõi) là định danh đối tượng.")
    print("Tổng tối đa 100. Từ 60: CAO (tự động lập báo cáo SAR); từ 30: TRUNG BÌNH; còn lại: THẤP.")
    print("Bảo mật Blockchain: Chữ ký số ECDSA (SECP256k1), Merkle Root (SHA-256) và Proof-of-Work.")


def in_tong_quan(he_thong):
    cac_giao_dich = he_thong.lay_giao_dich()
    cac_diem = [he_thong.phan_tich(tx)["diem"] for _, tx in cac_giao_dich]
    print("\n" + "=" * 80)
    print("AML OBSERVATORY | BLOCKCHAIN (ECDSA + MERKLE + PoW) VÀ PHÁT HIỆN AML")
    print(f"Thời gian mô phỏng: {he_thong.thoi_gian}s | Độ khó PoW: {'0' * he_thong.do_kho}... | Mempool: {len(he_thong.mempool)} tx")
    print(f"Ví: {len(he_thong.so_du)} | Block: {len(he_thong.chuoi)} | Giao dịch: {len(cac_diem)} | Báo cáo SAR: {len(he_thong.bao_cao_sar)}")
    print(f"Cảnh báo từ 30 điểm: {sum(d >= 30 for d in cac_diem)} | Rủi ro cao: {sum(d >= 60 for d in cac_diem)}")
    print("Tổng coin đang lưu:", f"{sum(he_thong.so_du.values(), Decimal('0')):.2f}")
    print("=" * 80)


def in_so_du(he_thong):
    print(f"\n{'VÍ':<20} {'SỐ DƯ COIN':>14}  {'THEO DÕI':<10} {'ĐÓNG BĂNG':<10} KHÓA CÔNG KHAI (RÚT GỌN)")
    for ten in sorted(he_thong.so_du):
        td = "CÓ" if ten in he_thong.vi_theo_doi else "-"
        db = "ĐÓNG BĂNG" if ten in he_thong.vi_dong_bang else "-"
        pk = he_thong.khoa_cong_khai.get(ten, "")[:16] + "..."
        print(f"{ten:<20} {he_thong.so_du[ten]:>14.2f}  {td:<10} {db:<10} {pk}")


def in_chuoi_block(he_thong):
    print(f"\n{'BLOCK':<7} {'GIÂY':<7} {'SỐ TX':<7} {'NONCE':<8} {'MERKLE ROOT':<18} HASH BLOCK")
    for block in he_thong.chuoi:
        print(f"#{block['index']:<6} {block['time']:<7} {len(block['transactions']):<7} "
              f"{block['nonce']:<8} {block['merkle_root'][:15]}... {block['hash'][:20]}...")


def in_giao_dich(he_thong, chi_canh_bao=False):
    print(f"\n{'BLK':<5} {'TX':<5} {'GIÂY':<6} {'GỬI':<13} {'NHẬN':<13} {'COIN':>9}  ĐIỂM / MỨC")
    da_in = False
    for block_idx, tx in he_thong.lay_giao_dich():
        danh_gia = he_thong.phan_tich(tx)
        if chi_canh_bao and danh_gia["diem"] < 30:
            continue
        print(f"#{block_idx:<4} #{tx['tx_id']:<4} {tx['time']:<6} {tx['from']:<13} {tx['to']:<13} "
              f"{tx['amount']:>9}  {danh_gia['diem']:>3} / {danh_gia['muc']}")
        for ma, diem, giai_doan, mo_ta in danh_gia["ly_do"]:
            print(f"   [{ma}, +{diem}] ({giai_doan}) {mo_ta}")
        da_in = True
    if not da_in:
        print("Không có giao dịch phù hợp.")


def in_bao_cao_sar(he_thong):
    print(f"\nDANH SÁCH BÁO CÁO GIAO DỊCH ĐÁNG NGỜ (SAR) - Tổng: {len(he_thong.bao_cao_sar)}")
    if not he_thong.bao_cao_sar:
        print("Chưa có báo cáo SAR nào.")
        return
    for sar in he_thong.bao_cao_sar:
        print(f"SAR#{sar['sar_id']} | Block #{sar['block_index']} | TX#{sar['tx_id']} ({sar['time']}s): "
              f"{sar['from']} -> {sar['to']} ({sar['amount']} coin) | Điểm {sar['diem']} ({sar['muc']}) | {sar['trang_thai']}")
        for muc in sar["ly_do"]:
            print(f"   - [{muc['ma']}, +{muc['diem']}] ({muc['giai_doan']}) {muc['mo_ta']}")


def in_truy_vet(he_thong, vi_dau, vi_cuoi):
    he_thong.kiem_tra_ten_vi(vi_dau)
    he_thong.kiem_tra_ten_vi(vi_cuoi)
    if vi_dau == vi_cuoi:
        raise ValueError("Chọn hai ví khác nhau để truy vết.")
    cac_tx = [tx for _, tx in he_thong.lay_giao_dich()]
    duong = tim_duong_di(cac_tx, vi_dau, vi_cuoi)
    if not duong:
        print("Không tìm thấy đường giao dịch đúng thứ tự thời gian giữa hai ví.")
        return
    print("\nĐường liên kết giao dịch tìm được:")
    for tx in duong:
        print(f"TX#{tx['tx_id']} tại {tx['time']}s: {tx['from']} -- {tx['amount']} coin --> {tx['to']}")
    print("Đây là liên kết theo lịch sử, không chứng minh cùng một lượng coin đi qua mọi bước.")


def chay_menu(he_thong):
    while True:
        print("\n1. Tổng quan, chuỗi block & số dư     2. Tạo giao dịch chuyển tiền")
        print("3. Đào block từ Mempool (PoW)         4. Giao dịch / Cảnh báo AML & SAR")
        print("5. Truy vết dòng tiền giữa hai ví     6. Tạo ví (ECDSA) / Cấp coin giả")
        print("7. Quản lý AML (Theo dõi/Đóng băng)   8. Tăng thời gian mô phỏng")
        print("9. Kiểm tra chuỗi & Demo giả mạo      0. Thoát")
        try:
            lua_chon = input("Chọn: ").strip()
            if lua_chon == "0":
                break
            if lua_chon == "1":
                in_tong_quan(he_thong)
                in_chuoi_block(he_thong)
                in_so_du(he_thong)
            elif lua_chon == "2":
                nguon = input("Ví gửi: ").strip()
                dich = input("Ví nhận: ").strip()
                so_coin = input("Số coin: ").strip()
                che_do = input("Đào block ngay? (y = đào ngay, n = đưa vào mempool) [y]: ").strip().lower()
                tu_dong = che_do != "n"
                tx = he_thong.chuyen_tien(nguon, dich, so_coin, tu_dong_dao=tu_dong)
                print(f"Đã ký ECDSA TX#{tx['tx_id']} | Chữ ký: {tx['signature'][:20]}...")
                if tu_dong:
                    danh_gia = he_thong.phan_tich(tx)
                    block_cuoi = he_thong.chuoi[-1]
                    print(f"Đã đào Block #{block_cuoi['index']} (Nonce={block_cuoi['nonce']}, Hash={block_cuoi['hash'][:16]}...)")
                    print(f"Đánh giá AML: điểm {danh_gia['diem']}, mức {danh_gia['muc']}.")
                    for ma, diem, giai_doan, mo_ta in danh_gia["ly_do"]:
                        print(f"  [{ma}, +{diem}] ({giai_doan}) {mo_ta}")
                else:
                    print(f"Đã đưa TX#{tx['tx_id']} vào Mempool (hiện có {len(he_thong.mempool)} giao dịch chờ đào).")
            elif lua_chon == "3":
                block = he_thong.dao_block()
                print(f"Đã đào Block #{block['index']} gồm {len(block['transactions'])} giao dịch!")
                print(f"  Nonce:       {block['nonce']}")
                print(f"  Merkle Root: {block['merkle_root']}")
                print(f"  Hash Block:  {block['hash']}")
            elif lua_chon == "4":
                muc = input("1 = Toàn bộ giao dịch; 2 = Chỉ cảnh báo (>=30); 3 = Báo cáo SAR (CAO): ").strip()
                if muc == "1":
                    in_giao_dich(he_thong)
                elif muc == "2":
                    in_giao_dich(he_thong, chi_canh_bao=True)
                elif muc == "3":
                    in_bao_cao_sar(he_thong)
                else:
                    print("Chọn 1, 2 hoặc 3.")
            elif lua_chon == "5":
                in_truy_vet(he_thong, input("Ví bắt đầu: ").strip(), input("Ví kết thúc: ").strip())
            elif lua_chon == "6":
                thao_tac = input("1 = Tạo ví (sinh khóa ECDSA); 2 = Cấp coin giả: ").strip()
                if thao_tac == "1":
                    ten = input("Tên ví mới: ")
                    tx = he_thong.tao_vi(ten)
                    print(f"Đã tạo ví '{tx['vi']}' | Public Key: {tx['public_key'][:24]}...")
                elif thao_tac == "2":
                    he_thong.cap_coin(input("Tên ví: ").strip(), input("Số coin giả: ").strip())
                    print("Đã cấp coin giả và đào block.")
                else:
                    print("Chọn 1 hoặc 2.")
            elif lua_chon == "7":
                thao_tac = input("1 = Bật/tắt theo dõi ví; 2 = Đóng băng/mở khóa ví; 3 = Xuất SAR ra JSON: ").strip()
                if thao_tac == "1":
                    ten = input("Tên ví: ").strip()
                    he_thong.doi_theo_doi(ten)
                    print("Đang theo dõi." if ten in he_thong.vi_theo_doi else "Đã tắt theo dõi.")
                elif thao_tac == "2":
                    ten = input("Tên ví: ").strip()
                    he_thong.doi_dong_bang(ten)
                    print("ĐÃ ĐÓNG BĂNG ví (chặn chuyển tiền)." if ten in he_thong.vi_dong_bang else "Đã mở khóa ví.")
                elif thao_tac == "3":
                    duong_dan = input("Tên file xuất [sar_report.json]: ").strip() or "sar_report.json"
                    so_luong = he_thong.xuat_bao_cao_sar(duong_dan)
                    print(f"Đã xuất {so_luong} báo cáo SAR ra '{duong_dan}'.")
                else:
                    print("Chọn 1, 2 hoặc 3.")
            elif lua_chon == "8":
                he_thong.tang_thoi_gian(int(input("Tăng thêm bao nhiêu giây: ")))
                print("Đồng hồ hiện tại:", he_thong.thoi_gian, "giây.")
            elif lua_chon == "9":
                thao_tac = input("1 = Kiểm tra toàn vẹn chuỗi & quy tắc; 2 = Demo giả mạo (Tamper) 1 giao dịch: ").strip()
                if thao_tac == "1":
                    hop_le, thong_bao = he_thong.kiem_tra_chuoi()
                    print("CHUỖI HỢP LỆ:" if hop_le else "CHUỖI CÓ LỖI:", thong_bao)
                    in_quy_tac()
                elif thao_tac == "2":
                    tx_id = int(input("Nhập mã TX muốn sửa lén (ví dụ 28): ").strip())
                    so_moi = input("Nhập số coin giả mạo mới: ").strip()
                    blk_idx, cu, moi = he_thong.gia_mao_giao_dich(tx_id, so_moi)
                    print(f"Đã sửa lén TX#{tx_id} trong Block #{blk_idx}: {cu} -> {moi} coin.")
                    hop_le, thong_bao = he_thong.kiem_tra_chuoi()
                    print("Kết quả kiểm tra chuỗi ngay sau khi giả mạo:")
                    print("CHUỖI HỢP LỆ:" if hop_le else "PHÁT HIỆN GIAN LẬN:", thong_bao)
                else:
                    print("Chọn 1 hoặc 2.")
            else:
                print("Chọn một mục từ 0 đến 9.")
        except ValueError as loi:
            print("Không thực hiện được:", loi)
        except (EOFError, KeyboardInterrupt):
            print("\nĐã kết thúc mô phỏng.")
            break


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    bo_doc = argparse.ArgumentParser(description="AML Observatory - mô phỏng Blockchain + AML.")
    bo_doc.add_argument("--demo", action="store_true", help="in báo cáo mẫu rồi kết thúc")
    bo_doc.add_argument("--trong", action="store_true", help="khởi tạo hệ thống không có dữ liệu mẫu")
    tham_so = bo_doc.parse_args()
    he_thong = AMLCore() if tham_so.trong else tao_du_lieu_mau()
    in_tong_quan(he_thong)
    if tham_so.demo:
        in_chuoi_block(he_thong)
        in_so_du(he_thong)
        in_giao_dich(he_thong)
        in_bao_cao_sar(he_thong)
        if not tham_so.trong:
            in_truy_vet(he_thong, "VongA", "VongC")
        in_quy_tac()
        hop_le, thong_bao = he_thong.kiem_tra_chuoi()
        print("\nKiểm tra blockchain:", "HỢP LỆ -" if hop_le else "LỖI -", thong_bao)
    else:
        print("Dữ liệu chỉ tồn tại trong phiên chạy; thoát chương trình sẽ kết thúc phiên.")
        chay_menu(he_thong)


if __name__ == "__main__":
    main()
