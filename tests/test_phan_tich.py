"""Kiem thu cho module phan_tich (BoPhanTich, tong_hop, tra_loi_cau_hoi)."""

from __future__ import annotations

import copy
import logging
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

GOC_KHO = Path(__file__).resolve().parents[1]
if str(GOC_KHO) not in sys.path:
    sys.path.insert(0, str(GOC_KHO))

import chay  # noqa: E402
from nhom30_thuc_don_nypl import tong_hop, tra_loi_cau_hoi  # noqa: E402
from nhom30_thuc_don_nypl.cau_hinh import CauHinh  # noqa: E402
from nhom30_thuc_don_nypl.lop_co_so import (  # noqa: E402
    BangRongError,
    CotToanThieuError,
    LoiCauHinhError,
    LoiDuAnError,
    ThieuCotError,
)
from nhom30_thuc_don_nypl.phan_tich import BoPhanTich  # noqa: E402


def _tao_bang_sach_mau(so_lan_lap: int = 1) -> pd.DataFrame:
    """Tao bang da lam sach mau (so_lan_lap=15 de du nguong 30 moi venue)."""
    n = 6 * so_lan_lap
    return pd.DataFrame(
        {
            "menu_item_id": list(range(1, n + 1)),
            "menu_page_id": list(range(101, 101 + n)),
            "menu_id": [10, 20, 30, 40, 50, 60] * so_lan_lap,
            "dish_id": [1001, 1001, 1002, 1001, 1002, 1003] * so_lan_lap,
            "dish_name": ["Coffee", "Coffee", "Soup", "Coffee", "Soup", "Tea"] * so_lan_lap,
            "price": [0.10, 0.20, 0.50, 1.00, 2.00, 9.99] * so_lan_lap,
            "high_price": [0.15, 0.25, 0.60, 1.20, 2.50, 10.0] * so_lan_lap,
            "menu_date": [
                "1895-05-01",
                "1898-06-01",
                "1899-07-01",
                "1960-01-10",
                "1965-03-20",
                "1965-04-01",
            ]
            * so_lan_lap,
            "currency": ["Dollars", "Dollars", "Dollars", "Dollars", "Dollars", "Francs"]
            * so_lan_lap,
            "currency_symbol": ["$", "$", "$", "$", "$", "F"] * so_lan_lap,
            "venue": ["COMMERCIAL", "COMMERCIAL", "HOTEL", "HOTEL", "HOTEL", "HOTEL"]
            * so_lan_lap,
        }
    )


def _cau_hinh_tuy_chinh(**sua_phan_tich: object) -> CauHinh:
    """Doc cau_hinh.yaml that va thay cac tham so trong muc phan_tich."""
    with (GOC_KHO / "cau_hinh.yaml").open(encoding="utf-8") as f:
        du_lieu = yaml.safe_load(f)
    du_lieu = copy.deepcopy(du_lieu)
    du_lieu["phan_tich"].update(sua_phan_tich)
    return CauHinh(du_lieu)


def test_tong_hop_truong_hop_thuong() -> None:
    """Kiem tra tong_hop tinh dung count, median, mean theo nhom."""
    df = _tao_bang_sach_mau()
    kq = tong_hop(df, ["venue"]).set_index("venue")

    assert int(kq.loc["COMMERCIAL", "so_luong"]) == 2
    assert float(kq.loc["COMMERCIAL", "gia_trung_vi"]) == pytest.approx(0.15)
    assert float(kq.loc["COMMERCIAL", "gia_trung_binh"]) == pytest.approx(0.15)
    assert int(kq.loc["HOTEL", "so_luong"]) == 4
    assert float(kq.loc["HOTEL", "gia_trung_vi"]) == pytest.approx(1.50)


def test_tong_hop_bang_rong() -> None:
    """Ca bien: bang rong phat BangRongError."""
    df = _tao_bang_sach_mau().iloc[0:0]
    with pytest.raises(BangRongError):
        tong_hop(df, ["venue"])


def test_tong_hop_thieu_cot_bat_buoc() -> None:
    """Ca bien: thieu cot trong `theo` phat ThieuCotError."""
    df = _tao_bang_sach_mau()
    with pytest.raises(ThieuCotError):
        tong_hop(df, ["cot_khong_ton_tai"])


def test_tong_hop_cot_toan_gia_tri_thieu() -> None:
    """Ca bien: cot price toan NaN phat CotToanThieuError."""
    df = _tao_bang_sach_mau()
    df["price"] = float("nan")
    with pytest.raises(CotToanThieuError):
        tong_hop(df, ["venue"])


