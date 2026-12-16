"""Kiem thu cho module phan_tich (BoPhanTich, tong_hop, tra_loi_cau_hoi)."""

from __future__ import annotations

import pandas as pd
import pytest

from nhom30_thuc_don_nypl import tong_hop, tra_loi_cau_hoi
from nhom30_thuc_don_nypl.lop_co_so import (
    BangRongError,
    CotToanThieuError,
    LoiDuAnError,
    ThieuCotError,
)


def _tao_bang_sach_mau() -> pd.DataFrame:
    """Tao bang da lam sach nho de kiem thu phan tich va doi chieu tinh tay."""
    return pd.DataFrame(
        {
            "menu_item_id": [1, 2, 3, 4, 5, 6],
            "menu_page_id": [101, 102, 103, 104, 105, 106],
            "menu_id": [10, 20, 30, 40, 50, 60],
            "dish_id": [1001, 1001, 1002, 1001, 1002, 1003],
            "dish_name": ["Coffee", "Coffee", "Soup", "Coffee", "Soup", "Tea"],
            "price": [0.10, 0.20, 0.50, 1.00, 2.00, 9.99],
            "high_price": [0.15, 0.25, 0.60, 1.20, 2.50, 10.0],
            "menu_date": [
                "1895-05-01",
                "1898-06-01",
                "1899-07-01",
                "1960-01-10",
                "1965-03-20",
                "1965-04-01",
            ],
            "currency": ["Dollars", "Dollars", "Dollars", "Dollars", "Dollars", "Francs"],
            "currency_symbol": ["$", "$", "$", "$", "$", "F"],
            "venue": ["COMMERCIAL", "COMMERCIAL", "HOTEL", "HOTEL", "HOTEL", "HOTEL"],
        }
    )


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
    """Kiem tra tra_loi_cau_hoi loc dung USD 1880-1980 va tinh dung ty le."""
    df = _tao_bang_sach_mau()
    kq = tra_loi_cau_hoi(df)

    assert kq["so_dong_usd_hop_le"] == 5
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

