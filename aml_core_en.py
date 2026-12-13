"""AML Core (tên biến/hàm/class tiếng Anh) - lõi mô phỏng Blockchain (ECDSA, Merkle Tree, PoW) kết hợp AML.

Thư viện mã hóa sử dụng:
- hashlib (SHA-256): băm block, Merkle Tree, băm nội dung giao dịch.
- ecdsa (SECP256k1): sinh cặp khóa Public/Private Key, ký và xác minh chữ ký số.

Các thành phần chính:
- Ví có cặp khóa ECDSA (SECP256k1) và số dư chính xác bằng Decimal.
- Mempool gom nhiều giao dịch vào 1 block, tính Merkle Root và đào Proof-of-Work.
- Phân tích AML với 8 quy tắc (gồm lan truyền rủi ro đa chặng từ ví theo dõi).
- Tự động ghi nhận báo cáo giao dịch đáng ngờ (SAR) và hỗ trợ đóng băng ví 2 chiều.
- Truy vết đúng thứ tự thời gian và kiểm tra toàn vẹn chuỗi (Merkle, PoW, chữ ký, số dư).
"""

import hashlib
import json
from decimal import Decimal, InvalidOperation, getcontext

from ecdsa import BadSignatureError, SECP256k1, SigningKey, VerifyingKey


# Dùng Decimal để tính số dư chính xác, tránh sai số của float.
getcontext().prec = 40
UNIT = Decimal("0.01")
MAX_AMOUNT = Decimal("1000000000000")
LARGE_TX_THRESHOLD = Decimal("1000")
TIME_WINDOW = 60
DEFAULT_DIFFICULTY = 3  # Hash block phải bắt đầu bằng "000"

# Các ngưỡng và điểm bên dưới do bài mô phỏng tự đặt, không phải ngưỡng pháp lý.
# Tham khảo nhóm dấu hiệu FATF / FINTRAC:
# https://www.fatf-gafi.org/en/publications/methodsandtrends/documents/virtual-assets-red-flag-indicators.html
# https://fintrac-canafe.canada.ca/guidance-directives/transaction-operation/indicators-indicateurs/vc_mltf-eng

# Ánh xạ mỗi quy tắc AML vào giai đoạn rửa tiền kinh điển (theo FATF):
# - Placement: đưa tiền bẩn vào hệ thống (nạp lớn, chia nhỏ để né ngưỡng khai báo).
# - Layering: che giấu nguồn gốc qua nhiều lớp giao dịch (phân tán, vòng tròn, chuyển tiếp...).
# - Integration: hợp thức hóa tiền - khó phát hiện bằng dấu hiệu, nằm ngoài phạm vi mô phỏng này.
ML_STAGE_MAP = {
    "WATCHLIST": "Định danh đối tượng",
    "TAINT_PROPAGATION": "Layering",
    "LARGE_AMOUNT": "Placement",
    "STRUCTURING": "Placement",
    "FAN_OUT": "Layering",
    "HIGH_FREQUENCY": "Layering",
    "PASS_THROUGH": "Layering",
    "ROUND_TRIP": "Layering",
}


def sha256_hex(data_bytes):
    return hashlib.sha256(data_bytes).hexdigest()


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def parse_amount(value):
    """Chấp nhận số dương, hữu hạn và có tối đa 2 chữ số thập phân."""
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or not 0 < amount <= MAX_AMOUNT:
            raise ValueError("Số tiền phải lớn hơn 0 và không quá 1.000 tỷ coin.")
        if amount != amount.quantize(UNIT):
            raise ValueError("Số tiền chỉ được có tối đa 2 chữ số thập phân.")
        return amount.quantize(UNIT)
    except InvalidOperation as err:
        raise ValueError("Số tiền không hợp lệ; dùng dấu chấm cho phần thập phân.") from err


def compute_merkle_root(transactions):
    """Tính Merkle Root (SHA-256) cho danh sách giao dịch trong một block."""
    if not transactions:
        return sha256_hex(b"")
    level = [sha256_hex(canonical_json(tx)) for tx in transactions]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        level = [sha256_hex((level[i] + level[i + 1]).encode("utf-8")) for i in range(0, len(level), 2)]
    return level[0]


