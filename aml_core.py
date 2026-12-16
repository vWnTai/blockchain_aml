"""AML Core - lõi mô phỏng Blockchain (ECDSA, Merkle Tree, PoW) kết hợp AML.

Thư viện mã hóa sử dụng:
- hashlib (SHA-256): băm block, Merkle Tree, băm nội dung giao dịch.
- ecdsa (SECP256k1): sinh cặp khóa Public/Private Key, ký và xác minh chữ ký số.

Các thành phần chính:
- Ví có cặp khóa ECDSA (SECP256k1) và số dư chính xác bằng Decimal.
- Mempool gom nhiều giao dịch vào 1 block, tính Merkle Root và đào Proof-of-Work.
- Phân tích AML với 8 quy tắc (gồm lan truyền rủi ro đa chặng từ ví theo dõi).
- Tự động ghi nhận báo cáo giao dịch đáng ngờ (SAR) và hỗ trợ đóng băng ví.
- Truy vết đúng thứ tự thời gian và kiểm tra toàn vẹn chuỗi (Merkle, PoW, chữ ký, số dư).
"""

import hashlib
import json
from copy import copy, deepcopy
from decimal import Decimal, InvalidOperation, getcontext

from ecdsa import BadSignatureError, MalformedPointError, SECP256k1, SigningKey, VerifyingKey


# Dùng Decimal để tính số dư chính xác, tránh sai số của float.
getcontext().prec = 40
DON_VI = Decimal("0.01")
GIOI_HAN_TIEN = Decimal("1000000000000")
NGUONG_LON = Decimal("1000")
CUA_SO = 60
DO_KHO_MAC_DINH = 3  # Hash block phải bắt đầu bằng "000"

# Các ngưỡng và điểm bên dưới do bài mô phỏng tự đặt, không phải ngưỡng pháp lý.
# Tham khảo nhóm dấu hiệu FATF / FINTRAC:
# https://www.fatf-gafi.org/en/publications/methodsandtrends/documents/virtual-assets-red-flag-indicators.html
# https://fintrac-canafe.canada.ca/guidance-directives/transaction-operation/indicators-indicateurs/vc_mltf-eng

# Ánh xạ mỗi quy tắc AML vào giai đoạn rửa tiền kinh điển (theo FATF):
# - Placement: đưa tiền bẩn vào hệ thống (nạp lớn, chia nhỏ để né ngưỡng khai báo).
# - Layering: che giấu nguồn gốc qua nhiều lớp giao dịch (phân tán, vòng tròn, chuyển tiếp...).
# - Integration: hợp thức hóa tiền - khó phát hiện bằng dấu hiệu, nằm ngoài phạm vi mô phỏng này.
GIAI_DOAN_RUA_TIEN = {
    "VI_THEO_DOI": "Định danh đối tượng",
    "LAN_TRUYEN_RUI_RO": "Layering",
    "GIA_TRI_LON": "Placement",
    "CHIA_NHO": "Placement",
    "PHAN_TAN": "Layering",
    "TAN_SUAT": "Layering",
    "CHUYEN_TIEP_NHANH": "Layering",
    "VONG_TRON": "Layering",
}


def sha256_hex(du_lieu_bytes):
    return hashlib.sha256(du_lieu_bytes).hexdigest()


