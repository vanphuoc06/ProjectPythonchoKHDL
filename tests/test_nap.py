"""Kiem thu nap.py va ham cong khai nap_du_lieu tren du lieu mau offline."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nhom30_thuc_don_nypl import nap_du_lieu
from nhom30_thuc_don_nypl.cau_hinh import CauHinh
from nhom30_thuc_don_nypl.lop_co_so import (
    BangRongError,
    CotToanThieuError,
    LoiNapDuLieuError,
    ThieuCotError,
)
from nhom30_thuc_don_nypl.nap import BoHopNhat

GOC_KHO = Path(__file__).resolve().parents[1]
THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"
COT_BAT_BUOC_SAU_NAP = {
    "menu_item_id",
    "menu_page_id",
    "menu_id",
    "dish_id",
    "dish_name",
    "price",
    "high_price",
    "menu_date",
    "currency",
    "currency_symbol",
    "venue",
}


def _sao_chep_mau(tmp_path: Path) -> Path:
    """Tao ban sao thu muc du_lieu_mau trong tmp_path de chinh sua cho ca bien."""
    dich = tmp_path / "mau"
    shutil.copytree(THU_MUC_MAU, dich)
    return dich


def test_nap_du_lieu_thu_muc_mau(caplog: pytest.LogCaptureFixture) -> None:
    """Kiem tra nap_du_lieu tra ve dung so dong, du 11 cot, dung kieu Int64 va ghi log."""
    truoc = sorted(p.name for p in THU_MUC_MAU.iterdir())
    with caplog.at_level(logging.INFO, logger="nhom30_thuc_don_nypl.nap"):
        df = nap_du_lieu(THU_MUC_MAU)
    sau = sorted(p.name for p in THU_MUC_MAU.iterdir())

    assert truoc == sau
    assert len(df) == 6
    assert COT_BAT_BUOC_SAU_NAP.issubset(df.columns)
    for cot_bo in ("keywords", "language", "location_type"):
        assert cot_bo not in df.columns
    assert not any(c.endswith(("_x", "_y")) for c in df.columns)
    assert str(df["menu_id"].dtype) == "Int64"
    assert str(df["dish_id"].dtype) == "Int64"
    assert str(df["menu_item_id"].dtype) == "int64"
    assert str(df["menu_page_id"].dtype) == "int64"

    assert caplog.messages == [
        "Ghep MenuPage theo 'menu_page_id' (left): vao=6, ra=6, khong_khop=0",
        "Ghep Menu theo 'menu_id' (left): vao=6, ra=6, khong_khop=1",
        "Ghep Dish theo 'dish_id' (left): vao=6, ra=6, khong_khop=2",
    ]


def test_nap_du_lieu_khong_co_cot_tuy_chon(tmp_path):
    """Kiem tra doc duoc bo CSV chi chua cac cot bat buoc (khong co cot tuy chon)."""
    thu_muc = _sao_chep_mau(tmp_path)
    pd.read_csv(thu_muc / "Menu.csv")[
        ["id", "date", "currency", "currency_symbol", "venue"]
    ].to_csv(thu_muc / "Menu.csv", index=False)
    pd.read_csv(thu_muc / "MenuPage.csv")[["id", "menu_id"]].to_csv(
        thu_muc / "MenuPage.csv", index=False
    )
    pd.read_csv(thu_muc / "Dish.csv")[["id", "name"]].to_csv(thu_muc / "Dish.csv", index=False)
    pd.read_csv(thu_muc / "MenuItem.csv")[
        ["id", "menu_page_id", "dish_id", "price", "high_price"]
    ].to_csv(thu_muc / "MenuItem.csv", index=False)

    df = nap_du_lieu(thu_muc)
    assert len(df) == 6
    assert COT_BAT_BUOC_SAU_NAP.issubset(df.columns)


def test_nap_du_lieu_kieu_ghep_inner(tmp_path: Path) -> None:
    """Kiem tra BoHopNhat voi kieu_ghep='inner' loc dong lech va van dem dung khong khop."""
    du_lieu = yaml.safe_load((GOC_KHO / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu["nap_du_lieu"]["kieu_ghep"] = "inner"
    tep_cau_hinh = tmp_path / "cau_hinh.yaml"
    tep_cau_hinh.write_text(yaml.safe_dump(du_lieu), encoding="utf-8")
    ch = CauHinh.tu_tep(tep_cau_hinh)
    bo_ghep = BoHopNhat.tu_thu_muc(THU_MUC_MAU, ch)
    df = bo_ghep.hop_nhat()

    assert len(bo_ghep) == 4
    assert "BoHopNhat(" in repr(bo_ghep)
    assert len(df) == 3
    assert bo_ghep.thong_ke_khong_khop == {"menu_page": 0, "menu": 1, "dish": 2}


def test_nap_du_lieu_bang_rong(tmp_path):
    """Kiem tra ca bien bang rong phat BangRongError."""
    thu_muc = _sao_chep_mau(tmp_path)
    (thu_muc / "MenuItem.csv").write_text(
        "id,menu_page_id,price,high_price,dish_id\n", encoding="utf-8"
    )
    with pytest.raises(BangRongError):
        nap_du_lieu(thu_muc)


def test_nap_du_lieu_thieu_cot_bat_buoc(tmp_path):
    """Kiem tra ca bien thieu cot bat buoc phat ThieuCotError."""
    thu_muc = _sao_chep_mau(tmp_path)
    df_menu = pd.read_csv(thu_muc / "Menu.csv").drop(columns=["venue"])
    df_menu.to_csv(thu_muc / "Menu.csv", index=False)
    with pytest.raises(ThieuCotError):
        nap_du_lieu(thu_muc)


def test_nap_du_lieu_cot_toan_thieu(tmp_path):
    """Kiem tra ca bien cot bat buoc toan gia tri thieu phat CotToanThieuError."""
    thu_muc = _sao_chep_mau(tmp_path)
    df_menu = pd.read_csv(thu_muc / "Menu.csv")
    df_menu["currency"] = pd.NA
    df_menu.to_csv(thu_muc / "Menu.csv", index=False)
    with pytest.raises(CotToanThieuError):
        nap_du_lieu(thu_muc)


@pytest.mark.parametrize("ten_tep", ["Dish.csv", "MenuItem.csv"])
def test_nap_du_lieu_khoa_chinh_trung(tmp_path: Path, ten_tep: str) -> None:
    """Kiem tra khoa chinh trung lap trong bang danh muc va bang mon tren trang."""
    thu_muc = _sao_chep_mau(tmp_path)
    tep = thu_muc / ten_tep
    df = pd.read_csv(tep)
    df.loc[1, "id"] = df.loc[0, "id"]
    df.to_csv(tep, index=False)

    with pytest.raises(LoiNapDuLieuError) as loi:
        nap_du_lieu(thu_muc)
    assert loi.value.tep == str(tep)
    assert loi.value.cot == "id"


@pytest.mark.parametrize("gia_tri", ["10.5", "bad"])
def test_nap_du_lieu_khoa_menu_id_sai_kieu(tmp_path: Path, gia_tri: str) -> None:
    """Kiem tra khoa ngoai sai kieu bao ro tep va cot."""
    thu_muc = _sao_chep_mau(tmp_path)
    tep = thu_muc / "MenuPage.csv"
    df = pd.read_csv(tep, dtype={"menu_id": "string"})
    df.loc[0, "menu_id"] = gia_tri
    df.to_csv(tep, index=False)

    with pytest.raises(LoiNapDuLieuError) as loi:
        nap_du_lieu(thu_muc)
    assert loi.value.tep == str(tep)
    assert loi.value.cot == "menu_id"


def test_nap_du_lieu_menu_date_chi_co_nam(tmp_path: Path) -> None:
    """Kiem tra cot ngay chi co nam van duoc tra ve dang chuoi."""
    thu_muc = _sao_chep_mau(tmp_path)
    tep = thu_muc / "Menu.csv"
    df = pd.read_csv(tep)
    df["date"] = [1905, 1912, 1955]
    df.to_csv(tep, index=False)

    cot_ngay = nap_du_lieu(thu_muc).set_index("menu_item_id")["menu_date"]
    assert cot_ngay.loc[[1, 2, 3]].tolist() == ["1905", "1912", "1955"]
    assert pd.isna(cot_ngay.loc[4])


def test_nap_du_lieu_thu_muc_khong_ton_tai(tmp_path):
    """Kiem tra duong dan thu muc khong ton tai phat LoiNapDuLieuError."""
    with pytest.raises(LoiNapDuLieuError):
        nap_du_lieu(tmp_path / "khong_ton_tai")
