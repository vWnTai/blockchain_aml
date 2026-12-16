// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title AMLCore
 * @notice Mo phong co che chong rua tien (AML) tren Blockchain bang Solidity,
 *         chuyen the tu logic cua aml_core.py.
 *
 * Luu y kien truc khi chuyen tu Python sang Solidity (EVM):
 * - Chu ky so ECDSA (SECP256k1), Merkle/State Root, Mempool va co che dong thuan
 *   thuoc tang giao thuc. msg.sender la ben goi truc tiep, co the la smart contract.
 * - Hop dong giu nguyen:
 *   + So du chinh xac dang so nguyen co dinh 2 chu so thap phan (1.00 coin = 100 don vi).
 *   + So cai giao dich noi chuoi bang hash (keccak256) va ham kiemTraChuoi().
 *   + Dong ho logic thoiGian (+10s moi giao dich, tangThoiGian) de de test tren Remix.
 *   + 8 quy tac AML mo phong (gom lan truyen F1/F2); diem khong phai nguong FATF.
 *   + Tu dong lap bao cao SAR khi diem >= 60 (CAO) va dong bang vi 2 chieu.
 *   + Truy vet duong di dong tien theo dung thu tu thoi gian (timDuongDi).
 */
contract AMLCore {
    // -------------------------------------------------------------------------
    // Hang so cau hinh (tuong ung aml_core.py)
    // -------------------------------------------------------------------------
    uint256 public constant DECIMALS = 2; // 1.00 coin = 100 don vi
    uint256 public constant DON_VI = 10 ** DECIMALS;
    uint256 public constant GIOI_HAN_TIEN = 1_000_000_000_000 * DON_VI; // 1.000 ty coin
    uint256 public constant NGUONG_LON = 1000 * DON_VI; // 1000.00 coin
    uint256 public constant CUA_SO = 60; // Cua so thoi gian 60 giay (tinh ca 2 bien)
    uint256 public constant GIOI_HAN_DONG_BO = 100;

    // -------------------------------------------------------------------------
    // Kieu du lieu
    // -------------------------------------------------------------------------
    enum GiaiDoan {
        DinhDanhDoiTuong,
        Placement,
        Layering
    }

    enum MucRuiRo {
        THAP,
        TRUNG_BINH,
        CAO
    }

    struct GiaoDich {
        uint256 txId;
        uint256 thoiGian;
        address tuVi;
        address denVi;
        uint256 soTien;
        bytes32 prevHash;
        bytes32 txHash;
    }

    struct LyDo {
        string ma;
        uint8 diem;
        GiaiDoan giaiDoan;
        string moTa;
    }

    struct BaoCaoSAR {
        uint256 sarId;
        uint256 txId;
        uint256 thoiGian;
        address tuVi;
        address denVi;
        uint256 soTien;
        uint8 diem;
        MucRuiRo muc;
        string trangThai;
    }

    struct ThongKeGuiGanDay {
        uint256 soKhoanNho;
        uint256 tongNho;
        uint256 soViNhanKhacNhau;
        uint256 tongSoLanGui;
    }

    struct DanhGiaAML {
        uint8 diem;
        MucRuiRo muc;
        uint256 phienTheoDoi;
        LyDo[] lyDo;
    }

    struct KhoangCachRuiRo {
        uint256 phien;
        uint8 buoc;
    }

    // -------------------------------------------------------------------------
    // Trang thai hop dong
    // -------------------------------------------------------------------------
    address public owner;
    uint256 public thoiGian;
    uint256 public tongCung;

    mapping(address => bool) public viTonTai;
    mapping(address => uint256) public soDu;
    mapping(address => bool) public viTheoDoi;
    mapping(address => bool) public viDongBang;

    address[] private danhSachVi;
    // Moi lan doi watchlist tao mot phien moi; dong bo lich su theo tung dot.
    uint256 public phienTheoDoi = 1;
    uint256 public daDongBoLanTruyen;
    mapping(address => KhoangCachRuiRo) private khoangCachRuiRo;

    GiaoDich[] public cacGiaoDich;
    BaoCaoSAR[] public baoCaoSAR;
    mapping(uint256 => LyDo[]) private lyDoTheoSAR;
    mapping(uint256 => DanhGiaAML) private danhGiaTheoTx;

    // -------------------------------------------------------------------------
    // Su kien (Events) phuc vu giam sat on-chain
    // -------------------------------------------------------------------------
    event ViDaTao(address indexed vi, uint256 thoiGian);
    event CoinDaCap(address indexed denVi, uint256 soTien, uint256 thoiGian);
    event GiaoDichDaGhi(
        uint256 indexed txId,
        address indexed tuVi,
        address indexed denVi,
        uint256 soTien,
        uint256 thoiGian,
        bytes32 txHash
    );
    event CanhBaoAML(uint256 indexed txId, uint8 diem, MucRuiRo muc);
    event BaoCaoSARDaLap(uint256 indexed sarId, uint256 indexed txId, uint8 diem);
    event TheoDoiDaDoi(address indexed vi, bool dangTheoDoi);
    event DongBangDaDoi(address indexed vi, bool dangDongBang);
    event LanTruyenDaDongBo(uint256 phien, uint256 daXuLy, uint256 tongGiaoDich);

    // -------------------------------------------------------------------------
    // Modifier
    // -------------------------------------------------------------------------
    modifier onlyOwner() {
        require(msg.sender == owner, "Chi owner duoc thuc hien.");
        _;
    }

    constructor() {
        owner = msg.sender;
        thoiGian = 0;
    }

    // -------------------------------------------------------------------------
    // Nghiep vu Vi, Cap coin & Chuyen tien
    // -------------------------------------------------------------------------

    /// @notice Dang ky vi moi voi so du 0.00 coin.
    function taoVi(address vi) external {
        require(vi != address(0), "Dia chi vi khong hop le.");
        require(!viTonTai[vi], "Vi da ton tai.");
        viTonTai[vi] = true;
        soDu[vi] = 0;
        danhSachVi.push(vi);
        emit ViDaTao(vi, thoiGian);
    }

    /// @notice Voi cap coin gia de thu nghiem (khong tinh la giao dich AML).
    function capCoin(address denVi, uint256 soTien) external onlyOwner {
        require(viTonTai[denVi], "Vi chua ton tai.");
        require(soTien > 0 && soTien <= GIOI_HAN_TIEN, "So tien khong hop le.");
        soDu[denVi] += soTien;
        tongCung += soTien;
        emit CoinDaCap(denVi, soTien, thoiGian);
    }

    /// @notice Chuyen tien tu ben goi truc tiep msg.sender den denVi.
    ///         Tu dong phan tich 8 quy tac AML va lap SAR neu diem >= 60.
    function chuyenTien(address denVi, uint256 soTien) external returns (uint256 txId) {
        address tuVi = msg.sender;
        require(viTonTai[tuVi], "Vi gui chua ton tai.");
        require(viTonTai[denVi], "Vi nhan chua ton tai.");
        require(tuVi != denVi, "Hay chon hai vi khac nhau.");
        require(!viDongBang[tuVi], "Vi gui dang dong bang.");
        require(!viDongBang[denVi], "Vi nhan dang dong bang.");
        require(soTien > 0 && soTien <= GIOI_HAN_TIEN, "So tien khong hop le.");
        require(soDu[tuVi] >= soTien, "Vi gui khong du so du.");
        require(daDongBoLanTruyen == cacGiaoDich.length, "Can capNhatLanTruyen.");

        thoiGian += 10;
        soDu[tuVi] -= soTien;
        soDu[denVi] += soTien;

        txId = cacGiaoDich.length + 1;
        bytes32 prevHash = cacGiaoDich.length == 0
            ? bytes32(0)
            : cacGiaoDich[cacGiaoDich.length - 1].txHash;
        bytes32 txHash = tinhHashGiaoDich(txId, thoiGian, tuVi, denVi, soTien, prevHash);

        cacGiaoDich.push(
            GiaoDich({
                txId: txId,
                thoiGian: thoiGian,
                tuVi: tuVi,
                denVi: denVi,
                soTien: soTien,
                prevHash: prevHash,
                txHash: txHash
            })
        );

        emit GiaoDichDaGhi(txId, tuVi, denVi, soTien, thoiGian, txHash);

        // Phan tich AML ngay sau khi ghi nhan giao dich.
        (uint8 diem, MucRuiRo muc, LyDo[] memory lyDo) = _phanTichMoiNhat(txId);
        DanhGiaAML storage danhGia = danhGiaTheoTx[txId];
        danhGia.diem = diem;
        danhGia.muc = muc;
        danhGia.phienTheoDoi = phienTheoDoi;
        for (uint256 i = 0; i < lyDo.length; i++) {
            danhGia.lyDo.push(lyDo[i]);
        }
        if (diem >= 30) {
            emit CanhBaoAML(txId, diem, muc);
        }
        if (diem >= 60) {
            _lapBaoCaoSAR(txId, diem, muc, lyDo);
        }
        // Chi truyen rui ro sau khi cham diem: giao dich khong tu lam lich su cua no.
        _ghiNhanLanTruyen(cacGiaoDich[txId - 1]);
        daDongBoLanTruyen = txId;
    }

    /// @notice Tang dong ho mo phong de kiem thu cua so thoi gian 60 giay.
    function tangThoiGian(uint256 soGiay) external onlyOwner {
        thoiGian += soGiay;
    }

    /// @notice Bat/tat trang thai theo doi (watchlist) cho mot vi.
    function doiTheoDoi(address vi) external onlyOwner {
        require(viTonTai[vi], "Vi chua ton tai.");
        bool trangThaiMoi = !viTheoDoi[vi];
        viTheoDoi[vi] = trangThaiMoi;
        phienTheoDoi++;
        daDongBoLanTruyen = 0;
        emit TheoDoiDaDoi(vi, trangThaiMoi);
    }

    /// @notice Ai cung co the dong bo toi da 100 giao dich cho watchlist hien tai.
    ///         Lap lai den khi daDongBoLanTruyen == soLuongGiaoDich().
    ///         Khong sua diem lich su, so du, dong ho hay SAR.
    function capNhatLanTruyen(uint256 soLuongToiDa) external {
        require(soLuongToiDa > 0 && soLuongToiDa <= GIOI_HAN_DONG_BO, "Dong bo tu 1 den 100.");
        uint256 conLai = cacGiaoDich.length - daDongBoLanTruyen;
        uint256 soLuong = conLai < soLuongToiDa ? conLai : soLuongToiDa;
        uint256 ketThuc = daDongBoLanTruyen + soLuong;
        for (uint256 i = daDongBoLanTruyen; i < ketThuc; i++) {
            _ghiNhanLanTruyen(cacGiaoDich[i]);
        }
        daDongBoLanTruyen = ketThuc;
        emit LanTruyenDaDongBo(phienTheoDoi, ketThuc, cacGiaoDich.length);
    }

    /// @notice Bat/tat dong bang 2 chieu cho mot vi.
    function doiDongBang(address vi) external onlyOwner {
        require(viTonTai[vi], "Vi chua ton tai.");
        viDongBang[vi] = !viDongBang[vi];
        emit DongBangDaDoi(vi, viDongBang[vi]);
    }

    // -------------------------------------------------------------------------
    // Engine phan tich AML (8 quy tac, khong dung du lieu tuong lai)
    // -------------------------------------------------------------------------

    /// @notice Doc danh gia AML da luu luc giao dich duoc ghi nhan (txId 1-based).
    ///         Ket qua khong thay doi khi watchlist duoc cap nhat.
    function phanTich(
        uint256 txId
    ) public view returns (uint8 diem, MucRuiRo muc, LyDo[] memory lyDo) {
        DanhGiaAML storage danhGia = _layDanhGia(txId);
        return (danhGia.diem, danhGia.muc, danhGia.lyDo);
    }

    function layPhienDanhGia(uint256 txId) external view returns (uint256) {
        return _layDanhGia(txId).phienTheoDoi;
    }

    function _layDanhGia(uint256 txId) internal view returns (DanhGiaAML storage) {
        require(txId >= 1 && txId <= cacGiaoDich.length, "Khong tim thay giao dich.");
        return danhGiaTheoTx[txId];
    }

    // Chi cham giao dich vua them; cache dang dung o lich su truoc giao dich nay.
    function _phanTichMoiNhat(
        uint256 txId
    ) internal view returns (uint8 diem, MucRuiRo muc, LyDo[] memory lyDo) {
        GiaoDich memory txHienTai = cacGiaoDich[txId - 1];

        // Toi da 7 quy tac bat cung luc (vi quy tac 1 va 2 loai tru nhau).
        LyDo[] memory tam = new LyDo[](8);
        uint256 dem = 0;

        // Quy tac 1 & 2: Vi theo doi (+60) hoac Lan truyen rui ro F1 (+40) / F2 (+20).
        (bool coQT12, LyDo memory lyDo12) = _kiemTraTheoDoiVaLanTruyen(txHienTai);
        if (coQT12) {
            tam[dem++] = lyDo12;
        }

        // Quy tac 3: Gia tri lon (>= 1000 coin, +30).
        if (txHienTai.soTien >= NGUONG_LON) {
            tam[dem++] = LyDo({
                ma: "GIA_TRI_LON",
                diem: 30,
                giaiDoan: GiaiDoan.Placement,
                moTa: "Gia tri >= 1000.00 coin."
            });
        }

        // Quy tac 4, 5, 6: Chia nho (+35), Phan tan (+20), Tan suat (+20).
        ThongKeGuiGanDay memory tk = _thongKeGuiGanDay(txHienTai);
        if (txHienTai.soTien < NGUONG_LON && tk.soKhoanNho >= 3 && tk.tongNho >= NGUONG_LON) {
            tam[dem++] = LyDo({
                ma: "CHIA_NHO",
                diem: 35,
                giaiDoan: GiaiDoan.Placement,
                moTa: "3 khoan <1000, tong >=1000/60s."
            });
        }
        if (tk.soViNhanKhacNhau >= 3) {
            tam[dem++] = LyDo({
                ma: "PHAN_TAN",
                diem: 20,
                giaiDoan: GiaiDoan.Layering,
                moTa: "Gui den >=3 vi khac nhau/60s."
            });
        }
        if (tk.tongSoLanGui >= 5) {
            tam[dem++] = LyDo({
                ma: "TAN_SUAT",
                diem: 20,
                giaiDoan: GiaiDoan.Layering,
                moTa: "Gui >=5 lan trong 60 giay."
            });
        }

        // Quy tac 7: Chuyen tiep nhanh (>= 80% tong vua nhan trong 60 giay, +35).
        uint256 tongVuaNhan = _tongVuaNhanGanDay(txHienTai);
        if (tongVuaNhan > 0 && txHienTai.soTien * 100 >= tongVuaNhan * 80) {
            tam[dem++] = LyDo({
                ma: "CHUYEN_TIEP_NHANH",
                diem: 35,
                giaiDoan: GiaiDoan.Layering,
                moTa: "Chuyen >=80% tien vua nhan/60s."
            });
        }

        // Quy tac 8: Vong tron (ton tai duong denVi -> ... -> tuVi trong 60 giay, +35).
        if (_coDuongDiGanDay(txHienTai, txHienTai.denVi, txHienTai.tuVi)) {
            tam[dem++] = LyDo({
                ma: "VONG_TRON",
                diem: 35,
                giaiDoan: GiaiDoan.Layering,
                moTa: "Khep vong trong 60 giay."
            });
        }

        // Tong hop diem (toi da 100) va sao chep mang ly do dung kich thuoc.
        uint256 tongDiem = 0;
        lyDo = new LyDo[](dem);
        for (uint256 i = 0; i < dem; i++) {
            lyDo[i] = tam[i];
            tongDiem += tam[i].diem;
        }
        diem = tongDiem > 100 ? 100 : uint8(tongDiem);
        muc = diem >= 60 ? MucRuiRo.CAO : (diem >= 30 ? MucRuiRo.TRUNG_BINH : MucRuiRo.THAP);
    }

    // -------------------------------------------------------------------------
    // Truy vet & Kiem tra toan ven chuoi
    // -------------------------------------------------------------------------

    /// @notice Tim duong di som nhat dung thu tu thoi gian tu viDau den viCuoi.
    /// @return txIds Danh sach ma txId tao thanh duong di (rong neu khong tim thay).
    function timDuongDi(
        address viDau,
        address viCuoi
    ) external view returns (uint256[] memory txIds) {
        require(viTonTai[viDau] && viTonTai[viCuoi], "Vi chua ton tai.");
        require(viDau != viCuoi, "Chon hai vi khac nhau de truy vet.");

        uint256 n = cacGiaoDich.length;
        if (n == 0) {
            return new uint256[](0);
        }

        // Luu cay truy vet trong memory: moi vi da tham gan voi cha va txId dan toi no.
        address[] memory daTham = new address[](n + 1);
        uint256[] memory chaIdx = new uint256[](n + 1);
        uint256[] memory txDanToi = new uint256[](n + 1);
        uint256 soDaTham = 1;
        daTham[0] = viDau;

        uint256 dichIdx = type(uint256).max;
        for (uint256 i = 0; i < n; i++) {
            GiaoDich memory gd = cacGiaoDich[i];
            uint256 idxNguon = _timViTrongMang(daTham, soDaTham, gd.tuVi);
            if (idxNguon != type(uint256).max) {
                uint256 idxDich = _timViTrongMang(daTham, soDaTham, gd.denVi);
                if (idxDich == type(uint256).max) {
                    daTham[soDaTham] = gd.denVi;
                    chaIdx[soDaTham] = idxNguon;
                    txDanToi[soDaTham] = gd.txId;
                    if (gd.denVi == viCuoi) {
                        dichIdx = soDaTham;
                        break;
                    }
                    soDaTham++;
                }
            }
        }

        if (dichIdx == type(uint256).max) {
            return new uint256[](0);
        }

        // Lan nguoc tu viCuoi ve viDau de tao mang txId dung chieu.
        uint256 doDai = 0;
        uint256 cur = dichIdx;
        while (cur != 0) {
            doDai++;
            cur = chaIdx[cur];
        }
        txIds = new uint256[](doDai);
        cur = dichIdx;
        for (uint256 k = doDai; k > 0; k--) {
            txIds[k - 1] = txDanToi[cur];
            cur = chaIdx[cur];
        }
    }

    /// @notice Tinh hash cho 1 giao dich (noi chuoi voi prevHash).
    function tinhHashGiaoDich(
        uint256 txId,
        uint256 thoiGianTx,
        address tuVi,
        address denVi,
        uint256 soTien,
        bytes32 prevHash
    ) public pure returns (bytes32) {
        return keccak256(abi.encodePacked(txId, thoiGianTx, tuVi, denVi, soTien, prevHash));
    }

    /// @notice Xac minh lien ket hash-chain va thu tu thoi gian cua toan bo so cai giao dich.
    function kiemTraChuoi() external view returns (bool hopLe, string memory thongBao) {
        bytes32 hashTruoc = bytes32(0);
        uint256 thoiGianTruoc = 0;

        for (uint256 i = 0; i < cacGiaoDich.length; i++) {
            GiaoDich memory gd = cacGiaoDich[i];
            if (gd.txId != i + 1) {
                return (false, "Sai thu tu txId.");
            }
            if (gd.prevHash != hashTruoc) {
                return (false, "Sai lien ket prevHash.");
            }
            if (gd.thoiGian < thoiGianTruoc) {
                return (false, "Thoi gian di lui.");
            }
            bytes32 hashTinhLai = tinhHashGiaoDich(
                gd.txId,
                gd.thoiGian,
                gd.tuVi,
                gd.denVi,
                gd.soTien,
                gd.prevHash
            );
            if (gd.txHash != hashTinhLai) {
                return (false, "Sai hash giao dich.");
            }
            hashTruoc = gd.txHash;
            thoiGianTruoc = gd.thoiGian;
        }

        if (thoiGian < thoiGianTruoc) {
            return (false, "Dong ho mo phong di lui.");
        }
        return (true, "Hash-chain va thoi gian hop le.");
    }

    // -------------------------------------------------------------------------
    // Ham doc du lieu tien ich (Getters)
    // -------------------------------------------------------------------------

    function soLuongVi() external view returns (uint256) {
        return danhSachVi.length;
    }

    function soLuongGiaoDich() external view returns (uint256) {
        return cacGiaoDich.length;
    }

    function soLuongSAR() external view returns (uint256) {
        return baoCaoSAR.length;
    }

    function layLyDoSAR(uint256 sarId) external view returns (LyDo[] memory) {
        require(sarId >= 1 && sarId <= baoCaoSAR.length, "Khong tim thay SAR.");
        return lyDoTheoSAR[sarId];
    }

    // -------------------------------------------------------------------------
    // Cac ham noi bo (Internal helpers - tranh loi Stack too deep)
    // -------------------------------------------------------------------------

    function _lapBaoCaoSAR(
        uint256 txId,
        uint8 diem,
        MucRuiRo muc,
        LyDo[] memory lyDo
    ) internal {
        GiaoDich memory gd = cacGiaoDich[txId - 1];
        uint256 sarId = baoCaoSAR.length + 1;
        baoCaoSAR.push(
            BaoCaoSAR({
                sarId: sarId,
                txId: txId,
                thoiGian: gd.thoiGian,
                tuVi: gd.tuVi,
                denVi: gd.denVi,
                soTien: gd.soTien,
                diem: diem,
                muc: muc,
                trangThai: "CHO_XU_LY"
            })
        );
        for (uint256 i = 0; i < lyDo.length; i++) {
            lyDoTheoSAR[sarId].push(lyDo[i]);
        }
        emit BaoCaoSARDaLap(sarId, txId, diem);
    }

    function _kiemTraTheoDoiVaLanTruyen(
        GiaoDich memory txHienTai
    ) internal view returns (bool coCanhBao, LyDo memory lyDo) {
        if (viTheoDoi[txHienTai.tuVi] || viTheoDoi[txHienTai.denVi]) {
            return (
                true,
                LyDo({
                    ma: "VI_THEO_DOI",
                    diem: 60,
                    giaiDoan: GiaiDoan.DinhDanhDoiTuong,
                    moTa: "Vi gui/nhan thuoc watchlist."
                })
            );
        }

        uint8 buoc = _buocRuiRo(txHienTai.tuVi);
        if (buoc == 1) {
            return (
                true,
                LyDo({
                    ma: "LAN_TRUYEN_RUI_RO",
                    diem: 40,
                    giaiDoan: GiaiDoan.Layering,
                    moTa: "Nhan tu vi theo doi (F1)."
                })
            );
        }
        if (buoc == 2) {
            return (
                true,
                LyDo({
                    ma: "LAN_TRUYEN_RUI_RO",
                    diem: 20,
                    giaiDoan: GiaiDoan.Layering,
                    moTa: "Lien he F2 voi vi theo doi."
                })
            );
        }
        return (false, lyDo);
    }

    // 0: vi theo doi; 1/2: F1/F2; 3: chua co lien he trong phien hien tai.
    function _buocRuiRo(address vi) internal view returns (uint8) {
        if (viTheoDoi[vi]) return 0;
        KhoangCachRuiRo storage kc = khoangCachRuiRo[vi];
        return kc.phien == phienTheoDoi ? kc.buoc : 3;
    }

    // Cap nhat O(1) theo thu tu giao dich; giu nguyen logic khoang cach F1/F2.
    function _ghiNhanLanTruyen(GiaoDich storage gd) internal {
        uint8 buocNguon = _buocRuiRo(gd.tuVi);
        if (buocNguon < 2 && buocNguon + 1 < _buocRuiRo(gd.denVi)) {
            khoangCachRuiRo[gd.denVi] = KhoangCachRuiRo(phienTheoDoi, buocNguon + 1);
        }
    }

    // Tim dau cua so bang cach duyet nguoc va dung ngay khi qua 60 giay.
    // Moi chuyen tien tang it nhat 10 giay: toi da 6 giao dich truoc con trong cua so.
    function _dauCuaSo(GiaoDich memory txHienTai) internal view returns (uint256 dau) {
        dau = txHienTai.txId - 1;
        while (dau > 0) {
            if (txHienTai.thoiGian - cacGiaoDich[dau - 1].thoiGian > CUA_SO) break;
            dau--;
        }
    }

    function _thongKeGuiGanDay(
        GiaoDich memory txHienTai
    ) internal view returns (ThongKeGuiGanDay memory tk) {
        uint256 soTxTruoc = txHienTai.txId - 1;
        uint256 dau = _dauCuaSo(txHienTai);
        address[] memory viNhan = new address[](soTxTruoc - dau + 1);
        uint256 soViNhan = 0;

        // Xet cac giao dich truoc trong cua so 60s cua cung nguon gui.
        for (uint256 i = dau; i < soTxTruoc; i++) {
            GiaoDich memory gd = cacGiaoDich[i];
            if (gd.tuVi == txHienTai.tuVi) {
                tk.tongSoLanGui++;
                if (gd.soTien < NGUONG_LON) {
                    tk.soKhoanNho++;
                    tk.tongNho += gd.soTien;
                }
                if (_timViTrongMang(viNhan, soViNhan, gd.denVi) == type(uint256).max) {
                    viNhan[soViNhan++] = gd.denVi;
                }
            }
        }

        // Cong them chinh giao dich hien tai.
        tk.tongSoLanGui++;
        if (txHienTai.soTien < NGUONG_LON) {
            tk.soKhoanNho++;
            tk.tongNho += txHienTai.soTien;
        }
        if (_timViTrongMang(viNhan, soViNhan, txHienTai.denVi) == type(uint256).max) {
            viNhan[soViNhan++] = txHienTai.denVi;
        }
        tk.soViNhanKhacNhau = soViNhan;
    }

    function _tongVuaNhanGanDay(GiaoDich memory txHienTai) internal view returns (uint256 tong) {
        uint256 soTxTruoc = txHienTai.txId - 1;
        for (uint256 i = _dauCuaSo(txHienTai); i < soTxTruoc; i++) {
            GiaoDich memory gd = cacGiaoDich[i];
            if (gd.denVi == txHienTai.tuVi) {
                tong += gd.soTien;
            }
        }
    }

    function _coDuongDiGanDay(
        GiaoDich memory txHienTai,
        address viDau,
        address viCuoi
    ) internal view returns (bool) {
        uint256 soTxTruoc = txHienTai.txId - 1;
        if (soTxTruoc == 0) {
            return false;
        }
        uint256 dau = _dauCuaSo(txHienTai);
        address[] memory daTham = new address[](soTxTruoc - dau + 1);
        uint256 soDaTham = 1;
        daTham[0] = viDau;

        for (uint256 i = dau; i < soTxTruoc; i++) {
            GiaoDich memory gd = cacGiaoDich[i];
            if (_timViTrongMang(daTham, soDaTham, gd.tuVi) != type(uint256).max) {
                if (gd.denVi == viCuoi) {
                    return true;
                }
                if (_timViTrongMang(daTham, soDaTham, gd.denVi) == type(uint256).max) {
                    daTham[soDaTham++] = gd.denVi;
                }
            }
        }
        return false;
    }

    function _timViTrongMang(
        address[] memory mang,
        uint256 doDai,
        address mucTieu
    ) internal pure returns (uint256) {
        for (uint256 i = 0; i < doDai; i++) {
            if (mang[i] == mucTieu) {
                return i;
            }
        }
        return type(uint256).max;
    }

}
