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
TEP_MAU = THU_MUC_MAU / "mau_lam_sach.csv"
CAC_KHOA = {"gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa"}


def _doc_mau() -> pd.DataFrame:
    """Doc tep mau 8 dong co day du 11 cot bat buoc sau khi nap."""
    return pd.read_csv(TEP_MAU)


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
    """Bat bien: so lieu tinh tay tren tests/du_lieu_mau/mau_lam_sach.csv (8 dong).

    - gia_tri_thieu : high_price d3, dish_id d5, venue 'N/A' d5, venue 'Unknown' d7 va d8 = 5
    - ban_ghi_trung : (menu_page_id, dish_id) = (101, 1001) o d1 va d2 -> bo 1 dong
    - kieu_sai      : d3 nam 1; d4 gia -1.5; d5 ngay 'bad_date' va high < price; d6 gia 'abc' = 5
    - danh_muc      : d2 (coffee , dollars, COM) = 3; d3 (steamship) = 1;
                      d4 (usd, HOTEL;) = 2; d8 (  Pie  ) = 1 -> tong 7 o
    """
    df = _doc_mau()
    sach = lam_sach(df)
    assert thong_ke_lam_sach(df, sach) == {
        "gia_tri_thieu": 5,
        "ban_ghi_trung": 1,
        "kieu_sai": 5,
        "danh_muc_chuan_hoa": 7,
    }
    assert BoLamSach().chi_tiet_truoc_sau(df, sach)["danh_muc_chuan_hoa"] == {
        "truoc": 7,
        "sau": 0,
    }
    assert (len(df), len(sach)) == (8, 7)


def test_thong_ke_lam_sach_tai_su_dung_chi_tiet() -> None:
    """Thong ke dung so dong thuc te bi loai ke ca khi con dong trung."""
    truoc = _doc_mau()
    bo = BoLamSach()
    for sau in (lam_sach(truoc), truoc.copy()):
        ct = bo.chi_tiet_truoc_sau(truoc, sau)
        so_dong_loai = len(truoc) - len(sau)
        tom_tat = bo.tom_tat_tu_chi_tiet(ct, so_dong_loai)
        assert tom_tat == thong_ke_lam_sach(truoc, sau)
        assert tom_tat["ban_ghi_trung"] == so_dong_loai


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


def test_lam_sach_uu_tien_giu_dong_co_gia_hop_le_khi_khu_trung() -> None:
    """Nhom trung co dong dau price=NaN, dong sau price=0.5 phai giu dong co gia hop le."""
    df = _doc_mau().iloc[[0, 1, 2]].copy().reset_index(drop=True)
    df["price"] = [np.nan, 0.5, 0.5]
    df["high_price"] = [np.nan, np.nan, np.nan]

    sach = lam_sach(df)
    assert len(sach) == 2
    assert sach.loc[0, "menu_item_id"] == 2
    assert sach.loc[0, "price"] == 0.5
    assert sach.loc[1, "menu_item_id"] == 3
    pd.testing.assert_frame_equal(lam_sach(sach), sach)


def test_lam_sach_luy_dang_ca_bien_ngoac_va_giu_cho() -> None:
    """Hoi quy idempotent cho gia tri thieu boc ngoac, ngoac co nghia va ca ket hop."""
    df = pd.DataFrame(
        {
            "menu_item_id": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
            "menu_page_id": [201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 210],
            "menu_id": [10] * 11,
            "dish_id": [301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 310],
            "dish_name": [
                "Coffee (hot)", "  tea  ", "TEA", "Soup", "Pie",
                "Cake", "Salad", "Juice", "Bread", "Milk", "milk ",
            ],
            "price": [0.5, 1.0, -2.0, 0.8, 0.4, 0.6, 0.9, 0.7, 0.3, np.nan, 0.45],
            "high_price": [0.6, np.nan, 1.0, 0.2, np.nan, 0.7, np.nan, 0.8, 0.5, np.nan, 0.6],
            "menu_date": [
                "1905-04-12", "1910-01-01", "bad_date", "1920-05-01", "1930-06-01",
                "1940-07-01", "1950-08-01", "1960-09-01", "1970-10-01", "1975-01-01",
                "1975-01-01",
            ],
            "currency": [
                "Dollars", "[Unknown]", "[N/A]", " [unknown] ", "UNKNOWN;",
                "[]();,", np.nan, None, pd.NA, "  dollars ", "Dollars",
            ],
            "currency_symbol": [
                "$", "[N/A]", "UNKNOWN;", "usd", "[]();,",
                np.nan, None, pd.NA, "$", "usd", "$",
            ],
            "venue": [
                "[Unknown]", "[N/A]", " [unknown] ", "UNKNOWN;", "[]();,",
                np.nan, None, pd.NA, "OTHER (PRIVATE CLUB)", "OTHER (PRIVATE CLUB);", "HOTEL",
            ],
        }
    )
    ban_goc = df.copy(deep=True)

    lan_1 = lam_sach(df)
    lan_2 = lam_sach(lan_1)

    pd.testing.assert_frame_equal(df, ban_goc)
    pd.testing.assert_frame_equal(lan_1, lan_2)

    kq = lan_1.set_index("menu_item_id")
    for mid in (1, 2, 3, 4, 5, 6, 7, 8):
        assert pd.isna(kq.loc[mid, "venue"])
    for mid in (2, 3, 4, 5, 6, 7, 8, 9):
        assert pd.isna(kq.loc[mid, "currency"])
    for mid in (2, 3, 5, 6, 7, 8):
        assert pd.isna(kq.loc[mid, "currency_symbol"])
    assert kq.loc[1, "currency"] == "Dollars"
    assert kq.loc[1, "currency_symbol"] == "$"
    assert kq.loc[1, "dish_name"] == "Coffee (hot)"
    assert kq.loc[9, "venue"] == "OTHER (PRIVATE CLUB)"
    assert kq.loc[11, "venue"] == "HOTEL"
    assert kq.loc[11, "currency"] == "Dollars"
    assert kq.loc[11, "price"] == 0.45
    assert (kq.loc[4, "price"], kq.loc[4, "high_price"]) == (0.2, 0.8)