def test_tra_loi_cau_hoi_truong_hop_thuong() -> None:
    """Kiem tra tra_loi_cau_hoi loc dung USD 1880-1980 khi dat nguong mac dinh."""
    df = _tao_bang_sach_mau(so_lan_lap=15)
    kq = tra_loi_cau_hoi(df)

    assert kq["so_dong_usd_hop_le"] == 75
    assert kq["thap_ky_dau"] == 1890
    assert kq["thap_ky_cuoi"] == 1960
    assert kq["gia_trung_vi_thap_ky_dau_usd"] == pytest.approx(0.20)
    assert kq["gia_trung_vi_thap_ky_cuoi_usd"] == pytest.approx(1.50)
    assert kq["ty_le_tang_gia_theo_thap_ky"] == pytest.approx(7.50)
    assert kq["venue_cao_nhat"] == "HOTEL"
    assert kq["venue_thap_nhat"] == "COMMERCIAL"
    assert kq["ty_so_venue_cao_tren_thap"] == pytest.approx(6.67)


def test_tra_loi_cau_hoi_bang_rong() -> None:
    """Ca bien: bang rong phat BangRongError."""
    df = _tao_bang_sach_mau().iloc[0:0]
    with pytest.raises(BangRongError):
        tra_loi_cau_hoi(df)


def test_tra_loi_cau_hoi_thieu_cot() -> None:
    """Ca bien: thieu cot bat buoc phat ThieuCotError."""
    df = _tao_bang_sach_mau().drop(columns=["venue"])
    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(df)


def test_tra_loi_cau_hoi_khong_co_du_lieu_usd() -> None:
    """Ca bien: khong co dong USD nao trong giai doan phat LoiDuAnError."""
    df = _tao_bang_sach_mau()
    df["currency"] = "Francs"
    with pytest.raises(LoiDuAnError):
        tra_loi_cau_hoi(df)