def compute_block_hash(block):
    """Băm header của block (gồm merkle_root và nonce, không đưa trường hash vào)."""
    header = {
        field: block[field]
        for field in ("index", "time", "prev_hash", "merkle_root", "nonce")
    }
    return sha256_hex(canonical_json(header))


def tx_signing_payload(tx):
    """Dữ liệu giao dịch dùng để ký số (loại trừ trường signature)."""
    payload = {k: v for k, v in tx.items() if k != "signature"}
    return canonical_json(payload)


def sign_transaction(private_key, tx):
    """Ký giao dịch bằng ECDSA tất định (SECP256k1 + SHA-256, RFC 6979)."""
    return private_key.sign_deterministic(tx_signing_payload(tx), hashfunc=hashlib.sha256).hex()


def verify_signature(public_key_hex, tx):
    """Xác minh chữ ký ECDSA của giao dịch bằng khóa công khai dạng hex."""
    signature_hex = tx.get("signature")
    if not signature_hex or not public_key_hex:
        return False
    try:
        vk = VerifyingKey.from_string(bytes.fromhex(public_key_hex), curve=SECP256k1)
        return vk.verify(bytes.fromhex(signature_hex), tx_signing_payload(tx), hashfunc=hashlib.sha256)
    except (ValueError, BadSignatureError):
        return False


def find_temporal_path(transactions, start_wallet, end_wallet):
    """Tìm đường đi sớm nhất đúng thứ tự thời gian từ start_wallet đến end_wallet."""
    known_paths = {start_wallet: []}
    for tx in transactions:
        sender, receiver = tx["from"], tx["to"]
        if sender in known_paths and receiver not in known_paths:
            known_paths[receiver] = known_paths[sender] + [tx]
            if receiver == end_wallet:
                return known_paths[receiver]
    return []


def find_taint_distance(prior_transactions, watchlist, target_wallet, max_hops=2):
    """Tính số bước ngắn nhất (1..max_hops) mà tiền đi từ ví theo dõi tới target_wallet.

    Chỉ duyệt giao dịch trước thời điểm đang xét theo đúng thứ tự thời gian.
    Trả về tuple (so_buoc, vi_nguon_theo_doi) hoặc (None, None) nếu không có.
    """
    if not watchlist or target_wallet in watchlist:
        return None, None
    # Lưu khoảng cách nhỏ nhất từ một ví theo dõi đến từng ví: {wallet: (hops, origin)}
    distances = {wallet: (0, wallet) for wallet in watchlist}
    for tx in prior_transactions:
        sender, receiver = tx["from"], tx["to"]
        if sender in distances:
            sender_hops, origin = distances[sender]
            next_hops = sender_hops + 1
            if next_hops <= max_hops:
                if receiver not in distances or next_hops < distances[receiver][0]:
                    distances[receiver] = (next_hops, origin)
    if target_wallet in distances and distances[target_wallet][0] > 0:
        return distances[target_wallet]
    return None, None


