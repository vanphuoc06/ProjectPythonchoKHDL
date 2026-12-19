"""Kiem thu lop CauHinh: doc YAML, kiem tra kieu, duong dan va mien gia tri."""

import copy
from pathlib import Path

import pytest
import yaml

from nhom30_thuc_don_nypl.cau_hinh import CauHinh
from nhom30_thuc_don_nypl.lop_co_so import LoiCauHinhError

GOC_KHO = Path(__file__).resolve().parents[1]


@pytest.fixture
def du_lieu() -> dict:
    """Cau hinh toi thieu hop le, moi test tu sua ban sao."""
    return {
        "du_an": {"seed": 1},
        "duong_dan": {
            "thu_muc_raw": "data/raw",
            "tep_raw": {
                "menu": "Menu.csv",
                "menu_page": "MenuPage.csv",
                "dish": "Dish.csv",
                "menu_item": "MenuItem.csv",
            },
            "du_lieu_trung_gian": "data/interim/a.csv",
            "du_lieu_sach": "data/processed/b.csv",
            "thu_muc_hinh": "ket_qua/hinh",
            "thu_muc_bang": "ket_qua/bang",
            "tep_tom_tat": "ket_qua/tom_tat.json",
            "tep_nhat_ky": "ket_qua/nhat_ky.log",
        },
        "nap_du_lieu": {
            "ma_hoa": "utf-8",
            "kieu_ghep": "left",
            "cot_bo_qua": ["keywords", "language", "location_type"],
            "cot_bat_buoc": {
                "menu": ["id", "date", "currency", "currency_symbol", "venue"],
                "menu_page": ["id", "menu_id"],
                "dish": ["id", "name"],
                "menu_item": ["id", "menu_page_id", "dish_id", "price", "high_price"],
            },
        },
        "lam_sach": {"nam_hop_le": {"min": 1800, "max": 2026}},
        "phan_tich": {"nam_bat_dau": 1880, "nam_ket_thuc": 1980},
        "bieu_do": {"dpi": 150},
    }


def _sua(du_lieu: dict, *khoa_va_gia_tri) -> dict:
    """Tra ve ban sao da gan gia tri moi tai khoa long nhau (khoa..., gia_tri)."""
    ban_sao = copy.deepcopy(du_lieu)
    *khoa, gia_tri = khoa_va_gia_tri
    goc = ban_sao
    for ten in khoa[:-1]:
        goc = goc[ten]
    goc[khoa[-1]] = gia_tri
    return ban_sao


def test_tu_tep_yaml_that():
    """Kiem tra doc tep cau_hinh.yaml that tai goc kho."""
    ch = CauHinh.tu_tep(GOC_KHO / "cau_hinh.yaml")
    assert ch.seed == 20262
    assert ch.kieu_ghep == "left"
    assert set(ch.tep_raw) == {"menu", "menu_page", "dish", "menu_item"}


def test_tu_tep_nhan_duong_dan_tuyet_doi(tmp_path, du_lieu):
    """Kiem tra tu_tep doc duoc tep YAML theo duong dan tuyet doi."""
    tep = tmp_path / "cau_hinh_tam.yaml"
    tep.write_text(yaml.safe_dump(du_lieu), encoding="utf-8")
    assert CauHinh.tu_tep(tep).dpi == 150


def test_tu_tep_tep_khong_ton_tai(tmp_path):
    """Kiem tra phat LoiCauHinhError khi tep YAML khong ton tai."""
    with pytest.raises(LoiCauHinhError):
        CauHinh.tu_tep(tmp_path / "khong_co.yaml")


def test_tu_tep_yaml_sai_cu_phap(tmp_path):
    """Kiem tra phat LoiCauHinhError khi tep YAML sai cu phap."""
    tep = tmp_path / "hong.yaml"
    tep.write_text("du_an: [chua dong ngoac", encoding="utf-8")
    with pytest.raises(LoiCauHinhError):
        CauHinh.tu_tep(tep)


def test_tu_tep_noi_dung_khong_phai_tu_dien(tmp_path):
    """Kiem tra phat LoiCauHinhError khi goc YAML khong phai tu dien."""
    tep = tmp_path / "danh_sach.yaml"
    tep.write_text("- a\n- b\n", encoding="utf-8")
    with pytest.raises(LoiCauHinhError):
        CauHinh.tu_tep(tep)


def test_khoi_tao_thieu_nhom(du_lieu):
    """Kiem tra phat LoiCauHinhError khi thieu nhom cau hinh bat buoc."""
    del du_lieu["bieu_do"]
    with pytest.raises(LoiCauHinhError):
        CauHinh(du_lieu)


def test_khoi_tao_nhom_sai_kieu(du_lieu):
    """Kiem tra phat LoiCauHinhError khi mot nhom cau hinh khong phai dict."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "bieu_do", "mot chuoi"))


@pytest.mark.parametrize("gia_tri", [True, "1", 1.5])
def test_khoi_tao_seed_khong_phai_so_nguyen(du_lieu, gia_tri):
    """Kiem tra phat LoiCauHinhError khi seed khong phai so nguyen."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "du_an", "seed", gia_tri))


def test_khoi_tao_dpi_qua_thap(du_lieu):
    """Kiem tra phat LoiCauHinhError khi dpi nho hon nguong toi thieu."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "bieu_do", "dpi", 100))


def test_khoi_tao_nam_hop_le_nguoc(du_lieu):
    """Kiem tra phat LoiCauHinhError khi nam_hop_le.min lon hon max."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "lam_sach", "nam_hop_le", "min", 2100))


