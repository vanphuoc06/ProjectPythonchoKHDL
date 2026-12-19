"""Phan tich du lieu thuc don NYPL da lam sach va tra loi cau hoi nghien cuu."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    BangRongError,
    CotToanThieuError,
    LoiCauHinhError,
    LoiDuAnError,
    ThieuCotError,
)
from .nap import _tai_cau_hinh_mac_dinh

logger = logging.getLogger(__name__)

COT_PHAN_TICH_MAC_DINH: tuple[str, ...] = (
    "price",
    "menu_date",
    "currency",
    "venue",
    "dish_name",
)
TEP_BANG_MAC_DINH: dict[str, str] = {
    "theo_thap_ky": "b1_gia_theo_thap_ky.csv",
    "theo_venue": "b2_gia_theo_venue.csv",
    "top_mon": "b3_top_mon_pho_bien.csv",
    "thap_ky_venue": "b4_thap_ky_va_venue.csv",
}
DAU_PHAN_CACH_DONG_HANG: str = " | "


def _duong_dan_hien_thi(duong_dan: Path, thu_muc: Path) -> str:
    """Chuyen duong dan tep thanh chuoi tuong doi POSIX gon de ghi nhat ky."""
    p = duong_dan.resolve()
    cwd = Path.cwd().resolve()
    if p.is_relative_to(cwd):
        return p.relative_to(cwd).as_posix()
    dich = thu_muc.resolve()
    if p.is_relative_to(dich):
        return f"{dich.name}/{p.relative_to(dich).as_posix()}"
    return p.name


class BoPhanTich:
    """Tong hop so lieu va tra loi cau hoi bien dong gia theo thap ky va venue.

    Pham vi phan tich:
        - Theo thap ky & Top N mon: lay Top N mon an xuat hien nhieu nhat tren
          toan bo tap muc tieu (khong bat buoc co `venue`).
        - Theo dia diem (`venue`) & bang cheo: tinh tren toan bo mon an hop le
          co `venue`, chi giu cac nhom `venue` dat `so_luong_toi_thieu_moi_nhom`.

    Tham so:
        df: bang du lieu da lam sach (khong sua bang truyen vao).
        cau_hinh: doi tuong CauHinh; None thi doc cau_hinh.yaml mac dinh.

    Tra ve:
        Doi tuong BoPhanTich san sang goi `tong_hop()` va `tra_loi_cau_hoi()`.

    Ngoai le:
        BangRongError: khi bang dau vao rong.
        LoiCauHinhError: khi muc `phan_tich` trong YAML thieu hoac sai gia tri.
    """

    def __init__(self, df: pd.DataFrame, cau_hinh: CauHinh | None = None) -> None:
        """Khoi tao bo phan tich voi DataFrame da lam sach va cau hinh.

        Tham so:
            df: bang du lieu da lam sach.
            cau_hinh: doi tuong CauHinh; None thi doc cau_hinh.yaml mac dinh.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            BangRongError: khi `df` rong.
            LoiCauHinhError: khi thieu hoac sai khoa trong muc `phan_tich`.
        """
        if df.empty:
            raise BangRongError("Bang du lieu rong, khong the phan tich.")
        ch = cau_hinh if cau_hinh is not None else _tai_cau_hinh_mac_dinh()
        self._cau_hinh: CauHinh = ch

        pt = ch.lay("phan_tich")
        self._tien_te: str = str(pt.get("tien_te_muc_tieu", "Dollars")).strip()
        self._nam_bat_dau: int = int(ch.lay("phan_tich", "nam_bat_dau"))
        self._nam_ket_thuc: int = int(ch.lay("phan_tich", "nam_ket_thuc"))
        self._top_n: int = int(pt.get("top_n_mon_pho_bien", 10))
        self._nguong_nhom: int = int(pt.get("so_luong_toi_thieu_moi_nhom", 30))
        self._gia_toi_thieu: float = float(pt.get("gia_toi_thieu", 0.0))
        self._cot_bat_buoc: tuple[str, ...] = tuple(
            pt.get("cot_bat_buoc", COT_PHAN_TICH_MAC_DINH)
        )
        self._tep_bang: dict[str, str] = dict(pt.get("tep_bang", TEP_BANG_MAC_DINH))
        self._ma_hoa: str = ch.ma_hoa_nap
        self._df: pd.DataFrame = df.copy()

        self._cache_muc_tieu: dict[bool, pd.DataFrame] = {}
        self._da_log_loc: set[bool] = set()
        self._da_log_venue_rieng: bool = False
        self._da_log_venue: bool = False

    @property
    def cau_hinh(self) -> CauHinh:
        """Tra ve doi tuong CauHinh ma BoPhanTich dang su dung.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong CauHinh hien hanh.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._cau_hinh

    @property
    def so_dong_dau_vao(self) -> int:
        """Tra ve so dong cua bang du lieu dau vao.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen la so dong trong bang dau vao.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return len(self._df)

    @staticmethod
    def tinh_thong_ke_vector(gia: np.ndarray) -> dict[str, float]:
        """Tinh cac chi so thong ke mo ta bang NumPy tren mang gia hop le.

        Tham so:
            gia: mang NumPy 1 chieu chua cac gia tri gia.

        Tra ve:
            Tu dien gom so_luong, gia_trung_vi, gia_trung_binh, do_lech_chuan, q25, q75.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        mang = np.asarray(gia, dtype=float)
        mang = mang[np.isfinite(mang)]
        if mang.size == 0:
            return {
                "so_luong": 0,
                "gia_trung_vi": float("nan"),
                "gia_trung_binh": float("nan"),
                "do_lech_chuan": float("nan"),
                "q25": float("nan"),
                "q75": float("nan"),
            }
        ddof = 1 if mang.size > 1 else 0
        q25, trung_vi, q75 = np.percentile(mang, [25, 50, 75])
        return {
            "so_luong": int(mang.size),
            "gia_trung_vi": round(float(trung_vi), 4),
            "gia_trung_binh": round(float(np.mean(mang)), 4),
            "do_lech_chuan": round(float(np.std(mang, ddof=ddof)), 4),
            "q25": round(float(q25), 4),
            "q75": round(float(q75), 4),
        }

    def _kiem_tra_cot(
        self, bang: pd.DataFrame, danh_sach_cot: tuple[str, ...] | list[str]
    ) -> None:
        """Kiem tra `bang` co du cac cot yeu cau va khong toan gia tri thieu."""
        thieu = [cot for cot in danh_sach_cot if cot not in bang.columns]
        if thieu:
            raise ThieuCotError(
                "Bang du lieu thieu cot bat buoc cho phan tich.",
                cot=", ".join(thieu),
            )
        for cot in danh_sach_cot:
            if bang[cot].isna().all():
                raise CotToanThieuError(
                    "Cot du lieu chi chua toan gia tri thieu.",
                    cot=cot,
                )

    def _tong_hop_tren(self, bang: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tinh thong ke gia theo `theo` tren bang `bang`, khong doc lai cau hinh."""
        if not isinstance(theo, list) or not theo or any(
            not isinstance(c, str) or not c.strip() for c in theo
        ):
            raise ThieuCotError("Danh sach cot nhom `theo` khong hop le hoac rong.", cot="theo")
        if bang.empty:
            raise BangRongError("Bang du lieu rong, khong the tong hop.")
        self._kiem_tra_cot(bang, [*theo, "price"])

        hop_le = bang.dropna(subset=theo).copy()
        hop_le["price"] = pd.to_numeric(hop_le["price"], errors="coerce")
        hop_le = hop_le[np.isfinite(hop_le["price"].to_numpy(dtype=float))].copy()
        if hop_le.empty:
            raise CotToanThieuError("Khong co gia tri `price` hop le de tong hop.", cot="price")

        cac_dong: list[dict[str, object]] = []
        for khoa, nhom in hop_le.groupby(theo, sort=True):
            gia_arr = nhom["price"].to_numpy(dtype=float)
            thong_ke = self.tinh_thong_ke_vector(gia_arr)
            dong: dict[str, object] = {}
            khoa_ds = khoa if isinstance(khoa, tuple) else (khoa,)
            for ten_cot, gia_tri in zip(theo, khoa_ds):
                dong[ten_cot] = gia_tri
            dong.update(thong_ke)
            cac_dong.append(dong)

        return pd.DataFrame(cac_dong)

    def du_lieu_muc_tieu(self, yeu_cau_venue: bool = False) -> pd.DataFrame:
        """Loc tap con theo tien te, giai doan nam, gia dat nguong va ten mon hop le.

        Tham so:
            yeu_cau_venue: True neu bat buoc co gia tri `venue` (dung cho thong ke theo dia diem).

        Tra ve:
            Bang DataFrame ban sao da loc kem hai cot dan xuat `nam` va `thap_ky`.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc de phan tich.
            CotToanThieuError: khi mot cot bat buoc chi toan gia tri thieu.
            LoiDuAnError: khi khong con dong hop le nao sau khi loc.
        """
        yeu_cau = bool(yeu_cau_venue)
        if yeu_cau in self._cache_muc_tieu:
            return self._cache_muc_tieu[yeu_cau].copy()

        self._kiem_tra_cot(self._df, self._cot_bat_buoc)
        df = self._df
        so_vao = len(df)

        tien_te_chuan = df["currency"].astype("string").str.strip()
        hop_le_tien_te = (tien_te_chuan == self._tien_te).fillna(False).to_numpy(dtype=bool)

        # Neu cot ngay dang int/float (`1900.0`) hoac mix `YYYY` voi `YYYY-MM-DD`,
        # chuan ve `YYYY` truoc khi ep ISO8601 de tranh float bi ep thanh 1970 ns
        cot_ngay = df["menu_date"]
        if pd.api.types.is_datetime64_any_dtype(cot_ngay):
            ngay = pd.to_datetime(cot_ngay)
        else:
            txt_ngay = cot_ngay.astype("string").str.strip()
            txt_ngay = txt_ngay.str.replace(r"^(\d{4})\.0+$", r"\1", regex=True)
            txt_ngay = txt_ngay.mask(txt_ngay.str.match(r"^\d+(\.\d+)+$", na=False))
            ngay = pd.to_datetime(txt_ngay, errors="coerce", format="ISO8601")
        nam = ngay.dt.year
        hop_le_ngay = (
            (ngay.notna() & nam.between(self._nam_bat_dau, self._nam_ket_thuc))
            .fillna(False)
            .to_numpy(dtype=bool)
        )

        gia = pd.to_numeric(df["price"], errors="coerce")
        gia_np = gia.to_numpy(dtype=float)
        hop_le_gia = np.isfinite(gia_np) & (gia_np > self._gia_toi_thieu)

        ten_mon_chuan = df["dish_name"].astype("string").str.strip()
        hop_le_mon = (
            (df["dish_name"].notna() & (ten_mon_chuan != ""))
            .fillna(False)
            .to_numpy(dtype=bool)
        )

        # Dem tuan tu theo tung dieu kien de khong dem trung mot dong
        con_1 = hop_le_tien_te
        loai_tien_te = int((~hop_le_tien_te).sum())

        con_2 = con_1 & hop_le_ngay
        loai_ngay = int((con_1 & ~hop_le_ngay).sum())

        con_3 = con_2 & hop_le_gia
        loai_gia = int((con_2 & ~hop_le_gia).sum())

        con_4 = con_3 & hop_le_mon
        loai_mon = int((con_3 & ~hop_le_mon).sum())

        mat_na_cuoi = con_4
        loai_venue = 0
        if yeu_cau:
            venue_chuan = df["venue"].astype("string").str.strip()
            hop_le_venue = (
                (df["venue"].notna() & (venue_chuan != ""))
                .fillna(False)
                .to_numpy(dtype=bool)
            )
            mat_na_cuoi = con_4 & hop_le_venue
            loai_venue = int((con_4 & ~hop_le_venue).sum())

        so_ra = int(mat_na_cuoi.sum())
        tong_loai = loai_tien_te + loai_ngay + loai_gia + loai_mon + loai_venue

        if yeu_cau not in self._da_log_loc:
            self._da_log_loc.add(yeu_cau)
            logger.info(
                "Loc du lieu muc tieu (yeu_cau_venue=%s, tien_te=%s, giai_doan=%d-%d, "
                "gia>%.4g): vao=%d, ra=%d, tong_loai=%d [tien_te=%d, ngay=%d, gia=%d, "
                "ten_mon=%d, venue=%d]",
                yeu_cau,
                self._tien_te,
                self._nam_bat_dau,
                self._nam_ket_thuc,
                self._gia_toi_thieu,
                so_vao,
                so_ra,
                tong_loai,
                loai_tien_te,
                loai_ngay,
                loai_gia,
                loai_mon,
                loai_venue,
            )

        if so_ra == 0:
            cot_loi = "currency, menu_date, price, dish_name"
            if yeu_cau:
                cot_loi += ", venue"
            raise LoiDuAnError(
                "Khong co dong du lieu nao thoa dieu kien loc phan tich.",
                cot=cot_loi,
            )

        ket_qua = df.loc[mat_na_cuoi].copy()
        ket_qua["price"] = gia_np[mat_na_cuoi]
        ket_qua["nam"] = nam.iloc[mat_na_cuoi].astype(int)
        ket_qua["thap_ky"] = (ket_qua["nam"] // 10) * 10
        self._cache_muc_tieu[yeu_cau] = ket_qua
        return ket_qua.copy()

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop thong ke mo ta gia theo danh sach cot nhom chi dinh.

        Tham so:
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            Bang DataFrame moi, moi dong la mot nhom kem cac cot thong ke gia.

        Ngoai le:
            BangRongError: khi bang du lieu rong.
            ThieuCotError: khi `theo` rong, co cot khong ton tai hoac thieu `price`.
            CotToanThieuError: khi `price` hoac cot nhom chi toan gia tri thieu.
        """
        return self._tong_hop_tren(self._df, theo)

    def _chon_top_mon(self, df_loc: pd.DataFrame) -> pd.DataFrame:
        """Tra ve tap con cua top N mon an pho bien nhat (sap xep xac dinh khi dong hang)."""
        dem = (
            df_loc.groupby("dish_name", sort=False)
            .size()
            .rename("so_luong")
            .reset_index()
            .sort_values(["so_luong", "dish_name"], ascending=[False, True])
        )
        top_mon = dem.head(self._top_n)["dish_name"]
        return df_loc[df_loc["dish_name"].isin(top_mon)].copy()

    def bang_theo_thap_ky(self, df_loc: pd.DataFrame | None = None) -> pd.DataFrame:
        """Tinh bang gia theo thap ky tren tap Top N mon an pho bien nhat.

        Tham so:
            df_loc: bang da loc muc tieu (None thi tu dong goi `du_lieu_muc_tieu()`).

        Tra ve:
            Bang DataFrame thong ke gia cua Top N mon pho bien theo tung thap ky.

        Ngoai le:
            LoiDuAnError: khi du lieu muc tieu rong hoac thieu cot.
        """
        du_lieu = df_loc if df_loc is not None else self.du_lieu_muc_tieu()
        tap_top = self._chon_top_mon(du_lieu)
        bang = (
            self._tong_hop_tren(tap_top, ["thap_ky"])
            .sort_values("thap_ky")
            .reset_index(drop=True)
        )
        gia_dau = float(bang["gia_trung_vi"].iloc[0])
        if gia_dau > 0:
            bang["chi_so_tang_so_voi_dau"] = (bang["gia_trung_vi"] / gia_dau).round(2)
        else:
            bang["chi_so_tang_so_voi_dau"] = float("nan")
        return bang

    def _loc_du_lieu_co_venue(self, df_loc: pd.DataFrame | None) -> pd.DataFrame:
        """Lay du lieu muc tieu da dam bao co cot `venue` hop le."""
        if df_loc is None:
            return self.du_lieu_muc_tieu(yeu_cau_venue=True)
        if "venue" not in df_loc.columns:
            raise ThieuCotError("Bang du lieu thieu cot 'venue'.", cot="venue")
        venue_chuan = df_loc["venue"].astype("string").str.strip()
        hop_le = (df_loc["venue"].notna() & (venue_chuan != "")).fillna(False)
        ket_qua = df_loc.loc[hop_le].copy()
        so_vao = len(df_loc)
        so_ra = len(ket_qua)
        if not self._da_log_venue_rieng:
            self._da_log_venue_rieng = True
            logger.info(
                "Loc rieng cho venue: vao=%d, ra=%d, bi_loai_thieu_venue=%d",
                so_vao,
                so_ra,
                so_vao - so_ra,
            )
        if ket_qua.empty:
            raise LoiDuAnError("Khong co dong du lieu nao co gia tri 'venue' hop le.", cot="venue")
        return ket_qua

    def bang_theo_venue(self, df_loc: pd.DataFrame | None = None) -> pd.DataFrame:
        """Tinh bang gia theo loai dia diem (venue) tren toan bo mon hop le dat nguong.

        Tham so:
            df_loc: bang da loc muc tieu (None thi tu dong goi `du_lieu_muc_tieu(True)`).

        Tra ve:
            Bang DataFrame thong ke gia theo venue sap giam dan theo trung vi.

        Ngoai le:
            LoiDuAnError: khi khong co nhom venue nao dat `so_luong_toi_thieu_moi_nhom`.
        """
        du_lieu = self._loc_du_lieu_co_venue(df_loc)
        bang_goc = self._tong_hop_tren(du_lieu, ["venue"])
        du_mau = bang_goc[bang_goc["so_luong"] >= self._nguong_nhom].copy()
        duoi_nguong = bang_goc[bang_goc["so_luong"] < self._nguong_nhom]

        if not self._da_log_venue:
            self._da_log_venue = True
            logger.info(
                "Loc nhom venue theo nguong >= %d: tong_nhom=%d, dat_nguong=%d, "
                "loai_nhom=%d, dong_duoi_nguong=%d",
                self._nguong_nhom,
                len(bang_goc),
                len(du_mau),
                len(duoi_nguong),
                int(duoi_nguong["so_luong"].sum()) if not duoi_nguong.empty else 0,
            )

        if du_mau.empty:
            raise LoiDuAnError(
                f"Khong co loai dia diem (venue) nao dat nguong toi thieu "
                f"{self._nguong_nhom} quan sat.",
                cot="venue",
            )
        return du_mau.sort_values(
            ["gia_trung_vi", "venue"], ascending=[False, True]
        ).reset_index(drop=True)

    def bang_top_mon(self, df_loc: pd.DataFrame | None = None) -> pd.DataFrame:
        """Tinh bang thong ke cho top N mon an pho bien nhat tren tap muc tieu.

        Tham so:
            df_loc: bang da loc muc tieu (None thi tu dong goi `du_lieu_muc_tieu()`).

        Tra ve:
            Bang DataFrame thong ke top N mon pho bien sap theo so luong giam dan.

        Ngoai le:
            LoiDuAnError: khi du lieu muc tieu rong hoac thieu cot.
        """
        du_lieu = df_loc if df_loc is not None else self.du_lieu_muc_tieu()
        tap_top = self._chon_top_mon(du_lieu)
        bang = self._tong_hop_tren(tap_top, ["dish_name"])
        return bang.sort_values(
            ["so_luong", "dish_name"], ascending=[False, True]
        ).reset_index(drop=True)

    def bang_cheo_thap_ky_venue(self, df_loc: pd.DataFrame | None = None) -> pd.DataFrame:
        """Tao bang cheo gia trung vi theo thap ky va cac venue dat nguong tong.

        Tham so:
            df_loc: bang da loc muc tieu (None thi tu dong goi `du_lieu_muc_tieu(True)`).

        Tra ve:
            Bang DataFrame pivot gia trung vi theo thap ky (dong) va venue (cot).

        Ngoai le:
            LoiDuAnError: khi khong co venue dat nguong hoac du lieu rong.
        """
        du_lieu = self._loc_du_lieu_co_venue(df_loc)
        venues_hop_le = self.bang_theo_venue(du_lieu)["venue"].tolist()
        tap_loc = du_lieu[du_lieu["venue"].isin(venues_hop_le)]
        bang_cheo = pd.pivot_table(
            tap_loc,
            values="price",
            index="thap_ky",
            columns="venue",
            aggfunc="median",
        )
        return bang_cheo.round(4).reset_index()

    @staticmethod
    def _cac_ten_dong_hang(bang: pd.DataFrame, cot_ten: str, cot_gia_tri: str, muc: float) -> str:
        """Gop tat ca ten dat cung gia tri `muc` thanh chuoi sap xep xac dinh."""
        gia_tri_cot = bang[cot_gia_tri].to_numpy(dtype=float)
        khop = np.isclose(gia_tri_cot, muc, rtol=0.0, atol=1e-9)
        cac_ten = sorted(bang.loc[khop, cot_ten].astype(str).tolist())
        return DAU_PHAN_CACH_DONG_HANG.join(cac_ten)

    def tra_loi_cau_hoi(self) -> dict[str, object]:
        """Tra loi hai ve cua cau hoi phan tich kem xu ly dong hang xac dinh.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien cac con so va chuoi tra loi cho `ket_qua/tom_tat.json`.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc de phan tich.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
            LoiDuAnError: khi khong co du lieu hoac khong co venue dat nguong.
        """
        du_lieu = self.du_lieu_muc_tieu()
        theo_thap_ky = self.bang_theo_thap_ky(du_lieu)
        theo_venue = self.bang_theo_venue(du_lieu)
        top_mon = self.bang_top_mon(du_lieu)

        dong_dau = theo_thap_ky.iloc[0]
        dong_cuoi = theo_thap_ky.iloc[-1]
        dong_dinh = theo_thap_ky.loc[theo_thap_ky["gia_trung_vi"].idxmax()]

        gia_dau = float(dong_dau["gia_trung_vi"])
        gia_cuoi = float(dong_cuoi["gia_trung_vi"])
        ty_le_tang = round(gia_cuoi / gia_dau, 2) if gia_dau > 0 else 0.0

        gia_venue_cao = float(theo_venue["gia_trung_vi"].max())
        gia_venue_thap = float(theo_venue["gia_trung_vi"].min())
        ten_venue_cao = self._cac_ten_dong_hang(
            theo_venue, "venue", "gia_trung_vi", gia_venue_cao
        )
        ten_venue_thap = self._cac_ten_dong_hang(
            theo_venue, "venue", "gia_trung_vi", gia_venue_thap
        )
        if len(theo_venue) == 1:
            logger.warning(
                "Chi co 1 nhom venue ('%s') dat nguong %d quan sat; ty so chenh lech bang 1.0.",
                ten_venue_cao,
                self._nguong_nhom,
            )
        ty_so_venue = round(gia_venue_cao / gia_venue_thap, 2) if gia_venue_thap > 0 else 0.0

        max_mon = float(top_mon["so_luong"].max())
        ten_mon_pho_bien = self._cac_ten_dong_hang(
            top_mon, "dish_name", "so_luong", max_mon
        )

        ket_qua: dict[str, object] = {
            "so_dong_usd_hop_le": int(len(du_lieu)),
            "so_mon_pho_bien": int(len(top_mon)),
            "mon_pho_bien_nhat": ten_mon_pho_bien,
            "thap_ky_dau": int(dong_dau["thap_ky"]),
            "gia_trung_vi_thap_ky_dau_usd": round(gia_dau, 2),
            "thap_ky_cuoi": int(dong_cuoi["thap_ky"]),
            "gia_trung_vi_thap_ky_cuoi_usd": round(gia_cuoi, 2),
            "ty_le_tang_gia_theo_thap_ky": ty_le_tang,
            "thap_ky_gia_cao_nhat": int(dong_dinh["thap_ky"]),
            "gia_trung_vi_thap_ky_cao_nhat_usd": round(float(dong_dinh["gia_trung_vi"]), 2),
            "venue_cao_nhat": ten_venue_cao,
            "gia_trung_vi_venue_cao_nhat_usd": round(gia_venue_cao, 2),
            "venue_thap_nhat": ten_venue_thap,
            "gia_trung_vi_venue_thap_nhat_usd": round(gia_venue_thap, 2),
            "ty_so_venue_cao_tren_thap": ty_so_venue,
        }
        logger.info(
            "Phan tich xong: %d dong (%s), %d->%d (x%.2f), cao=%s (%.2f %s), "
            "thap=%s (%.2f %s), chenh_lech=x%.2f",
            ket_qua["so_dong_usd_hop_le"],
            self._tien_te,
            ket_qua["thap_ky_dau"],
            ket_qua["thap_ky_cuoi"],
            ket_qua["ty_le_tang_gia_theo_thap_ky"],
            ket_qua["venue_cao_nhat"],
            ket_qua["gia_trung_vi_venue_cao_nhat_usd"],
            self._tien_te,
            ket_qua["venue_thap_nhat"],
            ket_qua["gia_trung_vi_venue_thap_nhat_usd"],
            self._tien_te,
            ket_qua["ty_so_venue_cao_tren_thap"],
        )
        return ket_qua

    def xuat_cac_bang(self, thu_muc_bang: str | Path) -> list[Path]:
        """Xuat cac bang tong hop CSV ra thu muc chi dinh theo ten tep trong YAML.

        Tham so:
            thu_muc_bang: duong dan thu muc luu cac tep CSV ket qua.

        Tra ve:
            Danh sach duong dan cac tep CSV da ghi.

        Ngoai le:
            LoiCauHinhError: khi ten tep bang thoat ra ngoai `thu_muc_bang`.
            LoiDuAnError: khi du lieu khong hop le de phan tich.
            OSError: khi khong ghi duoc tep CSV.
        """
        dich = Path(thu_muc_bang).resolve()
        dich.mkdir(parents=True, exist_ok=True)
        du_lieu = self.du_lieu_muc_tieu()

        cac_bang: tuple[tuple[str, pd.DataFrame], ...] = (
            (self._tep_bang["theo_thap_ky"], self.bang_theo_thap_ky(du_lieu)),
            (self._tep_bang["theo_venue"], self.bang_theo_venue(du_lieu)),
            (self._tep_bang["top_mon"], self.bang_top_mon(du_lieu)),
            (self._tep_bang["thap_ky_venue"], self.bang_cheo_thap_ky_venue(du_lieu)),
        )
        ket_qua: list[Path] = []
        for ten_tep, bang in cac_bang:
            duong_dan = (dich / ten_tep).resolve()
            if not duong_dan.is_relative_to(dich):
                raise LoiCauHinhError(
                    "Tep bang phan tich khong duoc nam ngoai thu muc dau ra.",
                    tep=duong_dan,
                    cot="phan_tich.tep_bang",
                )
            duong_dan.parent.mkdir(parents=True, exist_ok=True)
            bang.to_csv(duong_dan, index=False, encoding=self._ma_hoa)
            ket_qua.append(duong_dan)
            logger.info(
                "Da ghi bang tong hop '%s' (%d dong).",
                _duong_dan_hien_thi(duong_dan, dich),
                len(bang),
            )
        return ket_qua

    def __len__(self) -> int:
        """Tra ve so dong cua bang du lieu dang giu trong bo phan tich.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen la so dong cua `self._df`.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return len(self._df)

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta BoPhanTich voi so dong va giai doan nam muc tieu.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien doi tuong `BoPhanTich`.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return (
            f"BoPhanTich(so_dong={len(self._df)}, "
            f"tien_te='{self._tien_te}', "
            f"giai_doan=({self._nam_bat_dau}, {self._nam_ket_thuc}))"
        )


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        BangRongError: khi `df` khong co dong nao.
        ThieuCotError: khi mot ten cot trong `theo` khong co trong `df`.
        CotToanThieuError: khi `price` hoac cot nhom chi toan gia tri thieu.
    """
    return BoPhanTich(df).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich tu bang du lieu da lam sach.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien gom cac con so va chuoi tra loi cho tung phan cua cau hoi.

    Ngoai le:
        BangRongError: khi `df` khong co dong nao.
        ThieuCotError: khi thieu cot bat buoc de phan tich.
        CotToanThieuError: khi cot bat buoc chi toan gia tri thieu.
        LoiDuAnError: khi khong co du lieu thoa dieu kien loc.
    """
    return BoPhanTich(df).tra_loi_cau_hoi()