def chuan_hoa_json(doi_tuong):
    return json.dumps(doi_tuong, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def doc_so_tien(gia_tri):
    """Chấp nhận số dương, hữu hạn và có tối đa 2 chữ số thập phân."""
    try:
        so_tien = Decimal(str(gia_tri))
        if not so_tien.is_finite() or not 0 < so_tien <= GIOI_HAN_TIEN:
            raise ValueError("Số tiền phải lớn hơn 0 và không quá 1.000 tỷ coin.")
        if so_tien != so_tien.quantize(DON_VI):
            raise ValueError("Số tiền chỉ được có tối đa 2 chữ số thập phân.")
        return so_tien.quantize(DON_VI)
    except InvalidOperation as loi:
        raise ValueError("Số tiền không hợp lệ; dùng dấu chấm cho phần thập phân.") from loi


def tinh_merkle_root(cac_tx):
    """Tính Merkle Root (SHA-256) cho danh sách giao dịch trong một block."""
    if not cac_tx:
        return sha256_hex(b"")
    tang = [sha256_hex(chuan_hoa_json(tx)) for tx in cac_tx]
    while len(tang) > 1:
        if len(tang) % 2 == 1:
            tang.append(tang[-1])
        tang = [sha256_hex((tang[i] + tang[i + 1]).encode("utf-8")) for i in range(0, len(tang), 2)]
    return tang[0]


def tinh_hash_block(block):
    """Băm header của block (gồm merkle_root và nonce, không đưa trường hash vào)."""
    header = {
        truong: block[truong]
        for truong in ("index", "time", "prev_hash", "merkle_root", "nonce")
    }
    return sha256_hex(chuan_hoa_json(header))


def noi_dung_ky_tx(tx):
    """Dữ liệu giao dịch dùng để ký số (loại trừ trường signature)."""
    du_lieu = {k: v for k, v in tx.items() if k != "signature"}
    return chuan_hoa_json(du_lieu)


def ky_giao_dich(khoa_bi_mat, tx):
    """Ký giao dịch bằng ECDSA (SECP256k1 + SHA-256)."""
    return khoa_bi_mat.sign_deterministic(noi_dung_ky_tx(tx), hashfunc=hashlib.sha256).hex()


def xac_minh_chu_ky(khoa_cong_khai_hex, tx):
    """Xác minh chữ ký ECDSA của giao dịch bằng khóa công khai hex."""
    chu_ky_hex = tx.get("signature")
    if not chu_ky_hex or not khoa_cong_khai_hex:
        return False
    try:
        vk = VerifyingKey.from_string(bytes.fromhex(khoa_cong_khai_hex), curve=SECP256k1)
        return vk.verify(bytes.fromhex(chu_ky_hex), noi_dung_ky_tx(tx), hashfunc=hashlib.sha256)
    except (ValueError, BadSignatureError):
        return False


def tim_duong_di(cac_giao_dich, vi_dau, vi_cuoi):
    """Tìm đường đi sớm nhất đúng thứ tự thời gian từ vi_dau đến vi_cuoi."""
    duong_da_biet = {vi_dau: []}
    for tx in cac_giao_dich:
        nguon, dich = tx["from"], tx["to"]
        if nguon in duong_da_biet and dich not in duong_da_biet:
            duong_da_biet[dich] = duong_da_biet[nguon] + [tx]
            if dich == vi_cuoi:
                return duong_da_biet[dich]
    return []


def tim_khoang_cach_rui_ro(cac_giao_dich_truoc, vi_theo_doi, vi_muc_tieu, toi_da_buoc=2):
    """Tính số bước ngắn nhất (1..toi_da_buoc) mà tiền đi từ ví theo dõi tới vi_muc_tieu.

    Chỉ duyệt giao dịch trước thời điểm đang xét theo đúng thứ tự thời gian.
    Trả về tuple (so_buoc, vi_nguon_theo_doi) hoặc (None, None) nếu không có.
    """
    if not vi_theo_doi or vi_muc_tieu in vi_theo_doi:
        return None, None
    # Lưu khoảng cách nhỏ nhất từ một ví theo dõi đến từng ví: {vi: (buoc, vi_theo_doi_goc)}
    khoang_cach = {vi: (0, vi) for vi in vi_theo_doi}
    for tx in cac_giao_dich_truoc:
        nguon, dich = tx["from"], tx["to"]
        if nguon in khoang_cach:
            buoc_nguon, goc = khoang_cach[nguon]
            buoc_moi = buoc_nguon + 1
            if buoc_moi <= toi_da_buoc:
                if dich not in khoang_cach or buoc_moi < khoang_cach[dich][0]:
                    khoang_cach[dich] = (buoc_moi, goc)
    if vi_muc_tieu in khoang_cach and khoang_cach[vi_muc_tieu][0] > 0:
        return khoang_cach[vi_muc_tieu]
    return None, None


class AMLCore:
    def __init__(self, do_kho=DO_KHO_MAC_DINH):
        if isinstance(do_kho, bool) or not isinstance(do_kho, int) or not 0 <= do_kho <= 5:
            raise ValueError("Độ khó Proof-of-Work phải là số nguyên từ 0 đến 5.")
        self.do_kho = do_kho
        self.so_du = {}
        self.khoa_cong_khai = {}
        self.khoa_bi_mat = {}
        self.chuoi = []
        self.mempool = []
        self.vi_theo_doi = set()
        self.vi_dong_bang = set()
        self.bao_cao_sar = []
        self.thoi_gian = 0
        self._tx_counter = 0
        self._tao_genesis()

    def _tao_genesis(self):
        genesis_tx = {"tx_id": 0, "time": 0, "loai": "GENESIS"}
        self._dao_va_them_block([genesis_tx])

    def _sinh_tx_id(self):
        self._tx_counter += 1
        return self._tx_counter

    def _dao_va_them_block(self, cac_tx):
        """Đóng gói danh sách giao dịch vào block, tính Merkle Root và đào PoW."""
        muc_tieu = "0" * self.do_kho
        block = {
            "index": len(self.chuoi),
            "time": self.thoi_gian,
            "prev_hash": self.chuoi[-1]["hash"] if self.chuoi else "0",
            "merkle_root": tinh_merkle_root(cac_tx),
            "nonce": 0,
            "transactions": cac_tx,
        }
        while True:
            ma_bam = tinh_hash_block(block)
            if ma_bam.startswith(muc_tieu):
                block["hash"] = ma_bam
                break
            block["nonce"] += 1
        self.chuoi.append(block)
        return block

    def _trang_thai_du_kien(self):
        """Tính số dư và tập ví dự kiến sau khi cộng thêm các giao dịch đang chờ trong mempool."""
        so_du_tam = dict(self.so_du)
        for tx in self.mempool:
            loai = tx["loai"]
            if loai == "TAO_VI":
                so_du_tam[tx["vi"]] = Decimal("0.00")
            elif loai == "CAP_COIN":
                so_du_tam[tx["to"]] += Decimal(tx["amount"])
            elif loai == "CHUYEN_TIEN":
                so_tien = Decimal(tx["amount"])
                so_du_tam[tx["from"]] -= so_tien
                so_du_tam[tx["to"]] += so_tien
        return so_du_tam

    def _ap_dung_tx(self, tx, block_index):
        """Cập nhật trạng thái đã xác nhận trên chuỗi khi block được đào."""
        loai = tx["loai"]
        if loai == "TAO_VI":
            self.so_du[tx["vi"]] = Decimal("0.00")
            self.khoa_cong_khai[tx["vi"]] = tx["public_key"]
        elif loai == "CAP_COIN":
            self.so_du[tx["to"]] += Decimal(tx["amount"])
        elif loai == "CHUYEN_TIEN":
            so_tien = Decimal(tx["amount"])
            self.so_du[tx["from"]] -= so_tien
            self.so_du[tx["to"]] += so_tien
            danh_gia = self.phan_tich(tx)
            if danh_gia["diem"] >= 60:
                self.bao_cao_sar.append({
                    "sar_id": len(self.bao_cao_sar) + 1,
                    "block_index": block_index,
                    "tx_id": tx["tx_id"],
                    "time": tx["time"],
                    "from": tx["from"],
                    "to": tx["to"],
                    "amount": tx["amount"],
                    "diem": danh_gia["diem"],
                    "muc": danh_gia["muc"],
                    "ly_do": [
                        {"ma": ma, "diem": d, "giai_doan": gd, "mo_ta": mt}
                        for ma, d, gd, mt in danh_gia["ly_do"]
                    ],
                    "trang_thai": "CHO_XU_LY",
                })

    def _kiem_tra_giao_dich_cho(self, cac_tx):
        """Kiểm tra cả batch theo thứ tự, kể cả ví/số dư tạo trong cùng block."""
        so_du = dict(self.so_du)
        khoa_cong_khai = dict(self.khoa_cong_khai)
        tx_id_cuoi = self.chuoi[-1]["transactions"][-1]["tx_id"]
        thoi_gian_cuoi = self.chuoi[-1]["time"]
        try:
            for tx in cac_tx:
                tx_id, thoi_gian = tx["tx_id"], tx["time"]
                if (isinstance(tx_id, bool) or not isinstance(tx_id, int)
                        or not tx_id_cuoi < tx_id <= self._tx_counter):
                    raise ValueError("Mã giao dịch trong mempool không hợp lệ.")
                if (isinstance(thoi_gian, bool) or not isinstance(thoi_gian, int)
                        or not thoi_gian_cuoi <= thoi_gian <= self.thoi_gian):
                    raise ValueError("Thời gian giao dịch trong mempool không hợp lệ.")
                tx_id_cuoi, thoi_gian_cuoi = tx_id, thoi_gian
                loai = tx["loai"]
                if loai == "TAO_VI":
                    ten = tx["vi"]
                    if (not isinstance(ten, str) or not ten or ten != ten.strip()
                            or len(ten) > 24 or not ten.isprintable() or ten in so_du):
                        raise ValueError("Tên ví trong mempool không hợp lệ hoặc đã tồn tại.")
                    VerifyingKey.from_string(bytes.fromhex(tx["public_key"]), curve=SECP256k1)
                    so_du[ten] = Decimal("0.00")
                    khoa_cong_khai[ten] = tx["public_key"]
                elif loai in ("CAP_COIN", "CHUYEN_TIEN"):
                    if not isinstance(tx["amount"], str):
                        raise ValueError("Số tiền trong giao dịch phải được lưu dưới dạng chuỗi.")
                    so_tien = doc_so_tien(tx["amount"])
                    vi_nhan = tx["to"]
                    if vi_nhan not in so_du:
                        raise ValueError(f"Ví '{vi_nhan}' chưa tồn tại.")
                    if loai == "CHUYEN_TIEN":
                        vi_gui = tx["from"]
                        if vi_gui not in so_du or vi_gui == vi_nhan:
                            raise ValueError("Ví gửi hoặc ví nhận không hợp lệ.")
                        if vi_gui in self.vi_dong_bang or vi_nhan in self.vi_dong_bang:
                            raise ValueError("Giao dịch chờ có ví đang bị đóng băng.")
                        if not xac_minh_chu_ky(khoa_cong_khai.get(vi_gui), tx):
                            raise ValueError(f"Chữ ký số ECDSA không hợp lệ ở TX#{tx_id}.")
                        if so_du[vi_gui] < so_tien:
                            raise ValueError("Ví gửi không đủ số dư khi xác nhận block.")
                        so_du[vi_gui] -= so_tien
                    so_du[vi_nhan] += so_tien
                else:
                    raise ValueError("Loại giao dịch trong mempool không hợp lệ.")
                # Từ chối dữ liệu không thể chuẩn hóa trước khi bắt đầu đào.
                chuan_hoa_json(tx)
        except (KeyError, TypeError, InvalidOperation, MalformedPointError) as loi:
            raise ValueError("Cấu trúc hoặc dữ liệu giao dịch chờ không hợp lệ.") from loi

    def dao_block(self):
        """Kiểm tra và xử lý trên bản tạm; chỉ commit khi toàn bộ block thành công."""
        if not self.mempool:
            raise ValueError("Mempool đang trống, không có giao dịch để đào.")
        cac_tx = deepcopy(self.mempool)
        ban_tam = copy(self)
        ban_tam.chuoi = list(self.chuoi)
        ban_tam.so_du = dict(self.so_du)
        ban_tam.khoa_cong_khai = dict(self.khoa_cong_khai)
        ban_tam.bao_cao_sar = deepcopy(self.bao_cao_sar)
        ban_tam.vi_theo_doi = set(self.vi_theo_doi)
        ban_tam.vi_dong_bang = set(self.vi_dong_bang)
        ban_tam.mempool = []
        ban_tam._kiem_tra_giao_dich_cho(cac_tx)
        block = ban_tam._dao_va_them_block(cac_tx)
        for tx in cac_tx:
            ban_tam._ap_dung_tx(tx, block["index"])
        ket_qua = deepcopy(block)
        # Không thay đổi trạng thái thật hoặc xóa pool trên bất kỳ nhánh lỗi nào ở trên.
        self.chuoi, self.so_du, self.khoa_cong_khai, self.bao_cao_sar, self.mempool = (
            ban_tam.chuoi, ban_tam.so_du, ban_tam.khoa_cong_khai, ban_tam.bao_cao_sar, []
        )
        return ket_qua

    def tao_vi(self, ten, tu_dong_dao=True):
        ten = ten.strip()
        if not ten or len(ten) > 24 or not ten.isprintable():
            raise ValueError("Tên ví cần 1-24 ký tự và không chứa ký tự điều khiển.")
        if ten in self._trang_thai_du_kien():
            raise ValueError("Ví đã tồn tại.")
        sk = SigningKey.generate(curve=SECP256k1)
        vk_hex = sk.get_verifying_key().to_string().hex()
        self.khoa_bi_mat[ten] = sk
        tx = {
            "tx_id": self._sinh_tx_id(),
            "time": self.thoi_gian,
            "loai": "TAO_VI",
            "vi": ten,
            "public_key": vk_hex,
        }
        self.mempool.append(tx)
        if tu_dong_dao:
            self.dao_block()
        return deepcopy(tx)

    def kiem_tra_ten_vi(self, ten, gom_mempool=False):
        tap_vi = self._trang_thai_du_kien() if gom_mempool else self.so_du
        if ten not in tap_vi:
            raise ValueError(f"Ví '{ten}' chưa tồn tại.")

    def cap_coin(self, ten, gia_tri, tu_dong_dao=True):
        """Vòi cấp coin giả để thử nghiệm, không phải giao dịch AML."""
        self.kiem_tra_ten_vi(ten, gom_mempool=True)
        so_tien = doc_so_tien(gia_tri)
        tx = {
            "tx_id": self._sinh_tx_id(),
            "time": self.thoi_gian,
            "loai": "CAP_COIN",
            "to": ten,
            "amount": str(so_tien),
        }
        self.mempool.append(tx)
        if tu_dong_dao:
            self.dao_block()
        return deepcopy(tx)

    def chuyen_tien(self, vi_gui, vi_nhan, gia_tri, tu_dong_dao=True):
        so_du_tam = self._trang_thai_du_kien()
        if vi_gui not in so_du_tam:
            raise ValueError(f"Ví '{vi_gui}' chưa tồn tại.")
        if vi_nhan not in so_du_tam:
            raise ValueError(f"Ví '{vi_nhan}' chưa tồn tại.")
        if vi_gui == vi_nhan:
            raise ValueError("Hãy chọn hai ví khác nhau.")
        if vi_gui in self.vi_dong_bang:
            raise ValueError(f"Ví '{vi_gui}' đang bị tạm đóng băng để xác minh AML.")
        if vi_nhan in self.vi_dong_bang:
            raise ValueError(f"Ví '{vi_nhan}' đang bị đóng băng, không thể nhận tiền để xác minh AML.")
        so_tien = doc_so_tien(gia_tri)
        if so_du_tam[vi_gui] < so_tien:
            raise ValueError("Ví gửi không đủ số dư.")

        self.thoi_gian += 10
        tx = {
            "tx_id": self._sinh_tx_id(),
            "time": self.thoi_gian,
            "loai": "CHUYEN_TIEN",
            "from": vi_gui,
            "to": vi_nhan,
            "amount": str(so_tien),
        }
        tx["signature"] = ky_giao_dich(self.khoa_bi_mat[vi_gui], tx)
        self.mempool.append(tx)
        if tu_dong_dao:
            self.dao_block()
        return deepcopy(tx)

    def tang_thoi_gian(self, so_giay):
        if isinstance(so_giay, bool) or not isinstance(so_giay, int) or so_giay < 0:
            raise ValueError("Số giây phải là số nguyên không âm.")
        self.thoi_gian += so_giay

    def doi_theo_doi(self, ten):
        self.kiem_tra_ten_vi(ten, gom_mempool=True)
        if ten in self.vi_theo_doi:
            self.vi_theo_doi.remove(ten)
        else:
            self.vi_theo_doi.add(ten)

    def doi_dong_bang(self, ten):
        self.kiem_tra_ten_vi(ten, gom_mempool=True)
        if ten in self.vi_dong_bang:
            self.vi_dong_bang.remove(ten)
        else:
            self.vi_dong_bang.add(ten)

    def lay_giao_dich(self, gom_mempool=False):
        """Trả về tất cả giao dịch CHUYEN_TIEN theo thứ tự thời gian (kèm block_index)."""
        ket_qua = []
        for block in self.chuoi:
            for tx in block["transactions"]:
                if tx["loai"] == "CHUYEN_TIEN":
                    ket_qua.append((block["index"], deepcopy(tx)))
        if gom_mempool:
            for tx in self.mempool:
                if tx["loai"] == "CHUYEN_TIEN":
                    ket_qua.append((None, deepcopy(tx)))
        return ket_qua

    def phan_tich(self, tx):
        if tx["loai"] != "CHUYEN_TIEN":
            raise ValueError("Chỉ phân tích giao dịch chuyển tiền.")
        nguon, dich = tx["from"], tx["to"]
        so_tien = Decimal(tx["amount"])

        # Chỉ xét giao dịch đã xác nhận TRƯỚC tx đang phân tích (tránh rò rỉ dữ liệu tương lai).
        tat_ca_truoc = [
            gd for _, gd in self.lay_giao_dich(gom_mempool=False)
            if gd["tx_id"] < tx["tx_id"]
        ]
        gan_day = [
            gd for gd in tat_ca_truoc
            if 0 <= tx["time"] - gd["time"] <= CUA_SO
        ]
        cac_lan_gui = [gd for gd in gan_day if gd["from"] == nguon] + [tx]
        ly_do = []

        # Quy tắc 1: Ví trực tiếp thuộc danh sách theo dõi.
        if nguon in self.vi_theo_doi or dich in self.vi_theo_doi:
            ly_do.append(("VI_THEO_DOI", 60, "Có bên gửi hoặc nhận trong danh sách theo dõi giả lập."))
        else:
            # Quy tắc 8: Lan truyền rủi ro (Taint) 1-2 bước từ ví theo dõi.
            buoc, vi_goc = tim_khoang_cach_rui_ro(tat_ca_truoc, self.vi_theo_doi, nguon, toi_da_buoc=2)
            if buoc == 1:
                ly_do.append(("LAN_TRUYEN_RUI_RO", 40,
                              f"Ví gửi từng nhận tiền trực tiếp (F1) từ ví theo dõi '{vi_goc}'."))
            elif buoc == 2:
                ly_do.append(("LAN_TRUYEN_RUI_RO", 20,
                              f"Ví gửi có liên hệ dòng tiền bậc 2 (F2) từ ví theo dõi '{vi_goc}'."))

        # Quy tắc 2: Giao dịch giá trị lớn.
        if so_tien >= NGUONG_LON:
            ly_do.append(("GIA_TRI_LON", 30, f"Giá trị từ {NGUONG_LON} coin trở lên."))

        # Quy tắc 3: Chia nhỏ giao dịch (Smurfing / Structuring).
        cac_khoan_nho = [gd for gd in cac_lan_gui if Decimal(gd["amount"]) < NGUONG_LON]
        tong_nho = sum((Decimal(gd["amount"]) for gd in cac_khoan_nho), Decimal("0"))
        if so_tien < NGUONG_LON and len(cac_khoan_nho) >= 3 and tong_nho >= NGUONG_LON:
            ly_do.append(("CHIA_NHO", 35, f"{len(cac_khoan_nho)} khoản nhỏ, tổng {tong_nho:.2f} coin/60 giây."))

        # Quy tắc 4 & 5: Phân tán (Fan-out) & Tần suất cao.
        so_vi_nhan = len({gd["to"] for gd in cac_lan_gui})
        if so_vi_nhan >= 3:
            ly_do.append(("PHAN_TAN", 20, f"Một ví gửi đến {so_vi_nhan} ví khác nhau/60 giây."))
        if len(cac_lan_gui) >= 5:
            ly_do.append(("TAN_SUAT", 20, f"Một ví thực hiện {len(cac_lan_gui)} lần gửi/60 giây."))

        # Quy tắc 6: Chuyển tiếp nhanh (Layering / Pass-through).
        tong_vua_nhan = sum((Decimal(gd["amount"]) for gd in gan_day if gd["to"] == nguon), Decimal("0"))
        if tong_vua_nhan > 0 and so_tien >= tong_vua_nhan * Decimal("0.8"):
            ly_do.append(("CHUYEN_TIEP_NHANH", 35,
                          f"Vừa nhận {tong_vua_nhan:.2f} coin, chuyển đi ít nhất 80% trong 60 giây."))

        # Quy tắc 7: Giao dịch khép vòng (Round-tripping).
        duong_cu = tim_duong_di(gan_day, dich, nguon)
        if duong_cu:
            cac_ma = ", ".join(f"TX#{gd['tx_id']}" for gd in duong_cu)
            ly_do.append(("VONG_TRON", 35, f"Khép vòng giao dịch với các giao dịch trước: {cac_ma}."))

        diem = min(100, sum(muc[1] for muc in ly_do))
        muc = "CAO" if diem >= 60 else "TRUNG BINH" if diem >= 30 else "THAP"
        # Gắn giai đoạn rửa tiền vào từng quy tắc: (ma, diem, giai_doan, mo_ta).
        ly_do = [(ma, d, GIAI_DOAN_RUA_TIEN.get(ma, "Khác"), mt) for ma, d, mt in ly_do]
        return {"diem": diem, "muc": muc, "ly_do": ly_do}

    def gia_mao_giao_dich(self, tx_id, so_tien_moi):
        """Cố tình sửa lén số tiền của một giao dịch đã đào để demo kiểm tra toàn vẹn."""
        so_tien = doc_so_tien(so_tien_moi)
        for block in self.chuoi:
            for tx in block["transactions"]:
                if tx.get("tx_id") == tx_id and tx.get("loai") == "CHUYEN_TIEN":
                    cu = tx["amount"]
                    tx["amount"] = str(so_tien)
                    return block["index"], cu, str(so_tien)
        raise ValueError(f"Không tìm thấy giao dịch chuyển tiền TX#{tx_id} trên chuỗi.")

    def xuat_bao_cao_sar(self, duong_dan):
        """Xuất danh sách báo cáo giao dịch đáng ngờ (SAR) ra file JSON."""
        with open(duong_dan, "w", encoding="utf-8") as tep:
            json.dump(self.bao_cao_sar, tep, ensure_ascii=False, indent=2)
        return len(self.bao_cao_sar)

    def kiem_tra_chuoi(self):
        """Xác minh toàn diện: PoW, liên kết hash, Merkle Root, chữ ký ECDSA và số dư."""
        so_du_tinh_lai = {}
        khoa_tinh_lai = {}
        muc_tieu = "0" * self.do_kho
        try:
            if not self.chuoi:
                return False, "Thiếu block genesis."
            tx_id_truoc = -1
            for vi_tri, block in enumerate(self.chuoi):
                if block["index"] != vi_tri:
                    return False, f"Sai index ở block #{vi_tri}."
                hash_truoc = self.chuoi[vi_tri - 1]["hash"] if vi_tri > 0 else "0"
                if block["prev_hash"] != hash_truoc:
                    return False, f"Sai prev_hash ở block #{vi_tri}."
                if block["merkle_root"] != tinh_merkle_root(block["transactions"]):
                    return False, f"Sai Merkle Root ở block #{vi_tri}: giao dịch bên trong đã bị sửa."
                if block["hash"] != tinh_hash_block(block):
                    return False, f"Sai hash ở block #{vi_tri}: header block đã bị sửa."
                if not block["hash"].startswith(muc_tieu):
                    return False, f"Block #{vi_tri} không thỏa mãn độ khó Proof-of-Work ({muc_tieu}...)."
                if not isinstance(block["time"], int) or block["time"] < 0:
                    return False, f"Thời gian không hợp lệ ở block #{vi_tri}."
                if vi_tri > 0 and block["time"] < self.chuoi[vi_tri - 1]["time"]:
                    return False, f"Thời gian đi lùi ở block #{vi_tri}."

                cac_tx = block["transactions"]
                if not cac_tx:
                    return False, f"Block #{vi_tri} không chứa giao dịch nào."

                for tx in cac_tx:
                    if tx["tx_id"] <= tx_id_truoc:
                        return False, f"Sai thứ tự tx_id ở block #{vi_tri}."
                    tx_id_truoc = tx["tx_id"]
                    loai = tx["loai"]
                    if vi_tri == 0:
                        if loai != "GENESIS":
                            return False, "Nội dung block genesis không đúng."
                    elif loai == "TAO_VI":
                        ten = tx["vi"]
                        if ten in so_du_tinh_lai:
                            return False, f"Tạo trùng ví '{ten}' ở block #{vi_tri}."
                        so_du_tinh_lai[ten] = Decimal("0.00")
                        khoa_tinh_lai[ten] = tx["public_key"]
                    elif loai == "CAP_COIN":
                        so_du_tinh_lai[tx["to"]] += doc_so_tien(tx["amount"])
                    elif loai == "CHUYEN_TIEN":
                        nguon, dich = tx["from"], tx["to"]
                        so_tien = doc_so_tien(tx["amount"])
                        if not xac_minh_chu_ky(khoa_tinh_lai.get(nguon), tx):
                            return False, f"Chữ ký số ECDSA không hợp lệ ở TX#{tx['tx_id']} (block #{vi_tri})."
                        if nguon == dich or so_du_tinh_lai[nguon] < so_tien:
                            return False, f"Chuyển tiền không hợp lệ ở TX#{tx['tx_id']} (block #{vi_tri})."
                        so_du_tinh_lai[nguon] -= so_tien
                        so_du_tinh_lai[dich] += so_tien
                    else:
                        return False, f"Loại giao dịch không hợp lệ ở block #{vi_tri}."

            if so_du_tinh_lai != self.so_du:
                return False, "Số dư đang lưu không khớp lịch sử blockchain."
            if self.thoi_gian < self.chuoi[-1]["time"]:
                return False, "Đồng hồ mô phỏng đi lùi so với block cuối."
            return True, "PoW, liên kết hash, Merkle Root, chữ ký ECDSA và số dư đều hợp lệ."
        except (KeyError, TypeError, ValueError, InvalidOperation):
            return False, "Cấu trúc hoặc dữ liệu trong chuỗi không hợp lệ."


if __name__ == "__main__":
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Ví dụ ngắn: gom tạo ví + cấp coin vào 1 block, sau đó chạy vòng tiền Alice -> Bob -> Carol -> Alice.
    he_thong = AMLCore()
    for ten_vi in ["Alice", "Bob", "Carol"]:
        he_thong.tao_vi(ten_vi, tu_dong_dao=False)
    he_thong.cap_coin("Alice", "2000.00", tu_dong_dao=False)
    block_khoi_tao = he_thong.dao_block()
    print(f"Đã đào Block #{block_khoi_tao['index']} ({len(block_khoi_tao['transactions'])} tx) "
          f"| Nonce={block_khoi_tao['nonce']} | Hash={block_khoi_tao['hash'][:16]}...")

    for vi_gui, vi_nhan, so_coin in [
        ("Alice", "Bob", "100.00"),
        ("Bob", "Carol", "90.00"),
        ("Carol", "Alice", "80.00"),
    ]:
        tx = he_thong.chuyen_tien(vi_gui, vi_nhan, so_coin)
        ket_qua = he_thong.phan_tich(tx)
        print(f"TX#{tx['tx_id']} {vi_gui} -> {vi_nhan}: {so_coin} coin | Sig={tx['signature'][:16]}...")
        print(f"  Điểm: {ket_qua['diem']}/100 | Mức: {ket_qua['muc']}")
        for ma, diem, giai_doan, mo_ta in ket_qua["ly_do"]:
            print(f"  [{ma}, +{diem}] ({giai_doan}) {mo_ta}")

    print("\nSố dư cuối cùng:", he_thong.so_du)
    print("Số báo cáo SAR tự động:", len(he_thong.bao_cao_sar))
    print("Kiểm tra chuỗi:", he_thong.kiem_tra_chuoi()[1])
