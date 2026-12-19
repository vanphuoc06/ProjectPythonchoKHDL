"""Kiem thu cho module bieu_do (BoVeBieuDo, ve_bieu_do)."""

from __future__ import annotations

from pathlib import Path

from matplotlib.figure import Figure
import pandas as pd
import pytest
import yaml

from nhom30_thuc_don_nypl import ve_bieu_do
from nhom30_thuc_don_nypl.bieu_do import BoVeBieuDo
from nhom30_thuc_don_nypl.cau_hinh import CauHinh
from nhom30_thuc_don_nypl.lop_co_so import (
    BangRongError,
    CotToanThieuError,
    ThieuCotError,
)
from nhom30_thuc_don_nypl.phan_tich import BoPhanTich
import nhom30_thuc_don_nypl.phan_tich as phan_tich_mod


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


def test_bo_ve_bieu_do_dung_cau_hinh_tuy_chinh_khong_hardcode_usd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BoVeBieuDo uu tien phan_tich.cau_hinh va cap nhat nhan/tieu de theo YAML tuy chinh."""
    goc_yaml = Path(__file__).resolve().parents[1] / "cau_hinh.yaml"
    du_lieu = yaml.safe_load(goc_yaml.read_text(encoding="utf-8"))
    du_lieu["phan_tich"]["tien_te_muc_tieu"] = "Francs"
    du_lieu["phan_tich"]["nam_bat_dau"] = 1950
    du_lieu["phan_tich"]["nam_ket_thuc"] = 1970
    du_lieu["phan_tich"]["top_n_mon_pho_bien"] = 2
    du_lieu["phan_tich"]["so_luong_toi_thieu_moi_nhom"] = 1
    ch = CauHinh(du_lieu)

    def _cam_doc_mac_dinh() -> CauHinh:
        raise AssertionError("Khong duoc doc cau_hinh.yaml mac dinh khi da co CauHinh.")

    monkeypatch.setattr(phan_tich_mod, "_tai_cau_hinh_mac_dinh", _cam_doc_mac_dinh)

    df = pd.DataFrame(
        {
            "menu_item_id": [1, 2, 3, 4, 5, 6],
            "menu_page_id": [11, 12, 13, 14, 15, 16],
            "menu_id": [1, 1, 2, 2, 3, 3],
            "dish_id": [101, 102, 103, 101, 102, 101],
            "dish_name": ["Coffee", "Soup", "Cake", "Coffee", "Soup", "Coffee"],
            "price": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            "high_price": [1.5, 2.5, 3.5, 4.5, 5.5, 6.5],
            "menu_date": [
                "1952-01-01", "1955-05-01", "1961-06-01",
                "1963-07-01", "1968-08-01", "1970-09-01",
            ],
            "currency": ["Francs"] * 6,
            "currency_symbol": ["FF"] * 6,
            "venue": ["HOTEL", "HOTEL", "CLUB", "CLUB", "HOTEL", "CLUB"],
        }
    )

    hinh_ghi: list[dict[str, object]] = []
    savefig_goc = Figure.savefig

    def _ghi_kem_thu_thap(self: Figure, fname, *args, **kwargs):
        ax = self.axes[0]
        chu_giai = ax.get_legend()
        nhan_leg = [t.get_text() for t in chu_giai.get_texts()] if chu_giai else []
        hinh_ghi.append(
            {
                "ten": Path(fname).name,
                "tieu_de": ax.get_title(),
                "nhan_x": ax.get_xlabel(),
                "nhan_y": ax.get_ylabel(),
                "van_ban": [t.get_text() for t in ax.texts] + nhan_leg,
            }
        )
        return savefig_goc(self, fname, *args, **kwargs)

    monkeypatch.setattr(Figure, "savefig", _ghi_kem_thu_thap)

    pt = BoPhanTich(df, cau_hinh=ch)
    bo_ve = BoVeBieuDo(pt)
    cac_tep = bo_ve.ve_tat_ca(tmp_path / "hinh")

    assert len(cac_tep) == 5
    assert all(t.is_file() and t.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for t in cac_tep)
    assert len(hinh_ghi) == 5
    for thong_tin in hinh_ghi:
        tat_ca_chu = " ".join(
            [
                str(thong_tin["tieu_de"]),
                str(thong_tin["nhan_x"]),
                str(thong_tin["nhan_y"]),
                *thong_tin["van_ban"],
            ]
        )
        assert "Francs" in tat_ca_chu
        assert "USD" not in tat_ca_chu
        assert "1880\u20131980" not in tat_ca_chu
        assert "10 m\u00f3n" not in tat_ca_chu

    theo_ten = {m["ten"]: m for m in hinh_ghi}
    assert "Francs, 1950\u20131970" in str(theo_ten["h2_gia_theo_venue.png"]["tieu_de"])
    assert "2 m\u00f3n \u0103n ph\u1ed5 bi\u1ebfn nh\u1ea5t (Francs, 1950\u20131970)" in str(
        theo_ten["h3_top_mon_pho_bien.png"]["tieu_de"]
    )

