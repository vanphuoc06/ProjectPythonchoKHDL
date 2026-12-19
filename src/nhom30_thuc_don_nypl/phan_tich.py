"""Phan tich du lieu thuc don NYPL da lam sach va tra loi cau hoi nghien cuu."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, CotToanThieuError, LoiDuAnError, ThieuCotError
from .nap import _tai_cau_hinh_mac_dinh

logger = logging.getLogger(__name__)

COT_PHAN_TICH_BAT_BUOC: tuple[str, ...] = (
    "price",
    "menu_date",
    "currency",
    "venue",
    "dish_name",
)


class BoPhanTich:
    """Tong hop so lieu va tra loi cau hoi bien dong gia theo thap ky va venue.

    Tham so:
        df: bang du lieu da lam sach (khong sua bang truyen vao).
        cau_hinh: doi tuong CauHinh; None thi doc cau_hinh.yaml mac dinh.

    Tra ve:
        Doi tuong BoPhanTich san sang goi `tong_hop()` va `tra_loi_cau_hoi()`.

    Ngoai le:
        LoiCauHinhError: khi muc `phan_tich` trong YAML thieu khoa.
        BangRongError: khi bang dau vao rong.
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
            LoiCauHinhError: khi thieu khoa trong `phan_tich`.
        """
        if df.empty:
            raise BangRongError("Bang du lieu rong, khong the phan tich.")
        ch = cau_hinh if cau_hinh is not None else _tai_cau_hinh_mac_dinh()
        self._tien_te: str = str(ch.lay("phan_tich", "tien_te_muc_tieu"))
        self._nam_bat_dau: int = int(ch.lay("phan_tich", "nam_bat_dau"))
        self._nam_ket_thuc: int = int(ch.lay("phan_tich", "nam_ket_thuc"))
        self._top_n: int = int(ch.lay("phan_tich", "top_n_mon_pho_bien"))
        self._nguong_nhom: int = int(ch.lay("phan_tich", "so_luong_toi_thieu_moi_nhom"))
        self._ma_hoa: str = ch.ma_hoa_nap
        self._df: pd.DataFrame = df.copy()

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
            gia: mang NumPy 1 chieu chua cac gia tri gia khong am.

        Tra ve:
            Tu dien gom count, median, mean, std, q25, q75.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if gia.size == 0:
            return {
                "so_luong": 0,
                "gia_trung_vi": float("nan"),
                "gia_trung_binh": float("nan"),
                "do_lech_chuan": float("nan"),
                "q25": float("nan"),
                "q75": float("nan"),
            }
        ddof = 1 if gia.size > 1 else 0
        q25, trung_vi, q75 = np.percentile(gia, [25, 50, 75])
        return {
            "so_luong": int(gia.size),
            "gia_trung_vi": round(float(trung_vi), 4),
            "gia_trung_binh": round(float(np.mean(gia)), 4),
            "do_lech_chuan": round(float(np.std(gia, ddof=ddof)), 4),
            "q25": round(float(q25), 4),
            "q75": round(float(q75), 4),
        }

    def _kiem_tra_cot(self, danh_sach_cot: tuple[str, ...] | list[str]) -> None:
        """Kiem tra bang co du cac cot yeu cau va khong toan gia tri thieu."""
        thieu = [cot for cot in danh_sach_cot if cot not in self._df.columns]
        if thieu:
            raise ThieuCotError(
                "Bang du lieu thieu cot bat buoc cho phan tich.",
                cot=", ".join(thieu),
            )
        for cot in danh_sach_cot:
            if self._df[cot].isna().all():
                raise CotToanThieuError(
                    "Cot du lieu chi chua toan gia tri thieu.",
                    cot=cot,
                )

    def du_lieu_muc_tieu(self, yeu_cau_venue: bool = False) -> pd.DataFrame:
        """Loc tap con USD trong giai doan cau hinh co gia duong va ten mon hop le.

        Tham so:
            yeu_cau_venue: True neu bat buoc co gia tri `venue` (dung cho thong ke theo dia diem).

        Tra ve:
            Bang DataFrame da loc kem hai cot dan xuat `nam` va `thap_ky`.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc de phan tich.
            CotToanThieuError: khi mot cot bat buoc chi toan gia tri thieu.
            LoiDuAnError: khi khong con dong hop le nao sau khi loc.
        """
        self._kiem_tra_cot(COT_PHAN_TICH_BAT_BUOC)
        df = self._df
        ngay = pd.to_datetime(df["menu_date"], errors="coerce")
        nam = ngay.dt.year
        gia = pd.to_numeric(df["price"], errors="coerce")

        dieu_kien = (
            (df["currency"] == self._tien_te)
            & nam.between(self._nam_bat_dau, self._nam_ket_thuc)
            & (gia > 0)
            & df["dish_name"].notna()
        )
        if yeu_cau_venue:
            dieu_kien &= df["venue"].notna()
        ket_qua = df.loc[dieu_kien].copy()
        if ket_qua.empty:
            raise LoiDuAnError(
                "Khong co dong du lieu nao thoa dieu kien tien te, giai doan va gia duong.",
                cot="currency, menu_date, price",
            )
        ket_qua["price"] = gia.loc[dieu_kien].astype(float)
        ket_qua["nam"] = nam.loc[dieu_kien].astype(int)
        ket_qua["thap_ky"] = (ket_qua["nam"] // 10) * 10
        return ket_qua

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop thong ke mo ta gia theo danh sach cot nhom chi dinh.

        Tham so:
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            Bang DataFrame moi, moi dong la mot nhom kem cac cot thong ke gia.

        Ngoai le:
            ThieuCotError: khi `theo` rong, co cot khong ton tai hoac thieu `price`.
            CotToanThieuError: khi `price` hoac cot nhom chi toan gia tri thieu.
        """
        if not theo:
            raise ThieuCotError("Danh sach cot nhom `theo` khong duoc rong.", cot="theo")
        self._kiem_tra_cot([*theo, "price"])

        hop_le = self._df.dropna(subset=[*theo, "price"]).copy()
        hop_le["price"] = pd.to_numeric(hop_le["price"], errors="coerce")
        hop_le = hop_le.dropna(subset=["price"])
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

    def _chon_top_mon(self, df_loc: pd.DataFrame) -> pd.DataFrame:
        """Tra ve tap con cua top N mon an pho bien nhat theo so lan xuat hien."""
        dem_mon = df_loc["dish_name"].value_counts()
        top_mon = dem_mon.head(self._top_n).index
        return df_loc[df_loc["dish_name"].isin(top_mon)].copy()

    def bang_theo_thap_ky(self, df_loc: pd.DataFrame | None = None) -> pd.DataFrame:
        """Tinh bang gia theo thap ky cho nhom mon an pho bien.

        Tham so:
            df_loc: bang da loc muc tieu (None thi tu dong goi `du_lieu_muc_tieu()`).

        Tra ve:
            Bang DataFrame thong ke gia cua cac mon pho bien theo tung thap ky.

        Ngoai le:
            LoiDuAnError: khi du lieu muc tieu rong hoac thieu cot.
        """
        du_lieu = df_loc if df_loc is not None else self.du_lieu_muc_tieu()
        tap_top = self._chon_top_mon(du_lieu)
        phan_tich_top = BoPhanTich(tap_top, cau_hinh=None)
        bang = phan_tich_top.tong_hop(["thap_ky"]).sort_values("thap_ky").reset_index(drop=True)
        bang["chi_so_tang_so_voi_dau"] = (
            bang["gia_trung_vi"] / bang["gia_trung_vi"].iloc[0]
        ).round(2)
        return bang

    def bang_theo_venue(self, df_loc: pd.DataFrame | None = None) -> pd.DataFrame:
        """Tinh bang gia theo loai dia diem (venue), loc nhom du so quan sat.

        Tham so:
            df_loc: bang da loc muc tieu (None thi tu dong goi `du_lieu_muc_tieu()`).

        Tra ve:
            Bang DataFrame thong ke gia theo venue sap giam dan theo trung vi.

        Ngoai le:
            LoiDuAnError: khi du lieu muc tieu rong hoac thieu cot.
        """
        du_lieu = df_loc if df_loc is not None else self.du_lieu_muc_tieu(yeu_cau_venue=True)
        du_lieu = du_lieu[du_lieu["venue"].notna()].copy()
        phan_tich_loc = BoPhanTich(du_lieu, cau_hinh=None)
        bang = phan_tich_loc.tong_hop(["venue"])
        du_mau = bang[bang["so_luong"] >= self._nguong_nhom]
        if not du_mau.empty:
            bang = du_mau
        return bang.sort_values("gia_trung_vi", ascending=False).reset_index(drop=True)

    def bang_top_mon(self, df_loc: pd.DataFrame | None = None) -> pd.DataFrame:
        """Tinh bang thong ke cho top N mon an pho bien nhat.

        Tham so:
            df_loc: bang da loc muc tieu (None thi tu dong goi `du_lieu_muc_tieu()`).

        Tra ve:
            Bang DataFrame thong ke top N mon pho bien sap theo so luong giam dan.

        Ngoai le:
            LoiDuAnError: khi du lieu muc tieu rong hoac thieu cot.
        """
        du_lieu = df_loc if df_loc is not None else self.du_lieu_muc_tieu()
        tap_top = self._chon_top_mon(du_lieu)
        phan_tich_top = BoPhanTich(tap_top, cau_hinh=None)
        bang = phan_tich_top.tong_hop(["dish_name"])
        return bang.sort_values("so_luong", ascending=False).reset_index(drop=True)

    def bang_cheo_thap_ky_venue(self, df_loc: pd.DataFrame | None = None) -> pd.DataFrame:
        """Tao bang cheo gia trung vi theo thap ky (dong) va venue (cot).

        Tham so:
            df_loc: bang da loc muc tieu (None thi tu dong goi `du_lieu_muc_tieu()`).

        Tra ve:
            Bang DataFrame pivot gia trung vi (USD) theo thap ky va venue.

        Ngoai le:
            LoiDuAnError: khi du lieu muc tieu rong hoac thieu cot.
        """
        du_lieu = df_loc if df_loc is not None else self.du_lieu_muc_tieu(yeu_cau_venue=True)
        du_lieu = du_lieu[du_lieu["venue"].notna()].copy()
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

    def tra_loi_cau_hoi(self) -> dict[str, object]:
        """Tra loi cau hoi phan tich bang tu dien cac chi so khoa hoc va ro rang.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien cac con so va chuoi tra loi cho `ket_qua/tom_tat.json`.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc de phan tich.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
            LoiDuAnError: khi khong co du lieu thoa dieu kien loc.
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

        venue_cao = theo_venue.iloc[0]
        venue_thap = theo_venue.iloc[-1]
        gia_venue_cao = float(venue_cao["gia_trung_vi"])
        gia_venue_thap = float(venue_thap["gia_trung_vi"])
        ty_so_venue = round(gia_venue_cao / gia_venue_thap, 2) if gia_venue_thap > 0 else 0.0

        ket_qua: dict[str, object] = {
            "so_dong_usd_hop_le": int(len(du_lieu)),
            "so_mon_pho_bien": int(len(top_mon)),
            "mon_pho_bien_nhat": str(top_mon.iloc[0]["dish_name"]),
            "thap_ky_dau": int(dong_dau["thap_ky"]),
            "gia_trung_vi_thap_ky_dau_usd": round(gia_dau, 2),
            "thap_ky_cuoi": int(dong_cuoi["thap_ky"]),
            "gia_trung_vi_thap_ky_cuoi_usd": round(gia_cuoi, 2),
            "ty_le_tang_gia_theo_thap_ky": ty_le_tang,
            "thap_ky_gia_cao_nhat": int(dong_dinh["thap_ky"]),
            "gia_trung_vi_thap_ky_cao_nhat_usd": round(float(dong_dinh["gia_trung_vi"]), 2),
            "venue_cao_nhat": str(venue_cao["venue"]),
            "gia_trung_vi_venue_cao_nhat_usd": round(gia_venue_cao, 2),
            "venue_thap_nhat": str(venue_thap["venue"]),
            "gia_trung_vi_venue_thap_nhat_usd": round(gia_venue_thap, 2),
            "ty_so_venue_cao_tren_thap": ty_so_venue,
        }
        logger.info(
            "Phan tich xong: %d dong USD, %d->%d (x%.2f), cao=%s (%.2f USD), thap=%s (%.2f USD)",
            ket_qua["so_dong_usd_hop_le"],
            ket_qua["thap_ky_dau"],
            ket_qua["thap_ky_cuoi"],
            ket_qua["ty_le_tang_gia_theo_thap_ky"],
            ket_qua["venue_cao_nhat"],
            ket_qua["gia_trung_vi_venue_cao_nhat_usd"],
            ket_qua["venue_thap_nhat"],
            ket_qua["gia_trung_vi_venue_thap_nhat_usd"],
        )
        return ket_qua

    def xuat_cac_bang(self, thu_muc_bang: str | Path) -> list[Path]:
        """Xuat cac bang tong hop CSV ra thu muc ket_qua/bang/.

        Tham so:
            thu_muc_bang: duong dan thu muc luu cac tep CSV ket qua.

        Tra ve:
            Danh sach duong dan cac tep CSV da ghi.

        Ngoai le:
            LoiDuAnError: khi du lieu khong hop le de phan tich.
            OSError: khi khong ghi duoc tep CSV.
        """
        dich = Path(thu_muc_bang)
        dich.mkdir(parents=True, exist_ok=True)
        du_lieu = self.du_lieu_muc_tieu()

        cac_bang: tuple[tuple[str, pd.DataFrame], ...] = (
            ("b1_gia_theo_thap_ky.csv", self.bang_theo_thap_ky(du_lieu)),
            ("b2_gia_theo_venue.csv", self.bang_theo_venue(du_lieu)),
            ("b3_top_mon_pho_bien.csv", self.bang_top_mon(du_lieu)),
            ("b4_thap_ky_va_venue.csv", self.bang_cheo_thap_ky_venue(du_lieu)),
        )
        ket_qua: list[Path] = []
        for ten_tep, bang in cac_bang:
            duong_dan = dich / ten_tep
            bang.to_csv(duong_dan, index=False, encoding=self._ma_hoa)
            ket_qua.append(duong_dan)
            logger.info("Da ghi bang tong hop '%s' (%d dong).", duong_dan, len(bang))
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