def test_bo_phan_tich_tai_su_dung_cau_hinh_tuy_chinh_khong_can_yaml_mac_dinh(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """Task 1 & 2: chay --cau-hinh rieng.yaml khi khong co cau_hinh.yaml mac dinh."""
    with (GOC_KHO / "cau_hinh.yaml").open(encoding="utf-8") as f:
        du_lieu = yaml.safe_load(f)

    du_lieu["phan_tich"]["tien_te_muc_tieu"] = "Francs"
    du_lieu["phan_tich"]["nam_bat_dau"] = 1950
    du_lieu["phan_tich"]["nam_ket_thuc"] = 1980
    du_lieu["phan_tich"]["so_luong_toi_thieu_moi_nhom"] = 1
    du_lieu["phan_tich"]["gia_toi_thieu"] = 1.0
    du_lieu["phan_tich"]["tep_bang"] = {
        "theo_thap_ky": "rieng_1.csv",
        "theo_venue": "rieng_2.csv",
        "top_mon": "rieng_3.csv",
        "thap_ky_venue": "rieng_4.csv",
    }

    (tmp_path / "data" / "processed").mkdir(parents=True)
    _tao_bang_sach_mau().to_csv(
        tmp_path / "data" / "processed" / "nypl_sach.csv", index=False, encoding="utf-8"
    )
    (tmp_path / "rieng.yaml").write_text(yaml.safe_dump(du_lieu, sort_keys=False), encoding="utf-8")

    # Neu BoPhanTich tu goi _tai_cau_hinh_mac_dinh() o CWD khong co cau_hinh.yaml thi se loi
    thu_muc_rong = tmp_path / "khong_co_yaml_mac_dinh"
    thu_muc_rong.mkdir()
    monkeypatch.chdir(thu_muc_rong)

    ma = chay.main(["--giai-doan", "phan-tich", "--cau-hinh", "rieng.yaml"], thu_muc_goc=tmp_path)
    assert ma == 0
    assert capsys.readouterr().out.strip() == "[xong] phan-tich"
    for ten in ("rieng_1.csv", "rieng_2.csv", "rieng_3.csv", "rieng_4.csv"):
        assert (tmp_path / "ket_qua" / "bang" / ten).is_file()


def test_du_lieu_muc_tieu_loc_vector_va_khong_sua_dau_vao() -> None:
    """Task 3: loc dung NaN, NaT, inf, gia <= nguong, ten mon rong va khong sua df."""
    df = pd.DataFrame(
        {
            "price": [float("nan"), float("inf"), 0.0, -2.0, 1.5, 2.5, 3.0],
            "menu_date": [
                "1900-01-01",
                "1900-01-01",
                "1900-01-01",
                "1900-01-01",
                "khong-hop-le",
                "1910-05-01",
                "1920-06-01",
            ],
            "currency": ["Dollars"] * 7,
            "venue": ["HOTEL"] * 7,
            "dish_name": ["A", "B", "C", "D", "E", "   ", "Tea"],
        }
    )
    ban_dau = df.copy(deep=True)
    ch = _cau_hinh_tuy_chinh(so_luong_toi_thieu_moi_nhom=1, gia_toi_thieu=0.0)
    pt = BoPhanTich(df, ch)
    kq = pt.du_lieu_muc_tieu()

    pd.testing.assert_frame_equal(df, ban_dau)
    assert len(kq) == 1
    assert kq["dish_name"].iloc[0] == "Tea"
    assert int(kq["nam"].iloc[0]) == 1920
    assert int(kq["thap_ky"].iloc[0]) == 1920


def test_bang_theo_venue_va_bang_cheo_khong_du_nguong_phat_loi() -> None:
    """Task 4: khong ha nguong khi thieu nhom dat so_luong_toi_thieu_moi_nhom."""
    df = _tao_bang_sach_mau(so_lan_lap=1)  # COMMERCIAL=2, HOTEL=3 < 30
    pt = BoPhanTich(df, _cau_hinh_tuy_chinh(so_luong_toi_thieu_moi_nhom=30))

    with pytest.raises(LoiDuAnError, match="30"):
        pt.bang_theo_venue()
    with pytest.raises(LoiDuAnError, match="30"):
        pt.bang_cheo_thap_ky_venue()
    with pytest.raises(LoiDuAnError, match="30"):
        pt.tra_loi_cau_hoi()


def test_tra_loi_cau_hoi_chi_mot_venue_dat_nguong(caplog) -> None:
    """Task 4: khi chi con 1 venue dat nguong thi ty so bang 1.0 va ghi canh bao."""
    df = _tao_bang_sach_mau(so_lan_lap=1)  # HOTEL co 3 dong USD, COMMERCIAL co 2 dong USD
    pt = BoPhanTich(df, _cau_hinh_tuy_chinh(so_luong_toi_thieu_moi_nhom=3))
    with caplog.at_level(logging.WARNING, logger="nhom30_thuc_don_nypl.phan_tich"):
        kq = pt.tra_loi_cau_hoi()

    assert kq["venue_cao_nhat"] == "HOTEL"
    assert kq["venue_thap_nhat"] == "HOTEL"
    assert kq["ty_so_venue_cao_tren_thap"] == pytest.approx(1.0)
    assert any("Chi co 1 nhom venue" in m for m in caplog.messages)


def test_tra_loi_cau_hoi_dong_hang_venue_va_ty_so_truoc_lam_tron() -> None:
    """Task 6: ghi nhan tat ca venue dong hang, giu dau phay trong ten va chia truoc lam tron."""
    df = pd.DataFrame(
        {
            "price": [0.124, 0.124, 0.124, 0.124, 0.304, 0.304],
            "menu_date": ["1900-01-01"] * 6,
            "currency": ["Dollars"] * 6,
            "venue": ["MIL", "MIL", "AA", "AA", "HOTEL,RESTAURANT", "LUXURY"],
            "dish_name": ["Coffee", "Tea", "Coffee", "Tea", "Steak", "Steak"],
        }
    )
    pt = BoPhanTich(df, _cau_hinh_tuy_chinh(so_luong_toi_thieu_moi_nhom=1))
    kq = pt.tra_loi_cau_hoi()

    assert kq["venue_cao_nhat"] == "HOTEL,RESTAURANT | LUXURY"
    assert kq["venue_thap_nhat"] == "AA | MIL"
    assert kq["gia_trung_vi_venue_cao_nhat_usd"] == pytest.approx(0.30)
    assert kq["gia_trung_vi_venue_thap_nhat_usd"] == pytest.approx(0.12)
    # 0.304 / 0.124 = 2.4516 -> 2.45 (khac voi 0.30 / 0.12 = 2.50 neu lam tron truoc)
    assert kq["ty_so_venue_cao_tren_thap"] == pytest.approx(2.45)


def test_chon_top_mon_dong_hang_sap_xep_xac_dinh() -> None:
    """Task 6 & 8: khi cac mon dong hang so lan xuat hien thi chon xac dinh theo alphabet."""
    df = pd.DataFrame(
        {
            "price": [1.0, 2.0, 3.0],
            "menu_date": ["1900-01-01"] * 3,
            "currency": ["Dollars"] * 3,
            "venue": ["HOTEL"] * 3,
            "dish_name": ["Zebra", "Apple", "Mango"],
        }
    )
    pt = BoPhanTich(df, _cau_hinh_tuy_chinh(top_n_mon_pho_bien=2, so_luong_toi_thieu_moi_nhom=1))
    bang_mon = pt.bang_top_mon()
    assert bang_mon["dish_name"].tolist() == ["Apple", "Mango"]
    assert pt.tra_loi_cau_hoi()["mon_pho_bien_nhat"] == "Apple | Mango"


def test_logging_loc_tuan_tu_bat_bien_va_khong_lap(caplog, tmp_path: Path) -> None:
    """Task 7: dem tuan tu khong trung dong va khong ghi lap log tren cung BoPhanTich."""
    df = pd.DataFrame(
        {
            "price": [1.0, 0.0, 2.0, 3.0, 4.0],
            "menu_date": ["1900-01-01", "1900-01-01", "1800-01-01", "1905-01-01", "1905-01-01"],
            "currency": ["Francs", "Dollars", "Dollars", "Dollars", "Dollars"],
            "venue": ["HOTEL", "HOTEL", "HOTEL", None, "HOTEL"],
            "dish_name": ["A", "B", "C", "D", "E"],
        }
    )
    pt = BoPhanTich(df, _cau_hinh_tuy_chinh(so_luong_toi_thieu_moi_nhom=1))
    with caplog.at_level(logging.INFO, logger="nhom30_thuc_don_nypl.phan_tich"):
        pt.tra_loi_cau_hoi()
        pt.xuat_cac_bang(tmp_path / "bang")
        pt.du_lieu_muc_tieu(yeu_cau_venue=True)

    log_loc_chung = [
        m for m in caplog.messages if "Loc du lieu muc tieu (yeu_cau_venue=False" in m
    ]
    log_loc_venue_rieng = [
        m for m in caplog.messages if "Loc rieng cho venue:" in m
    ]
    log_loc_venue = [
        m for m in caplog.messages if "Loc du lieu muc tieu (yeu_cau_venue=True" in m
    ]
    assert len(log_loc_chung) == 1
    assert len(log_loc_venue_rieng) == 1
    assert len(log_loc_venue) == 1
    assert (
        "vao=5, ra=2, tong_loai=3 [tien_te=1, ngay=1, gia=1, ten_mon=0, venue=0]"
        in log_loc_chung[0]
    )
    assert "vao=2, ra=1, bi_loai_thieu_venue=1" in log_loc_venue_rieng[0]
    assert (
        "vao=5, ra=1, tong_loai=4 [tien_te=1, ngay=1, gia=1, ten_mon=0, venue=1]"
        in log_loc_venue[0]
    )


def test_xuat_cac_bang_chan_thoat_thu_muc(tmp_path: Path) -> None:
    """Task 2: xuat_cac_bang chan ten tep thoat ra ngoai thu muc bang chi dinh."""
    ch = _cau_hinh_tuy_chinh(so_luong_toi_thieu_moi_nhom=1)
    pt = BoPhanTich(_tao_bang_sach_mau(), ch)
    pt._tep_bang["theo_thap_ky"] = "../thoat_ra.csv"
    with pytest.raises(LoiCauHinhError):
        pt.xuat_cac_bang(tmp_path / "bang")


def test_du_lieu_muc_tieu_menu_date_nam_float_va_hon_hop() -> None:
    """Phan tich dung khi menu_date la float 1900.0 (khong ep thanh 1970) hoac mix YYYY."""
    df = _tao_bang_sach_mau().iloc[:4].copy().reset_index(drop=True)
    df["menu_date"] = pd.Series([1900.0, "1910", "1950-06-01", float("nan")], dtype=object)
    ch = _cau_hinh_tuy_chinh(so_luong_toi_thieu_moi_nhom=1)
    muc_tieu = BoPhanTich(df, ch).du_lieu_muc_tieu()
    assert list(muc_tieu["nam"]) == [1900, 1910, 1950]
    assert list(muc_tieu["thap_ky"]) == [1900, 1910, 1950]
