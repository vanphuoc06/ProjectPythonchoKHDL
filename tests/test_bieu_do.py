"""Kiem thu cho module bieu_do (BoVeBieuDo, ve_bieu_do)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from nhom30_thuc_don_nypl import ve_bieu_do
from nhom30_thuc_don_nypl.lop_co_so import (
    BangRongError,
    CotToanThieuError,
    ThieuCotError,
)


def _tao_bang_ve_mau() -> pd.DataFrame:
    """Tao bang da lam sach du nguong (>= 30 moi venue) de kiem thu ve 5 bieu do."""
    so_lan = 15
    n = 4 * so_lan
    return pd.DataFrame(
        {
            "menu_item_id": list(range(1, n + 1)),
            "menu_page_id": list(range(101, 101 + n)),
            "menu_id": [10, 20, 30, 40] * so_lan,
            "dish_id": [1001, 1002, 1001, 1002] * so_lan,
            "dish_name": ["Coffee", "Soup", "Coffee", "Soup"] * so_lan,
            "price": [0.15, 0.35, 0.75, 1.25] * so_lan,
            "high_price": [0.20, 0.45, 0.90, 1.50] * so_lan,
            "menu_date": ["1900-01-01", "1905-05-01", "1950-06-01", "1955-08-01"] * so_lan,
            "currency": ["Dollars", "Dollars", "Dollars", "Dollars"] * so_lan,
            "currency_symbol": ["$", "$", "$", "$"] * so_lan,
            "venue": ["COMMERCIAL", "HOTEL", "COMMERCIAL", "HOTEL"] * so_lan,
        }
    )


def test_ve_bieu_do_truong_hop_thuong(tmp_path: Path) -> None:
    """Kiem tra ve_bieu_do tao du 5 tep PNG hop le trong thu_muc_ra."""
    df = _tao_bang_ve_mau()
    thu_muc_ra = tmp_path / "hinh"
    cac_tep = ve_bieu_do(df, thu_muc_ra)

    assert len(cac_tep) == 5
    for tep in cac_tep:
        assert tep.is_file()
        assert tep.suffix == ".png"
        assert tep.stat().st_size > 0
        assert tep.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_ve_bieu_do_bang_rong(tmp_path: Path) -> None:
    """Ca bien: bang rong phat BangRongError va khong tao tep."""
    df = _tao_bang_ve_mau().iloc[0:0]
    with pytest.raises(BangRongError):
        ve_bieu_do(df, tmp_path / "hinh")


def test_ve_bieu_do_thieu_cot(tmp_path: Path) -> None:
    """Ca bien: bang thieu cot bat buoc phat ThieuCotError."""
    df = _tao_bang_ve_mau().drop(columns=["dish_name"])
    with pytest.raises(ThieuCotError):
        ve_bieu_do(df, tmp_path / "hinh")


def test_ve_bieu_do_cot_toan_gia_tri_thieu(tmp_path: Path) -> None:
    """Ca bien: cot price toan NaN phat CotToanThieuError."""
    df = _tao_bang_ve_mau()
    df["price"] = float("nan")
    with pytest.raises(CotToanThieuError):
        ve_bieu_do(df, tmp_path / "hinh")