class AMLCore:
    def __init__(self, difficulty=DEFAULT_DIFFICULTY):
        if isinstance(difficulty, bool) or not isinstance(difficulty, int) or not 0 <= difficulty <= 5:
            raise ValueError("Độ khó Proof-of-Work phải là số nguyên từ 0 đến 5.")
        self.difficulty = difficulty
        self.balances = {}
        self.public_keys = {}
        self.private_keys = {}
        self.chain = []
        self.mempool = []
        self.watchlist = set()
        self.frozen_wallets = set()
        self.sar_reports = []
        self.clock = 0
        self._tx_counter = 0
        self._create_genesis()

    def _create_genesis(self):
        genesis_tx = {"tx_id": 0, "time": 0, "type": "GENESIS"}
        self._mine_and_append_block([genesis_tx])

    def _next_tx_id(self):
        self._tx_counter += 1
        return self._tx_counter

    def _mine_and_append_block(self, transactions):
        """Đóng gói danh sách giao dịch vào block, tính Merkle Root và đào PoW."""
        target_prefix = "0" * self.difficulty
        block = {
            "index": len(self.chain),
            "time": self.clock,
            "prev_hash": self.chain[-1]["hash"] if self.chain else "0",
            "merkle_root": compute_merkle_root(transactions),
            "nonce": 0,
            "transactions": transactions,
        }
        while True:
            block_hash = compute_block_hash(block)
            if block_hash.startswith(target_prefix):
                block["hash"] = block_hash
                break
            block["nonce"] += 1
        self.chain.append(block)
        return block

    def _pending_balances(self):
        """Tính số dư và tập ví dự kiến sau khi cộng thêm các giao dịch đang chờ trong mempool."""
        projected = dict(self.balances)
        for tx in self.mempool:
            tx_type = tx["type"]
            if tx_type == "CREATE_WALLET":
                projected[tx["wallet"]] = Decimal("0.00")
            elif tx_type == "MINT":
                projected[tx["to"]] += Decimal(tx["amount"])
            elif tx_type == "TRANSFER":
                amount = Decimal(tx["amount"])
                projected[tx["from"]] -= amount
                projected[tx["to"]] += amount
        return projected

    def _apply_tx(self, tx, block_index):
        """Cập nhật trạng thái đã xác nhận trên chuỗi khi block được đào."""
        tx_type = tx["type"]
        if tx_type == "CREATE_WALLET":
            self.balances[tx["wallet"]] = Decimal("0.00")
            self.public_keys[tx["wallet"]] = tx["public_key"]
        elif tx_type == "MINT":
            self.balances[tx["to"]] += Decimal(tx["amount"])
        elif tx_type == "TRANSFER":
            amount = Decimal(tx["amount"])
            self.balances[tx["from"]] -= amount
            self.balances[tx["to"]] += amount
            assessment = self.analyze(tx)
            if assessment["score"] >= 60:
                self.sar_reports.append({
                    "sar_id": len(self.sar_reports) + 1,
                    "block_index": block_index,
                    "tx_id": tx["tx_id"],
                    "time": tx["time"],
                    "from": tx["from"],
                    "to": tx["to"],
                    "amount": tx["amount"],
                    "score": assessment["score"],
                    "risk_level": assessment["risk_level"],
                    "reasons": [
                        {"code": code, "points": pts, "stage": stage, "description": desc}
                        for code, pts, stage, desc in assessment["reasons"]
                    ],
                    "status": "CHO_XU_LY",
                })

    def mine_block(self):
        """Đào toàn bộ giao dịch đang nằm trong mempool thành 1 block mới."""
        if not self.mempool:
            raise ValueError("Mempool đang trống, không có giao dịch để đào.")
        transactions = list(self.mempool)
        self.mempool.clear()
        block = self._mine_and_append_block(transactions)
        for tx in transactions:
            self._apply_tx(tx, block["index"])
        return block

    def create_wallet(self, name, auto_mine=True):
        name = name.strip()
        if not name or len(name) > 24 or not name.isprintable():
            raise ValueError("Tên ví cần 1-24 ký tự và không chứa ký tự điều khiển.")
        if name in self._pending_balances():
            raise ValueError("Ví đã tồn tại.")
        sk = SigningKey.generate(curve=SECP256k1)
        vk_hex = sk.get_verifying_key().to_string().hex()
        self.private_keys[name] = sk
        tx = {
            "tx_id": self._next_tx_id(),
            "time": self.clock,
            "type": "CREATE_WALLET",
            "wallet": name,
            "public_key": vk_hex,
        }
        self.mempool.append(tx)
        if auto_mine:
            self.mine_block()
        return tx

    def require_wallet(self, name, include_mempool=False):
        wallets = self._pending_balances() if include_mempool else self.balances
        if name not in wallets:
            raise ValueError(f"Ví '{name}' chưa tồn tại.")

    def mint_coins(self, name, value, auto_mine=True):
        """Vòi cấp coin giả để thử nghiệm, không tính là giao dịch AML."""
        self.require_wallet(name, include_mempool=True)
        amount = parse_amount(value)
        tx = {
            "tx_id": self._next_tx_id(),
            "time": self.clock,
            "type": "MINT",
            "to": name,
            "amount": str(amount),
        }
        self.mempool.append(tx)
        if auto_mine:
            self.mine_block()
        return tx

    def transfer(self, sender, receiver, value, auto_mine=True):
        projected = self._pending_balances()
        if sender not in projected:
            raise ValueError(f"Ví '{sender}' chưa tồn tại.")
        if receiver not in projected:
            raise ValueError(f"Ví '{receiver}' chưa tồn tại.")
        if sender == receiver:
            raise ValueError("Hãy chọn hai ví khác nhau.")
        if sender in self.frozen_wallets:
            raise ValueError(f"Ví '{sender}' đang bị tạm đóng băng để xác minh AML.")
        if receiver in self.frozen_wallets:
            raise ValueError(f"Ví '{receiver}' đang bị đóng băng, không thể nhận tiền để xác minh AML.")
        amount = parse_amount(value)
        if projected[sender] < amount:
            raise ValueError("Ví gửi không đủ số dư.")

        self.clock += 10
        tx = {
            "tx_id": self._next_tx_id(),
            "time": self.clock,
            "type": "TRANSFER",
            "from": sender,
            "to": receiver,
            "amount": str(amount),
        }
        tx["signature"] = sign_transaction(self.private_keys[sender], tx)
        self.mempool.append(tx)
        if auto_mine:
            self.mine_block()
        return tx

    def advance_time(self, seconds):
        if isinstance(seconds, bool) or not isinstance(seconds, int) or seconds < 0:
            raise ValueError("Số giây phải là số nguyên không âm.")
        self.clock += seconds

    def toggle_watchlist(self, name):
        self.require_wallet(name, include_mempool=True)
        if name in self.watchlist:
            self.watchlist.remove(name)
        else:
            self.watchlist.add(name)

    def toggle_freeze(self, name):
        self.require_wallet(name, include_mempool=True)
        if name in self.frozen_wallets:
            self.frozen_wallets.remove(name)
        else:
            self.frozen_wallets.add(name)

    def get_transfers(self, include_mempool=False):
        """Trả về tất cả giao dịch TRANSFER theo thứ tự thời gian (kèm block_index)."""
        result = []
        for block in self.chain:
            for tx in block["transactions"]:
                if tx["type"] == "TRANSFER":
                    result.append((block["index"], tx))
        if include_mempool:
            for tx in self.mempool:
                if tx["type"] == "TRANSFER":
                    result.append((None, tx))
        return result

    def analyze(self, tx):
        if tx["type"] != "TRANSFER":
            raise ValueError("Chỉ phân tích giao dịch chuyển tiền.")
        sender, receiver = tx["from"], tx["to"]
        amount = Decimal(tx["amount"])

        # Chỉ xét giao dịch đã xác nhận TRƯỚC tx đang phân tích (tránh rò rỉ dữ liệu tương lai).
        prior_txs = [
            t for _, t in self.get_transfers(include_mempool=False)
            if t["tx_id"] < tx["tx_id"]
        ]
        recent_txs = [
            t for t in prior_txs
            if 0 <= tx["time"] - t["time"] <= TIME_WINDOW
        ]
        sender_recent_txs = [t for t in recent_txs if t["from"] == sender] + [tx]
        reasons = []

        # Quy tắc 1: Ví trực tiếp thuộc danh sách theo dõi.
        if sender in self.watchlist or receiver in self.watchlist:
            reasons.append(("WATCHLIST", 60, "Có bên gửi hoặc nhận trong danh sách theo dõi giả lập."))
        else:
            # Quy tắc 2: Lan truyền rủi ro (Taint) 1-2 bước từ ví theo dõi.
            hops, origin = find_taint_distance(prior_txs, self.watchlist, sender, max_hops=2)
            if hops == 1:
                reasons.append(("TAINT_PROPAGATION", 40,
                                f"Ví gửi từng nhận tiền trực tiếp (F1) từ ví theo dõi '{origin}'."))
            elif hops == 2:
                reasons.append(("TAINT_PROPAGATION", 20,
                                f"Ví gửi có liên hệ dòng tiền bậc 2 (F2) từ ví theo dõi '{origin}'."))

        # Quy tắc 3: Giao dịch giá trị lớn.
        if amount >= LARGE_TX_THRESHOLD:
            reasons.append(("LARGE_AMOUNT", 30, f"Giá trị từ {LARGE_TX_THRESHOLD} coin trở lên."))

        # Quy tắc 4: Chia nhỏ giao dịch (Smurfing / Structuring).
        small_txs = [t for t in sender_recent_txs if Decimal(t["amount"]) < LARGE_TX_THRESHOLD]
        small_total = sum((Decimal(t["amount"]) for t in small_txs), Decimal("0"))
        if amount < LARGE_TX_THRESHOLD and len(small_txs) >= 3 and small_total >= LARGE_TX_THRESHOLD:
            reasons.append(("STRUCTURING", 35, f"{len(small_txs)} khoản nhỏ, tổng {small_total:.2f} coin/60 giây."))

        # Quy tắc 5 & 6: Phân tán (Fan-out) & Tần suất cao.
        distinct_receivers = len({t["to"] for t in sender_recent_txs})
        if distinct_receivers >= 3:
            reasons.append(("FAN_OUT", 20, f"Một ví gửi đến {distinct_receivers} ví khác nhau/60 giây."))
        if len(sender_recent_txs) >= 5:
            reasons.append(("HIGH_FREQUENCY", 20, f"Một ví thực hiện {len(sender_recent_txs)} lần gửi/60 giây."))

        # Quy tắc 7: Chuyển tiếp nhanh (Layering / Pass-through).
        recent_inflow = sum((Decimal(t["amount"]) for t in recent_txs if t["to"] == sender), Decimal("0"))
        if recent_inflow > 0 and amount >= recent_inflow * Decimal("0.8"):
            reasons.append(("PASS_THROUGH", 35,
                            f"Vừa nhận {recent_inflow:.2f} coin, chuyển đi ít nhất 80% trong 60 giây."))

        # Quy tắc 8: Giao dịch khép vòng (Round-tripping).
        prior_path = find_temporal_path(recent_txs, receiver, sender)
        if prior_path:
            tx_ids = ", ".join(f"TX#{t['tx_id']}" for t in prior_path)
            reasons.append(("ROUND_TRIP", 35, f"Khép vòng giao dịch với các giao dịch trước: {tx_ids}."))

        score = min(100, sum(item[1] for item in reasons))
        risk_level = "CAO" if score >= 60 else "TRUNG BINH" if score >= 30 else "THAP"
        # Gắn giai đoạn rửa tiền vào từng quy tắc: (code, points, stage, description).
        reasons = [(code, pts, ML_STAGE_MAP.get(code, "Khác"), desc) for code, pts, desc in reasons]
        return {"score": score, "risk_level": risk_level, "reasons": reasons}

    def tamper_transaction(self, tx_id, new_amount):
        """Cố tình sửa lén số tiền của một giao dịch đã đào để demo kiểm tra toàn vẹn."""
        amount = parse_amount(new_amount)
        for block in self.chain:
            for tx in block["transactions"]:
                if tx.get("tx_id") == tx_id and tx.get("type") == "TRANSFER":
                    old_amount = tx["amount"]
                    tx["amount"] = str(amount)
                    return block["index"], old_amount, str(amount)
        raise ValueError(f"Không tìm thấy giao dịch chuyển tiền TX#{tx_id} trên chuỗi.")

    def export_sar_reports(self, file_path):
        """Xuất danh sách báo cáo giao dịch đáng ngờ (SAR) ra file JSON."""
        with open(file_path, "w", encoding="utf-8") as handle:
            json.dump(self.sar_reports, handle, ensure_ascii=False, indent=2)
        return len(self.sar_reports)

    def verify_chain(self):
        """Xác minh toàn diện: PoW, liên kết hash, Merkle Root, chữ ký ECDSA và số dư."""
        replayed_balances = {}
        replayed_keys = {}
        target_prefix = "0" * self.difficulty
        try:
            if not self.chain:
                return False, "Thiếu block genesis."
            last_tx_id = -1
            for idx, block in enumerate(self.chain):
                if block["index"] != idx:
                    return False, f"Sai index ở block #{idx}."
                expected_prev_hash = self.chain[idx - 1]["hash"] if idx > 0 else "0"
                if block["prev_hash"] != expected_prev_hash:
                    return False, f"Sai prev_hash ở block #{idx}."
                if block["merkle_root"] != compute_merkle_root(block["transactions"]):
                    return False, f"Sai Merkle Root ở block #{idx}: giao dịch bên trong đã bị sửa."
                if block["hash"] != compute_block_hash(block):
                    return False, f"Sai hash ở block #{idx}: header block đã bị sửa."
                if not block["hash"].startswith(target_prefix):
                    return False, f"Block #{idx} không thỏa mãn độ khó Proof-of-Work ({target_prefix}...)."
                if isinstance(block["time"], bool) or not isinstance(block["time"], int) or block["time"] < 0:
                    return False, f"Thời gian không hợp lệ ở block #{idx}."
                if idx > 0 and block["time"] < self.chain[idx - 1]["time"]:
                    return False, f"Thời gian đi lùi ở block #{idx}."

                transactions = block["transactions"]
                if not transactions:
                    return False, f"Block #{idx} không chứa giao dịch nào."

                for tx in transactions:
                    if tx["tx_id"] <= last_tx_id:
                        return False, f"Sai thứ tự tx_id ở block #{idx}."
                    last_tx_id = tx["tx_id"]
                    tx_type = tx["type"]
                    if idx == 0:
                        if tx_type != "GENESIS":
                            return False, "Nội dung block genesis không đúng."
                    elif tx_type == "CREATE_WALLET":
                        wallet = tx["wallet"]
                        if wallet in replayed_balances:
                            return False, f"Tạo trùng ví '{wallet}' ở block #{idx}."
                        replayed_balances[wallet] = Decimal("0.00")
                        replayed_keys[wallet] = tx["public_key"]
                    elif tx_type == "MINT":
                        replayed_balances[tx["to"]] += parse_amount(tx["amount"])
                    elif tx_type == "TRANSFER":
                        sender, receiver = tx["from"], tx["to"]
                        amount = parse_amount(tx["amount"])
                        if not verify_signature(replayed_keys.get(sender), tx):
                            return False, f"Chữ ký số ECDSA không hợp lệ ở TX#{tx['tx_id']} (block #{idx})."
                        if sender == receiver or replayed_balances[sender] < amount:
                            return False, f"Chuyển tiền không hợp lệ ở TX#{tx['tx_id']} (block #{idx})."
                        replayed_balances[sender] -= amount
                        replayed_balances[receiver] += amount
                    else:
                        return False, f"Loại giao dịch không hợp lệ ở block #{idx}."

            if replayed_balances != self.balances:
                return False, "Số dư đang lưu không khớp lịch sử blockchain."
            if self.clock < self.chain[-1]["time"]:
                return False, "Đồng hồ mô phỏng đi lùi so với block cuối."
            return True, "PoW, liên kết hash, Merkle Root, chữ ký ECDSA và số dư đều hợp lệ."
        except (KeyError, TypeError, ValueError, InvalidOperation):
            return False, "Cấu trúc hoặc dữ liệu trong chuỗi không hợp lệ."


