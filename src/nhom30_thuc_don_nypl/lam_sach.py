"""Lam sach bang NYPL da hop nhat (dau ra cua nap_du_lieu) theo muc `lam_sach` cua cau_hinh.yaml.

Hai ham cong khai (vo mong, moi logic nam trong lop BoLamSach):
    lam_sach(df)                  -> DataFrame da lam sach (khong sua df truyen vao)
    thong_ke_lam_sach(truoc, sau) -> dict dung 4 khoa, moi khoa la mot so nguyen:
        "gia_tri_thieu"      so o thieu (NaN hoac chuoi giu cho) trong `truoc`, da chuan ve NaN
        "ban_ghi_trung"      so dong bi bo (trung theo `lam_sach.cot_khu_trung`)
        "kieu_sai"           so o sai kieu / ngoai mien / thuoc cap bi dao trong `truoc`
        "danh_muc_chuan_hoa" so gia tri phan biet o cot danh muc da duoc gop lai

Bon nhom khuyet tat:
    1. Gia tri thieu     : chuoi giu cho -> NaN; khong dien bu (gia, nam thieu la thieu that).
    2. Ban ghi trung     : giu dong dau tien; dong co khoa thieu (vd dish_id rong) khong bi bo.
    3. Sai kieu / mien   : ep ve so/ngay; ngoai mien -> NaN; cap (nho, lon) bi dao thi doi cho.
    4. Danh muc chua chuan: cat ky tu thua, gop khac biet hoa/thuong, anh xa theo YAML.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, LoiDuAnError, ThieuCotError
from .nap import _tai_cau_hinh_mac_dinh

logger = logging.getLogger(__name__)


class BoLamSach:
    """Lam sach mot bang NYPL hop nhat theo cau hinh; khong bao gio sua bang dau vao.

    Tham so:
        df: bang du lieu hop nhat (dau ra cua nap_du_lieu), None neu chi dung bo dem thong ke.
        cau_hinh: doi tuong CauHinh; None thi doc cau_hinh.yaml mac dinh cua du an.

    Tra ve:
        Doi tuong BoLamSach; goi `chay()` de lay bang da lam sach.

    Ngoai le:
        LoiCauHinhError: khi muc `lam_sach` trong YAML thieu khoa.
    """

    def __init__(self, df: pd.DataFrame | None = None, cau_hinh: CauHinh | None = None) -> None:
        """Doc tham so lam sach tu YAML va sao chep bang dau vao.

        Tham so:
            df: bang can lam sach (duoc sao chep sau, khong sua ban goc).
            cau_hinh: doi tuong CauHinh; None thi dung cau_hinh.yaml mac dinh.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiCauHinhError: khi YAML thieu khoa trong muc `lam_sach`.
        """
        ch = cau_hinh if cau_hinh is not None else _tai_cau_hinh_mac_dinh()
        self._cot_bat_buoc: tuple[str, ...] = tuple(ch.lay("lam_sach", "cot_bat_buoc_sau_nap"))
        self._gia_thieu: frozenset[str] = frozenset(
            str(g).strip().casefold() for g in ch.lay("lam_sach", "gia_tri_thieu_chuoi")
        )
        nam_min, nam_max = ch.nam_hop_le
        self._nam_min, self._nam_max = int(nam_min), int(nam_max)
        gia_toi_thieu = float(ch.lay("lam_sach", "gia_toi_thieu"))
        self._cot_khu_trung: tuple[str, ...] = tuple(ch.lay("lam_sach", "cot_khu_trung"))
        self._ky_tu_cat: str = str(ch.lay("lam_sach", "ky_tu_cat_danh_muc"))
        self._anh_xa_tien_te: dict[str, str] = {
            str(k).casefold(): v for k, v in ch.lay("lam_sach", "chuan_hoa_tien_te").items()
        }
        self._anh_xa_ky_hieu: dict[str, str] = {
            str(k): v for k, v in ch.lay("lam_sach", "chuan_hoa_ky_hieu_tien_te").items()
        }
        self._anh_xa_venue: dict[str, str] = {
            str(k).casefold(): v for k, v in ch.lay("lam_sach", "chuan_hoa_venue").items()
        }

        self._cot_id: tuple[str, ...] = tuple(ch.lay("lam_sach", "cot_id"))
        id_nho_nhat = ch.lay("lam_sach", "id_nho_nhat")
        self._cot_so_dem: dict[str, int] = dict(ch.lay("lam_sach", "cot_so_dem"))
        self._cot_nam: tuple[str, ...] = tuple(ch.lay("lam_sach", "cot_nam"))
        self._cot_gia: tuple[str, ...] = tuple(ch.lay("lam_sach", "cot_gia"))
        self._cot_ngay: str = ch.lay("lam_sach", "cot_ngay")
        self._cap_nho_lon: tuple[tuple[str, str], ...] = tuple(
            (a, b) for a, b in ch.lay("lam_sach", "cap_nho_lon")
        )
        self._cot_danh_muc: tuple[str, ...] = tuple(ch.lay("lam_sach", "cot_danh_muc"))
        self._cot_ten: tuple[str, ...] = tuple(ch.lay("lam_sach", "cot_ten"))
        self._cot_tien_te: str = ch.lay("lam_sach", "cot_tien_te")
        self._cot_ky_hieu: str = ch.lay("lam_sach", "cot_ky_hieu_tien_te")
        self._cot_venue: str = ch.lay("lam_sach", "cot_venue")
        self._tien_te_doi_ky_hieu: str = ch.lay("lam_sach", "tien_te_cho_phep_doi_ky_hieu")

        # cot -> (min, max, la_so_nguyen); moc bieu dien bang gia tri bao gom ca hai dau
        self._quy_tac_so: dict[str, tuple[float, float | None, bool]] = {}
        for cot in self._cot_id:
            self._quy_tac_so[cot] = (id_nho_nhat, None, True)
        for cot, nho in self._cot_so_dem.items():
            self._quy_tac_so[cot] = (nho, None, True)
        for cot in self._cot_nam:
            self._quy_tac_so[cot] = (self._nam_min, self._nam_max, True)
        for cot in self._cot_gia:
            self._quy_tac_so[cot] = (gia_toi_thieu, None, False)

        self._df: pd.DataFrame | None = None if df is None else df.copy(deep=True)

    # ------------------------------------------------------------------ tien ich
    @staticmethod
    def _la_cot_chuoi(s: pd.Series) -> bool:
        """True neu cot la kieu chuoi/object."""
        return pd.api.types.is_string_dtype(s) or s.dtype == object

    def _chuan_chuoi(self, s: pd.Series) -> pd.Series:
        """Cat khoang trang, gop khoang trang lien tiep, chuoi giu cho -> NaN."""
        t = s.astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
        t = t.mask(t.str.casefold().isin(self._gia_thieu))
        return t.astype(object).where(t.notna(), np.nan)

    def _la_thieu(self, s: pd.Series) -> pd.Series:
        """Mat na o thieu: NaN hoac chuoi giu cho."""
        if self._la_cot_chuoi(s):
            t = s.astype("string").str.strip().str.casefold()
            return (s.isna() | t.isin(self._gia_thieu)).fillna(True).astype(bool)
        return s.isna()

    def _so_hoa(self, s: pd.Series, lo: float, hi: float | None, nguyen: bool):
        """Ep cot ve float64; tra ve (so, loi_kieu, loi_mien).

        `loi_kieu`: o khong thieu nhung khong phai so (hoac so le khi `nguyen`); da dua ve NaN.
        `loi_mien`: o nam ngoai [lo, hi]; chua dua ve NaN (de bo dem dung chung voi buoc lam sach).
        """
        thieu = self._la_thieu(s)
        nguon = self._chuan_chuoi(s) if self._la_cot_chuoi(s) else s
        so = pd.to_numeric(nguon, errors="coerce").astype(float)
        loi_kieu = so.isna() & ~thieu
        if nguyen:
            loi_kieu |= so.notna() & (so % 1 != 0)
        so = so.mask(loi_kieu)
        loi_mien = so < lo
        if hi is not None:
            loi_mien |= so > hi
        return so, loi_kieu, loi_mien.fillna(False)

    def _ngay_hoa(self, s: pd.Series):
        """Ep cot ngay ve datetime; tra ve (dt, loi_kieu, loi_mien) theo khoang nam hop le."""
        thieu = self._la_thieu(s)
        if pd.api.types.is_datetime64_any_dtype(s):
            dt = pd.to_datetime(s)
            if dt.dt.tz is not None:
                dt = dt.dt.tz_convert("UTC").dt.tz_localize(None)
        else:
            txt = self._chuan_chuoi(s).astype("string")
            dt = pd.to_datetime(txt, errors="coerce", format="ISO8601")
        loi_kieu = dt.isna() & ~thieu
        moc_lo = pd.Timestamp(year=self._nam_min, month=1, day=1)
        moc_hi = pd.Timestamp(year=self._nam_max, month=12, day=31) + pd.Timedelta(days=1)
        loi_mien = ((dt < moc_lo) | (dt >= moc_hi)).fillna(False)
        return dt, loi_kieu, loi_mien

    def _cap_dao(self, df: pd.DataFrame, a: str, b: str) -> pd.Series:
        """Mat na cac hang co a > b (chi xet hang ca hai gia tri deu hop le)."""
        if a not in df or b not in df:
            return pd.Series(False, index=df.index)
        sa, _, ma = self._so_hoa(df[a], *self._quy_tac_so[a])
        sb, _, mb = self._so_hoa(df[b], *self._quy_tac_so[b])
        return (sa.mask(ma) > sb.mask(mb)).fillna(False)

    def _khoa_khu_trung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Bang cac cot khoa (ep so) dung de khu trung."""
        cot = [c for c in self._cot_khu_trung if c in df.columns]
        return pd.DataFrame({c: pd.to_numeric(df[c], errors="coerce") for c in cot}, index=df.index)

    def _mat_na_trung(self, df: pd.DataFrame) -> pd.Series:
        """Mat na dong trung (tu lan thu hai); dong co khoa thieu khong bi tinh la trung."""
        khoa = self._khoa_khu_trung(df)
        if khoa.shape[1] == 0:
            return pd.Series(False, index=df.index)
        return khoa.duplicated() & khoa.notna().all(axis=1)

    def _kiem_tra_cot_bat_buoc(self, df: pd.DataFrame) -> None:
        """Bao ThieuCotError neu bang thieu cot trong `cot_bat_buoc_sau_nap`."""
        thieu = [c for c in self._cot_bat_buoc if c not in df.columns]
        if thieu:
            raise ThieuCotError(
                "Bang dau vao thieu cot bat buoc cho khau lam sach.", cot=", ".join(thieu)
            )

    # ------------------------------------------------------------------ cac buoc lam sach
    def _b1_chuan_chuoi(self) -> None:
        """Buoc 1: chuan hoa khoang trang va chuoi giu cho o moi cot chuoi (tru cot so/ngay)."""
        df = self._df
        cot_so_ngay = set(self._quy_tac_so) | {self._cot_ngay}
        for c in df.columns:
            if c not in cot_so_ngay and self._la_cot_chuoi(df[c]):
                df[c] = self._chuan_chuoi(df[c])

    def _b2_ep_kieu_va_mien(self) -> None:
        """Buoc 2: ep kieu so/ngay, dua o sai kieu hoac ngoai mien ve NaN."""
        df = self._df
        for c, (lo, hi, nguyen) in self._quy_tac_so.items():
            if c in df:
                so, _, loi_mien = self._so_hoa(df[c], lo, hi, nguyen)
                so = so.mask(loi_mien)
                df[c] = so.astype("Int64") if nguyen else so
        if self._cot_ngay in df:
            dt, _, loi_mien = self._ngay_hoa(df[self._cot_ngay])
            df[self._cot_ngay] = dt.mask(loi_mien)

    def _b3_doi_cap(self) -> None:
        """Buoc 3: doi cho cac cap (nho, lon) bi dao nguoc."""
        df = self._df
        for a, b in self._cap_nho_lon:
            m = self._cap_dao(df, a, b)
            if m.any():
                va, vb = df.loc[m, a].copy(), df.loc[m, b].copy()
                df.loc[m, a], df.loc[m, b] = vb, va

    def _dang_pho_bien(self, khoa: pd.Series, gia_tri: pd.Series) -> pd.Series:
        """Moi khoa -> dang hien thi xuat hien nhieu nhat (hoa dong: dang xuat hien truoc)."""
        t = pd.DataFrame({"k": khoa, "v": gia_tri})
        t = t[t["k"].notna() & t["v"].notna()]
        if t.empty:
            return pd.Series(np.nan, index=khoa.index, dtype=object)
        dem = t.groupby(["k", "v"], sort=False).size().rename("n").reset_index()
        dem["thu_tu"] = np.arange(len(dem))
        tot = (
            dem.sort_values(["k", "n", "thu_tu"], ascending=[True, False, True])
            .drop_duplicates("k")
            .set_index("k")["v"]
        )
        return khoa.map(tot).astype(object)

    def _b4_chuan_hoa_danh_muc(self) -> None:
        """Buoc 4: cat ky tu thua, anh xa theo YAML, gop cac dang viet khac nhau cua mot gia tri."""
        df = self._df
        anh_xa = {self._cot_tien_te: self._anh_xa_tien_te, self._cot_venue: self._anh_xa_venue}
        for c in self._cot_danh_muc:
            if c not in df:
                continue
            v = df[c].astype("string")
            if c not in self._cot_ten:
                v = v.str.strip(self._ky_tu_cat + " ")
            v = v.mask(v == "")

            if c == self._cot_ky_hieu:
                khoa = v
                tra_cuu = self._anh_xa_ky_hieu
            else:
                khoa = v.str.casefold()
                tra_cuu = anh_xa.get(c, {})
            if tra_cuu:
                da_anh_xa = khoa.map(tra_cuu).astype(object)
            else:
                da_anh_xa = pd.Series(np.nan, index=v.index, dtype=object)
            if c == self._cot_ky_hieu and self._cot_tien_te in df:
                # chi doi ky hieu (vd 's' -> '$') o dong tien te la Dollars hoac chua biet;
                # tranh bien Shillings/Schillings thanh Dollars
                tien_te = df[self._cot_tien_te]
                cho_phep = tien_te.isna() | (tien_te == self._tien_te_doi_ky_hieu)
                da_anh_xa = da_anh_xa.where(cho_phep)

            khoa_gop = v if c == self._cot_ky_hieu else v.str.casefold()   # ky hieu: 's' khac 'S'
            pho_bien = self._dang_pho_bien(khoa_gop, v)
            moi = da_anh_xa.where(da_anh_xa.notna(), pho_bien)
            df[c] = moi.where(moi.notna(), np.nan)

    def _b5_bo_trung(self) -> None:
        """Buoc 5: bo ban ghi trung theo `cot_khu_trung`, giu dong dau tien."""
        trung = self._mat_na_trung(self._df)
        self._df = self._df.loc[~trung].reset_index(drop=True)

    def chay(self) -> pd.DataFrame:
        """Chay tuan tu 5 buoc lam sach va tra ve bang moi.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bang DataFrame da lam sach (bang dau vao khong bi thay doi).

        Ngoai le:
            ThieuCotError: khi bang thieu cot trong `lam_sach.cot_bat_buoc_sau_nap`.
            BangRongError: khi bang co 0 dong.
            LoiDuAnError: khi doi tuong duoc tao ma khong co DataFrame.
        """
        if self._df is None:
            raise LoiDuAnError("BoLamSach can mot DataFrame de chay().")
        self._kiem_tra_cot_bat_buoc(self._df)
        if self._df.empty:
            raise BangRongError("Bang du lieu rong, khong co dong nao de lam sach.")
        so_dong_vao = len(self._df)
        self._b1_chuan_chuoi()
        self._b2_ep_kieu_va_mien()
        self._b3_doi_cap()
        self._b4_chuan_hoa_danh_muc()
        self._b5_bo_trung()
        so_dong_ra = len(self._df)
        logger.info(
            "Lam sach: vao=%d, ra=%d, bi_loai=%d (ban ghi trung theo %s)",
            so_dong_vao, so_dong_ra, so_dong_vao - so_dong_ra, ", ".join(self._cot_khu_trung),
        )
        return self._df

    # ------------------------------------------------------------------ thong ke truoc/sau
    def _dem_thieu(self, df: pd.DataFrame) -> int:
        """So o thieu (NaN hoac chuoi giu cho) tren toan bang."""
        return int(sum(self._la_thieu(df[c]).sum() for c in df.columns))

    def _dem_trung(self, df: pd.DataFrame) -> int:
        """So dong trung theo `cot_khu_trung` (khong tinh dong co khoa thieu)."""
        return int(self._mat_na_trung(df).sum())

    def _dem_kieu_sai(self, df: pd.DataFrame) -> int:
        """So o sai kieu, ngoai mien hoac thuoc cap bi dao."""
        n = 0
        for c, (lo, hi, nguyen) in self._quy_tac_so.items():
            if c in df:
                _, loi_kieu, loi_mien = self._so_hoa(df[c], lo, hi, nguyen)
                n += int(loi_kieu.sum() + loi_mien.sum())
        if self._cot_ngay in df:
            _, loi_kieu, loi_mien = self._ngay_hoa(df[self._cot_ngay])
            n += int(loi_kieu.sum() + loi_mien.sum())
        for a, b in self._cap_nho_lon:
            n += int(self._cap_dao(df, a, b).sum())
        return n

    def _dem_danh_muc(self, df: pd.DataFrame) -> int:
        """Tong so gia tri phan biet (tho, bo o thieu) o cac cot danh muc."""
        n = 0
        for c in self._cot_danh_muc:
            if c in df:
                s = df[c]
                n += int(s[~self._la_thieu(s)].nunique())
        return n

    def chi_tiet_truoc_sau(
        self, truoc: pd.DataFrame, sau: pd.DataFrame
    ) -> dict[str, dict[str, int]]:
        """So lieu truoc va sau lam sach cho tung nhom khuyet tat (dung cho bao cao va nhat ky).

        Tham so:
            truoc: bang truoc khi lam sach.
            sau: bang sau khi lam sach.

        Tra ve:
            Dict 4 khoa; moi khoa la {"truoc": int, "sau": int}. Rieng "ban_ghi_trung" la so dong
            trung phat hien duoc; so o thieu sau lam sach co the cao hon truoc vi o sai mien -> NaN.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return {
            "gia_tri_thieu": {"truoc": self._dem_thieu(truoc), "sau": self._dem_thieu(sau)},
            "ban_ghi_trung": {"truoc": self._dem_trung(truoc), "sau": self._dem_trung(sau)},
            "kieu_sai": {"truoc": self._dem_kieu_sai(truoc), "sau": self._dem_kieu_sai(sau)},
            "danh_muc_chuan_hoa": {
                "truoc": self._dem_danh_muc(truoc),
                "sau": self._dem_danh_muc(sau),
            },
        }

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Dem so o hoac so dong da xu ly cho 4 nhom khuyet tat.

        Tham so:
            truoc: bang truoc khi lam sach.
            sau: bang sau khi lam sach (ket qua cua `chay`).

        Tra ve:
            Dict dung 4 khoa, moi gia tri la so nguyen:
            "gia_tri_thieu" = o thieu o `truoc` (da chuan ve NaN, khong dien bu);
            "ban_ghi_trung" = so dong bi bo (len(truoc) - len(sau));
            "kieu_sai" = o sai kieu, ngoai mien hoac thuoc cap bi dao o `truoc`;
            "danh_muc_chuan_hoa" = so gia tri phan biet o cot danh muc da duoc gop lai.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        ct = self.chi_tiet_truoc_sau(truoc, sau)
        return {
            "gia_tri_thieu": ct["gia_tri_thieu"]["truoc"],
            "ban_ghi_trung": int(len(truoc) - len(sau)),
            "kieu_sai": ct["kieu_sai"]["truoc"],
            "danh_muc_chuan_hoa": max(
                0, ct["danh_muc_chuan_hoa"]["truoc"] - ct["danh_muc_chuan_hoa"]["sau"]
            ),
        }


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang NYPL hop nhat va tra ve ban moi (df dau vao khong bi sua).

    Tham so:
        df: bang du lieu hop nhat, phai co du cot trong `lam_sach.cot_bat_buoc_sau_nap`.

    Tra ve:
        Bang DataFrame da lam sach.

    Ngoai le:
        ThieuCotError: khi df thieu cot bat buoc.
        BangRongError: khi df khong co dong nao.
        LoiCauHinhError: khi YAML thieu khoa cua muc `lam_sach`.
    """
    return BoLamSach(df).chay()


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Thong ke so o/so dong da xu ly cho 4 nhom khuyet tat.

    Tham so:
        truoc: bang truoc khi lam sach.
        sau: bang sau khi lam sach.

    Tra ve:
        Dict dung 4 khoa "gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa",
        moi gia tri la mot so nguyen.

    Ngoai le:
        LoiCauHinhError: khi YAML thieu khoa cua muc `lam_sach`.
    """
    return BoLamSach().thong_ke(truoc, sau)