def test_lam_sach_luy_dang_sau_anh_xa_danh_muc() -> None:
    """Ket qua sau anh xa danh muc khong de sot gia tri can chuan hoa o lan chay sau."""
    du_lieu_yaml = yaml.safe_load((GOC_KHO / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu_yaml["lam_sach"]["chuan_hoa_venue"]["x_thieu"] = "  [Unknown]  "
    du_lieu_yaml["lam_sach"]["chuan_hoa_venue"]["x_nhom"] = "custom"
    ch = CauHinh(du_lieu_yaml)

    df = _doc_mau().iloc[[0, 2, 3]].copy().reset_index(drop=True)
    df["venue"] = ["x_thieu", "x_nhom", "CUSTOM"]

    lan_1 = BoLamSach(df, ch).chay()
    lan_2 = BoLamSach(lan_1, ch).chay()
    pd.testing.assert_frame_equal(lan_1, lan_2)
    assert pd.isna(lan_1.loc[0, "venue"])
    assert lan_1.loc[1, "venue"] == lan_1.loc[2, "venue"] == "custom"


def test_lam_sach_ngay_nam_so_float_va_chuoi_hop_le_khong_hop_le() -> None:
    """Hoi quy xu ly ngay: int/float/string nam hop le -> YYYY-01-01; sai kieu/mien -> NaT."""
    dau_vao = [
        1900,
        1900.0,
        "1900",
        "1900.0",
        "1900.00",
        " 1900.0 ",
        "1900-05-12",
        "1904-02-29",
        "1900-02-29",
        1900.5,
        "1900.5",
        None,
        np.nan,
        pd.NA,
        "bad_date",
        1799,
        2050.0,
    ]
    n = len(dau_vao)
    df = pd.DataFrame(
        {
            "menu_item_id": list(range(1, n + 1)),
            "menu_page_id": list(range(101, 101 + n)),
            "menu_id": [10] * n,
            "dish_id": list(range(1001, 1001 + n)),
            "dish_name": ["Coffee"] * n,
            "price": [0.5] * n,
            "high_price": [0.6] * n,
            "menu_date": pd.Series(dau_vao, dtype=object),
            "currency": ["Dollars"] * n,
            "currency_symbol": ["$"] * n,
            "venue": ["COMMERCIAL"] * n,
        }
    )
    ban_goc = df.copy(deep=True)

    lan_1 = lam_sach(df)
    lan_2 = lam_sach(lan_1)
    pd.testing.assert_frame_equal(df, ban_goc)
    pd.testing.assert_frame_equal(lan_1, lan_2)

    kq = lan_1["menu_date"]
    for i in range(6):
        assert kq.iloc[i] == pd.Timestamp("1900-01-01")
    assert kq.iloc[6] == pd.Timestamp("1900-05-12")
    assert kq.iloc[7] == pd.Timestamp("1904-02-29")
    for i in range(8, n):
        assert pd.isna(kq.iloc[i])

    # 3 gia tri thieu (None, nan, pd.NA); 6 sai kieu/ngoai mien (1900-02-29, 1900.5, "1900.5",
    # bad_date, 1799, 2050.0); 8 nam hop le (ke ca float 1900.0) khong bi dem vao kieu_sai
    tk = thong_ke_lam_sach(df, lan_1)
    assert tk["gia_tri_thieu"] == 3
    assert tk["kieu_sai"] == 6


def test_lam_sach_csv_nam_suy_luan_float64_qua_stringio() -> None:
    """Tai hien CSV chi co nam xen o trong khien read_csv suy luan float64 (1900.0, NaN)."""
    csv_text = (
        "menu_item_id,menu_page_id,menu_id,dish_id,dish_name,price,high_price,"
        "menu_date,currency,currency_symbol,venue\n"
        "1,101,10,1001,Coffee,0.5,0.6,1900,Dollars,$,COMMERCIAL\n"
        "2,102,11,1002,Tea,0.4,0.5,1901,Dollars,$,COMMERCIAL\n"
        "3,103,12,1003,Soup,0.6,0.8,,Dollars,$,COMMERCIAL\n"
    )
    df = pd.read_csv(io.StringIO(csv_text))
    assert pd.api.types.is_float_dtype(df["menu_date"])
    ban_goc = df.copy(deep=True)

    lan_1 = lam_sach(df)
    lan_2 = lam_sach(lan_1)
    pd.testing.assert_frame_equal(df, ban_goc)
    pd.testing.assert_frame_equal(lan_1, lan_2)

    assert lan_1.loc[0, "menu_date"] == pd.Timestamp("1900-01-01")
    assert lan_1.loc[1, "menu_date"] == pd.Timestamp("1901-01-01")
    assert pd.isna(lan_1.loc[2, "menu_date"])

    tk = thong_ke_lam_sach(df, lan_1)
    assert tk["gia_tri_thieu"] == 1
    assert tk["kieu_sai"] == 0