def test_khoi_tao_kieu_ghep_sai(du_lieu):
    """Kiem tra phat LoiCauHinhError khi kieu_ghep khong nam trong tap cho phep."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "nap_du_lieu", "kieu_ghep", "outer"))


def test_khoi_tao_ma_hoa_rong(du_lieu):
    """Kiem tra phat LoiCauHinhError khi nap_du_lieu.ma_hoa la chuoi rong."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "nap_du_lieu", "ma_hoa", "  "))


def test_khoi_tao_thieu_cot_bat_buoc_nguon(du_lieu):
    """Kiem tra phat LoiCauHinhError khi thieu danh sach cot bat buoc cua mot nguon."""
    ban_sao = copy.deepcopy(du_lieu)
    del ban_sao["nap_du_lieu"]["cot_bat_buoc"]["dish"]
    with pytest.raises(LoiCauHinhError):
        CauHinh(ban_sao)


@pytest.mark.parametrize(
    "gia_tri", ["D:Menu.csv", "D:\\Menu.csv", "\\Menu.csv", "/home/a", "", "  "]
)
def test_kiem_tra_duong_dan_tuong_doi_chan_gia_tri_sai(gia_tri):
    """Kiem tra chan duong dan tuyet doi, co o dia hoac rong."""
    with pytest.raises(LoiCauHinhError):
        CauHinh.kiem_tra_duong_dan_tuong_doi(gia_tri, "khoa")


@pytest.mark.parametrize("gia_tri", ["data/raw", "Menu.csv"])
def test_kiem_tra_duong_dan_tuong_doi_chap_nhan_gia_tri_dung(gia_tri):
    """Kiem tra chap nhan duong dan tuong doi hop le."""
    CauHinh.kiem_tra_duong_dan_tuong_doi(gia_tri, "khoa")


def test_khoi_tao_tep_raw_co_o_dia(du_lieu):
    """Kiem tra phat LoiCauHinhError va neu ro khoa khi tep_raw co ky tu o dia."""
    with pytest.raises(LoiCauHinhError) as loi:
        CauHinh(_sua(du_lieu, "duong_dan", "tep_raw", "dish", "D:Dish.csv"))
    assert "duong_dan.tep_raw.dish" in str(loi.value)


def test_lay_khoa_long_nhau(du_lieu):
    """Kiem tra lay gia tri theo chuoi khoa long nhau."""
    assert CauHinh(du_lieu).lay("bieu_do", "dpi") == 150


def test_lay_thieu_khoa(du_lieu):
    """Kiem tra phat LoiCauHinhError khi khoa can lay khong ton tai."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(du_lieu).lay("bieu_do", "khong_co")


def test_lay_gap_gia_tri_khong_phai_tu_dien(du_lieu):
    """Kiem tra phat LoiCauHinhError khi di sau qua gia tri khong phai dict."""
    with pytest.raises(LoiCauHinhError) as loi:
        CauHinh(du_lieu).lay("du_an", "seed", "con")
    assert "du_an.seed.con" in str(loi.value)


def test_eq_va_repr(du_lieu):
    """Kiem tra so sanh bang __eq__ va chuoi mo ta __repr__."""
    a, b = CauHinh(du_lieu), CauHinh(copy.deepcopy(du_lieu))
    assert a == b
    assert a != CauHinh(_sua(du_lieu, "du_an", "seed", 2))
    assert "seed=1" in repr(a)


@pytest.mark.parametrize("khoa", ["top_n_mon_pho_bien", "so_luong_toi_thieu_moi_nhom"])
@pytest.mark.parametrize("gia_tri", [0, -3, True, "10"])
def test_khoi_tao_phan_tich_nguong_nguyen_khong_hop_le(du_lieu, khoa, gia_tri):
    """Kiem tra phat LoiCauHinhError khi top_n hoac nguong nhom khong la so nguyen duong."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "phan_tich", khoa, gia_tri))


@pytest.mark.parametrize("gia_tri", [-0.1, float("nan"), float("inf"), True, "0"])
def test_khoi_tao_phan_tich_gia_toi_thieu_sai(du_lieu, gia_tri):
    """Kiem tra phat LoiCauHinhError khi gia_toi_thieu am, khong huu han hoac sai kieu."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "phan_tich", "gia_toi_thieu", gia_tri))


@pytest.mark.parametrize("gia_tri", [[], ["price", "price"], "price", [""]])
def test_khoi_tao_phan_tich_cot_bat_buoc_sai(du_lieu, gia_tri):
    """Kiem tra phat LoiCauHinhError khi cot_bat_buoc rong, trung hoac sai kieu."""
    with pytest.raises(LoiCauHinhError):
        CauHinh(_sua(du_lieu, "phan_tich", "cot_bat_buoc", gia_tri))


def test_khoi_tao_phan_tich_tep_bang_sai(du_lieu):
    """Kiem tra chan tep_bang thieu khoa, trung ten, khong phai csv hoac thoat thu muc."""
    tep_hop_le = {
        "theo_thap_ky": "b1.csv",
        "theo_venue": "b2.csv",
        "top_mon": "b3.csv",
        "thap_ky_venue": "b4.csv",
    }
    assert CauHinh(_sua(du_lieu, "phan_tich", "tep_bang", tep_hop_le)).lay("phan_tich", "tep_bang")

    for ban_hong in (
        {"theo_thap_ky": "b1.csv"},
        {**tep_hop_le, "top_mon": "b1.csv"},
        {**tep_hop_le, "top_mon": "../b3.csv"},
        {**tep_hop_le, "top_mon": "b3.txt"},
    ):
        with pytest.raises(LoiCauHinhError):
            CauHinh(_sua(du_lieu, "phan_tich", "tep_bang", ban_hong))
