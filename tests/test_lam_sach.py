"""Kiem thu lam_sach va thong_ke_lam_sach tren tep mau offline."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nhom30_thuc_don_nypl import lam_sach, nap_du_lieu, thong_ke_lam_sach
from nhom30_thuc_don_nypl.cau_hinh import CauHinh
from nhom30_thuc_don_nypl.lam_sach import BoLamSach
from nhom30_thuc_don_nypl.lop_co_so import BangRongError, ThieuCotError

GOC_KHO = Path(__file__).resolve().parents[1]
THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"
MAU_CSV = "\n".join(
    [
        "menu_item_id,menu_page_id,menu_id,dish_id,dish_name,"
        "price,high_price,menu_date,currency,currency_symbol,venue",
        "1,101,10,1001,Coffee,0.25,0.40,1905-04-12,Dollars,$,COMMERCIAL",
        "2,101,10,1001,coffee ,0.25,0.40,1905-04-12,dollars,$,COM",
        "3,102,20,1002,Chicken salad,0.50,,0001-01-01,Dollars,$,steamship",
        "4,103,30,1003,Apple Pie,-1.5,2.0,1955-08-20,Dollars,usd,HOTEL;",
        "5,104,40,,Tea,0.8,0.3,bad_date,Dollars,$,N/A",
        "6,105,50,1005,Soup,abc,1.0,1912-06-01,Shillings,s,CLUB",
        "7,106,60,1006,Pie,0.4,0.5,1990-01-01,Francs,FF,Unknown",
        "8,107,70,1007,  Pie  ,0.4,0.5,1990-01-01,Francs,FF,Unknown",
    ]
)
CAC_KHOA = {"gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa"}


def _doc_mau() -> pd.DataFrame:
    """Doc bang mau 8 dong (CSV nhung trong test) co day du 11 cot bat buoc sau khi nap."""
    return pd.read_csv(io.StringIO(MAU_CSV))


def _cau_hinh_da_sua(khoa: str, gia_tri: object) -> CauHinh:
    """Doc cau_hinh.yaml that, doi mot khoa trong muc lam_sach roi tao CauHinh moi."""
    du_lieu = yaml.safe_load((GOC_KHO / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu["lam_sach"][khoa] = gia_tri
    return CauHinh(du_lieu)


def test_lam_sach_khong_sua_df_dau_vao() -> None:
    """Kiem tra df truyen vao giu nguyen (gia tri va kieu) sau khi lam sach."""
    df = _doc_mau()
    ban_sao = df.copy(deep=True)
    lam_sach(df)
    pd.testing.assert_frame_equal(df, ban_sao)


def test_lam_sach_goi_hai_lan_cho_ket_qua_bang_nhau() -> None:
    """Kiem tra goi lam_sach hai lan tren cung mot df cho hai ket qua bang nhau."""
    df = _doc_mau()
    pd.testing.assert_frame_equal(lam_sach(df), lam_sach(df))


def test_lam_sach_gia_tri_sau_khi_lam_sach() -> None:
    """Kiem tra tung quy tac: doi cho cap gia, ky hieu 's' cua Shillings, venue, dish_name, kieu."""
    sach = lam_sach(_doc_mau()).set_index("menu_item_id")
    assert (sach.loc[5, "price"], sach.loc[5, "high_price"]) == (0.3, 0.8)          # high < price
    assert pd.isna(sach.loc[4, "price"]) and pd.isna(sach.loc[6, "price"])          # gia am / 'abc'
    assert pd.isna(sach.loc[3, "menu_date"]) and pd.isna(sach.loc[5, "menu_date"])
    assert sach.loc[4, "currency_symbol"] == "$"                                    # 'usd' -> '$'
    assert sach.loc[6, "currency_symbol"] == "s"
    assert sach.loc[3, "venue"] == "STEAMSHIP" and sach.loc[4, "venue"] == "HOTEL"
    assert pd.isna(sach.loc[5, "venue"]) and pd.isna(sach.loc[7, "venue"])
    assert sach.loc[8, "dish_name"] == "Pie"
    assert pd.isna(sach.loc[5, "dish_id"]) and str(sach["dish_id"].dtype) == "Int64"
    assert str(sach["menu_date"].dtype).startswith("datetime64")


def test_lam_sach_luy_dang_tren_ket_qua() -> None:
    """Kiem tra lam sach lan hai tren ket qua lan mot khong lam thay doi gi."""
    sach = lam_sach(_doc_mau())
    pd.testing.assert_frame_equal(lam_sach(sach), sach)


def test_lam_sach_bang_rong() -> None:
    """Ca bien: bang co du cot nhung 0 dong phat BangRongError."""
    with pytest.raises(BangRongError):
        lam_sach(_doc_mau().iloc[0:0])


def test_lam_sach_thieu_cot_bat_buoc() -> None:
    """Ca bien: thieu cot trong lam_sach.cot_bat_buoc_sau_nap phat ThieuCotError nen ten cot."""
    with pytest.raises(ThieuCotError) as loi:
        lam_sach(_doc_mau().drop(columns=["venue"]))
    assert "venue" in str(loi.value)


def test_lam_sach_cot_toan_gia_tri_thieu() -> None:
    """Ca bien: cot so, danh muc, ngay toan thieu khong gay loi va van toan thieu."""
    df = _doc_mau()
    cot_thieu = ["price", "high_price", "venue", "menu_date", "dish_name"]
    for cot in cot_thieu:
        df[cot] = np.nan
    sach = lam_sach(df)
    assert len(sach) == 7                                # van loai dong trung theo khoa khu trung
    for cot in cot_thieu:
        assert sach[cot].isna().all()
    assert set(thong_ke_lam_sach(df, sach)) == CAC_KHOA


def test_lam_sach_tren_dau_ra_nap_du_lieu() -> None:
    """Tich hop: lam_sach chay duoc tren bang hop nhat that cua nap_du_lieu (mau 6 dong)."""
    df = nap_du_lieu(THU_MUC_MAU)
    sach = lam_sach(df)
    assert list(sach.columns) == list(df.columns) and len(sach) == 6


def test_thong_ke_lam_sach_dung_4_khoa_so_nguyen() -> None:
    """Kiem tra tra ve dung 4 khoa va moi gia tri la so nguyen khong am."""
    df = _doc_mau()
    tk = thong_ke_lam_sach(df, lam_sach(df))
    assert set(tk) == CAC_KHOA
    assert all(isinstance(v, int) and v >= 0 for v in tk.values())


def test_thong_ke_lam_sach_bat_bien_so_lieu_tinh_tay() -> None:
    """Bat bien: so lieu tinh tay tren bang mau MAU_CSV (8 dong).

    - gia_tri_thieu : high_price d3, dish_id d5, venue 'N/A' d5, venue 'Unknown' d7 va d8 = 5
    - ban_ghi_trung : (menu_page_id, dish_id) = (101, 1001) o d1 va d2 -> bo 1 dong
    - kieu_sai      : d3 nam 1; d4 gia -1.5; d5 ngay 'bad_date' va high < price; d6 gia 'abc' = 5
    - danh_muc      : currency 4 + currency_symbol 4 + venue 5 + dish_name 8 = 21 truoc;
                      3 + 3 + 4 + 6 = 16 sau -> gop 5 gia tri
    """
    df = _doc_mau()
    sach = lam_sach(df)
    assert thong_ke_lam_sach(df, sach) == {
        "gia_tri_thieu": 5,
        "ban_ghi_trung": 1,
        "kieu_sai": 5,
        "danh_muc_chuan_hoa": 5,
    }
    assert (len(df), len(sach)) == (8, 7)


def test_thong_ke_lam_sach_bang_da_sach_khong_co_gi_de_xu_ly() -> None:
    """Ca bien: truoc va sau cung la bang da sach thi sai kieu, trung, danh muc deu bang 0."""
    sach = lam_sach(_doc_mau())
    tk = thong_ke_lam_sach(sach, sach)
    assert (tk["ban_ghi_trung"], tk["kieu_sai"], tk["danh_muc_chuan_hoa"]) == (0, 0, 0)


def test_lam_sach_doi_khoa_khu_trung_theo_yaml() -> None:
    """Doi cot_khu_trung trong YAML (khong mo tep .py) thay doi so dong bi loai."""
    df = _doc_mau()
    ch = _cau_hinh_da_sua("cot_khu_trung", ["menu_item_id"])
    assert len(BoLamSach(df, ch).chay()) == 8            # khoa duy nhat: khong con dong trung
    assert len(BoLamSach(df).chay()) == 7                # cau hinh that: loai 1 dong trung


def test_lam_sach_doi_nam_hop_le_theo_yaml() -> None:
    """Thu hep nam_hop_le trong YAML thi ngay nam 1905 o dong 1 bi coi la sai mien."""
    df = _doc_mau()
    ch = _cau_hinh_da_sua("nam_hop_le", {"min": 1910, "max": 2026})
    hep = BoLamSach(df, ch).chay().set_index("menu_item_id")
    mac_dinh = lam_sach(df).set_index("menu_item_id")
    assert pd.isna(hep.loc[1, "menu_date"]) and pd.notna(mac_dinh.loc[1, "menu_date"])