if __name__ == "__main__":
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Ví dụ ngắn: gom tạo ví + cấp coin vào 1 block, sau đó chạy vòng tiền Alice -> Bob -> Carol -> Alice.
    system = AMLCore()
    for wallet_name in ["Alice", "Bob", "Carol"]:
        system.create_wallet(wallet_name, auto_mine=False)
    system.mint_coins("Alice", "2000.00", auto_mine=False)
    init_block = system.mine_block()
    print(f"Đã đào Block #{init_block['index']} ({len(init_block['transactions'])} tx) "
          f"| Nonce={init_block['nonce']} | Hash={init_block['hash'][:16]}...")

    for sender, receiver, coin_amount in [
        ("Alice", "Bob", "100.00"),
        ("Bob", "Carol", "90.00"),
        ("Carol", "Alice", "80.00"),
    ]:
        tx = system.transfer(sender, receiver, coin_amount)
        result = system.analyze(tx)
        print(f"TX#{tx['tx_id']} {sender} -> {receiver}: {coin_amount} coin | Sig={tx['signature'][:16]}...")
        print(f"  Điểm: {result['score']}/100 | Mức: {result['risk_level']}")
        for code, pts, stage, desc in result["reasons"]:
            print(f"  [{code}, +{pts}] ({stage}) {desc}")

    print("\nSố dư cuối cùng:", system.balances)
    print("Số báo cáo SAR tự động:", len(system.sar_reports))
    print("Kiểm tra chuỗi:", system.verify_chain()[1])
