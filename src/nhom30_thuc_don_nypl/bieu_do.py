"""Ve va xuat 5 bieu do phan tich thuc don NYPL ra tep PNG (>= 150 dpi)."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .phan_tich import BoPhanTich, _duong_dan_hien_thi

logger = logging.getLogger(__name__)


class BoVeBieuDo:
    """Ve 5 bieu do phan tich tu ket qua cua BoPhanTich theo chuan Bai 17.

    Tham so:
        phan_tich: doi tuong BoPhanTich cung cap cac bang so lieu da tong hop.
        cau_hinh: doi tuong CauHinh cung cap dpi, kich thuoc va dinh dang; None thi dung
            `phan_tich.cau_hinh`.

    Tra ve:
        Doi tuong BoVeBieuDo san sang goi `ve_tat_ca(thu_muc_ra)`.

    Ngoai le:
        LoiCauHinhError: khi thieu khoa trong muc `bieu_do` hoac `phan_tich` cua YAML.
    """

    def __init__(self, phan_tich: BoPhanTich, cau_hinh: CauHinh | None = None) -> None:
        """Khoi tao bo ve bieu do theo quan he chua voi BoPhanTich va CauHinh.

        Tham so:
            phan_tich: doi tuong BoPhanTich da khoi tao voi bang du lieu sach.
            cau_hinh: doi tuong CauHinh; None thi tai su dung `phan_tich.cau_hinh`.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiCauHinhError: khi thieu khoa trong muc `bieu_do` hoac `phan_tich`.
        """
        ch = cau_hinh if cau_hinh is not None else phan_tich.cau_hinh
        if matplotlib.get_backend().lower() != "agg":
            plt.switch_backend("Agg")
        self._phan_tich: BoPhanTich = phan_tich
        self._dpi: int = int(ch.dpi)
        kich_thuoc = ch.lay("bieu_do", "kich_thuoc_mac_dinh")
        self._kich_thuoc: tuple[float, float] = (float(kich_thuoc[0]), float(kich_thuoc[1]))
        self._dinh_dang: str = str(ch.lay("bieu_do", "dinh_dang")).lstrip(".")

        pt = ch.lay("phan_tich")
        self._tien_te: str = str(pt.get("tien_te_muc_tieu", "Dollars")).strip()
        self._nam_bat_dau: int = int(ch.lay("phan_tich", "nam_bat_dau"))
        self._nam_ket_thuc: int = int(ch.lay("phan_tich", "nam_ket_thuc"))
        self._giai_doan: str = f"{self._nam_bat_dau}\u2013{self._nam_ket_thuc}"
        self._top_n: int = int(pt.get("top_n_mon_pho_bien", 10))

    @property
    def dpi(self) -> int:
        """Tra ve do phan giai PNG (dpi) tu cau hinh.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen do phan giai dpi.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._dpi

    @staticmethod
    def _trang_tri_truc(ax: plt.Axes) -> None:
        """An vien tren/phai de bieu do thoang va hien dai hon."""
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    def _luu_hinh(self, fig: plt.Figure, duong_dan: Path) -> Path:
        """Luu Figure ra tep voi dpi cau hinh va dong Figure ngay sau do."""
        fig.savefig(duong_dan, dpi=self._dpi, bbox_inches="tight")
        plt.close(fig)
        logger.info(
            "Da xuat bieu do '%s' (dpi=%d).",
            _duong_dan_hien_thi(duong_dan, duong_dan.parent),
            self._dpi,
        )
        return duong_dan

    def _ve_gia_theo_thap_ky(self, bang: pd.DataFrame, thu_muc: Path) -> Path:
        """Ve bieu do duong gia trung vi mon pho bien theo thap ky kem khoang Q25-Q75."""
        fig, ax = plt.subplots(figsize=self._kich_thuoc)
        x = bang["thap_ky"].to_numpy(dtype=int)
        y = bang["gia_trung_vi"].to_numpy(dtype=float)
        q25 = bang["q25"].to_numpy(dtype=float)
        q75 = bang["q75"].to_numpy(dtype=float)

        ax.fill_between(
            x, q25, q75, alpha=0.2, color="#2b6cb0", label="Khoảng tứ phân vị (Q25–Q75)"
        )
        ax.plot(
            x,
            y,
            marker="o",
            linewidth=2.2,
            color="#1a365d",
            label=f"Giá trung vị ({self._tien_te})",
        )

        vi_tri_max = int(np.argmax(y))
        ax.annotate(
            f"Đỉnh: {y[vi_tri_max]:.2f} {self._tien_te} ({x[vi_tri_max]}s)",
            xy=(x[vi_tri_max], y[vi_tri_max]),
            xytext=(0, 14),
            textcoords="offset points",
            ha="center",
            fontsize=9,
            arrowprops={"arrowstyle": "->", "color": "#c53030"},
        )

        ax.set_xticks(x)
        ax.set_xticklabels([f"{nam}s" for nam in x])
        ax.set_ylim(bottom=0)
        ax.set_xlabel("Thập kỷ")
        ax.set_ylabel(f"Giá món ăn ({self._tien_te})")
        ax.set_title(
            f"Biến động giá trung vị các món ăn phổ biến theo thập kỷ ({self._tien_te})"
        )
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend(loc="upper left")
        self._trang_tri_truc(ax)

        return self._luu_hinh(fig, thu_muc / f"h1_gia_trung_vi_theo_thap_ky.{self._dinh_dang}")

    def _ve_gia_theo_venue(self, bang: pd.DataFrame, thu_muc: Path) -> Path:
        """Ve bieu do cot ngang gon dep cho cac venue tieu bieu (gom cao/thap nhat)."""
        gia_toan_bang = bang["gia_trung_vi"].to_numpy(dtype=float)
        gia_cao_nhat = float(np.max(gia_toan_bang))
        gia_thap_nhat = float(np.min(gia_toan_bang))
        la_cao = np.isclose(gia_toan_bang, gia_cao_nhat, rtol=0.0, atol=1e-9)
        la_thap = np.isclose(gia_toan_bang, gia_thap_nhat, rtol=0.0, atol=1e-9)

        if len(bang) > 12:
            top_sl = bang.sort_values("so_luong", ascending=False).head(10)
            chon = pd.concat([bang.loc[la_cao], top_sl, bang.loc[la_thap]]).drop_duplicates(
                "venue"
            )
        else:
            chon = bang
        bang_sap = chon.sort_values(
            ["gia_trung_vi", "venue"], ascending=[True, False]
        ).reset_index(drop=True)

        fig, ax = plt.subplots(figsize=self._kich_thuoc)
        nhan = [
            f"{v} (n={int(sl):,})"
            for v, sl in zip(bang_sap["venue"].astype(str), bang_sap["so_luong"])
        ]
        gia = bang_sap["gia_trung_vi"].to_numpy(dtype=float)

        mau_cao = "#c53030"
        mau_thap = "#2b6cb0"
        mau_thuong = "#2f855a"
        mau_sac: list[str] = []
        co_cao = co_thap = co_thuong = False
        for g in gia:
            if np.isclose(g, gia_cao_nhat, rtol=0.0, atol=1e-9):
                mau_sac.append(mau_cao)
                co_cao = True
            elif np.isclose(g, gia_thap_nhat, rtol=0.0, atol=1e-9):
                mau_sac.append(mau_thap)
                co_thap = True
            else:
                mau_sac.append(mau_thuong)
                co_thuong = True

        cac_cot = ax.barh(nhan, gia, color=mau_sac, edgecolor="#1a202c", linewidth=0.7)
        max_gia = float(np.max(gia)) if gia.size > 0 else 1.0
        for cot, gt in zip(cac_cot, gia):
            ax.text(
                gt + max_gia * 0.015,
                cot.get_y() + cot.get_height() / 2,
                f"{gt:.2f} {self._tien_te}",
                va="center",
                fontsize=9,
            )

        chu_giai: list[Patch] = []
        if co_cao:
            chu_giai.append(Patch(facecolor=mau_cao, edgecolor="#1a202c", label="Cao nhất"))
        if co_thuong:
            chu_giai.append(
                Patch(facecolor=mau_thuong, edgecolor="#1a202c", label="Nhóm tiêu biểu")
            )
        if co_thap:
            chu_giai.append(Patch(facecolor=mau_thap, edgecolor="#1a202c", label="Thấp nhất"))
        if chu_giai:
            ax.legend(handles=chu_giai, loc="lower right", frameon=True)

        ax.set_xlim(left=0, right=max_gia * 1.18)
        ax.set_xlabel(f"Giá trung vị ({self._tien_te})")
        ax.set_ylabel("Loại địa điểm (số lượng quan sát)")
        ax.set_title(
            "Giá trung vị tại các loại địa điểm tiêu biểu và hai cực "
            f"({self._tien_te}, {self._giai_doan})"
        )
        ax.grid(True, axis="x", linestyle="--", alpha=0.4)
        self._trang_tri_truc(ax)

        return self._luu_hinh(fig, thu_muc / f"h2_gia_theo_venue.{self._dinh_dang}")

    def _ve_top_mon_pho_bien(self, bang: pd.DataFrame, thu_muc: Path) -> Path:
        """Ve bieu do cot ngang voi bang mau chuyen sac theo muc gia cho top mon pho bien."""
        bang_sap = bang.sort_values("gia_trung_vi", ascending=True).reset_index(drop=True)
        fig, ax = plt.subplots(figsize=self._kich_thuoc)
        nhan = [
            f"{ten} (n={int(sl):,})"
            for ten, sl in zip(bang_sap["dish_name"], bang_sap["so_luong"])
        ]
        gia = bang_sap["gia_trung_vi"].to_numpy(dtype=float)

        max_gia = float(np.max(gia)) if gia.size > 0 else 1.0
        bang_mau = plt.get_cmap("YlGnBu")
        if max_gia > 0:
            muc_mau = 0.35 + 0.55 * (gia / max_gia)
        else:
            muc_mau = np.full(len(gia), 0.55)
        mau_cot = [bang_mau(float(m)) for m in muc_mau]

        cac_cot = ax.barh(nhan, gia, color=mau_cot, edgecolor="#1a365d", linewidth=0.7, height=0.68)
        for cot, gt in zip(cac_cot, gia):
            ax.text(
                gt + max_gia * 0.015,
                cot.get_y() + cot.get_height() / 2,
                f"{gt:.2f} {self._tien_te}",
                va="center",
                fontsize=9,
                color="#1a202c",
            )

        chu_giai = [
            Patch(facecolor=bang_mau(0.35), edgecolor="#1a365d", label="Mức giá thấp"),
            Patch(facecolor=bang_mau(0.625), edgecolor="#1a365d", label="Mức giá trung bình"),
            Patch(facecolor=bang_mau(0.90), edgecolor="#1a365d", label="Mức giá cao"),
        ]
        ax.legend(handles=chu_giai, loc="lower right", frameon=True)

        ax.set_xlim(left=0, right=max_gia * 1.18)
        ax.set_xlabel(f"Giá trung vị ({self._tien_te})")
        ax.set_ylabel("Món ăn (số lượng quan sát)")
        ax.set_title(
            f"Giá trung vị của {len(bang)} món ăn phổ biến nhất "
            f"({self._tien_te}, {self._giai_doan})"
        )
        ax.grid(True, axis="x", linestyle="--", alpha=0.4)
        self._trang_tri_truc(ax)

        return self._luu_hinh(fig, thu_muc / f"h3_top_mon_pho_bien.{self._dinh_dang}")

    def _ve_gia_theo_thap_ky_tung_venue(
        self, bang_cheo: pd.DataFrame, bang_venue: pd.DataFrame, thu_muc: Path
    ) -> Path:
        """Ve bieu do nhieu duong so sanh gia trung vi theo thap ky cho cac venue chinh."""
        thap_ky = bang_cheo["thap_ky"].to_numpy(dtype=int)
        top_venues = (
            bang_venue.sort_values("so_luong", ascending=False)
            .head(6)["venue"]
            .astype(str)
            .tolist()
        )
        cot_venue = [v for v in top_venues if v in bang_cheo.columns]
        if not cot_venue:
            cot_venue = [c for c in bang_cheo.columns if c != "thap_ky"]

        fig, ax = plt.subplots(figsize=self._kich_thuoc)
        cac_mau = ["#1a365d", "#2f855a", "#dd6b20", "#9b2c2c", "#6b46c1", "#2b6cb0"]
        for chi_so, ten_venue in enumerate(cot_venue):
            gia = bang_cheo[ten_venue].to_numpy(dtype=float)
            hop_le = ~np.isnan(gia)
            if not hop_le.any():
                continue
            ax.plot(
                thap_ky[hop_le],
                gia[hop_le],
                marker="o",
                linewidth=2.0,
                color=cac_mau[chi_so % len(cac_mau)],
                label=ten_venue,
            )

        ax.set_xticks(thap_ky)
        ax.set_xticklabels([f"{nam}s" for nam in thap_ky])
        ax.set_ylim(bottom=0)
        ax.set_xlabel("Thập kỷ")
        ax.set_ylabel(f"Giá trung vị ({self._tien_te})")
        ax.set_title(
            "Biến động giá trung vị theo thập kỷ tại từng loại địa điểm chính "
            f"({self._tien_te})"
        )
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend(title="Loại địa điểm (venue)", loc="upper left")
        self._trang_tri_truc(ax)

        return self._luu_hinh(fig, thu_muc / f"h4_gia_theo_thap_ky_tung_venue.{self._dinh_dang}")

    def _ve_phan_bo_gia_theo_venue(
        self, du_lieu: pd.DataFrame, bang_venue: pd.DataFrame, thu_muc: Path
    ) -> Path:
        """Ve bieu do hop nam ngang so sanh phan bo gia giua cac venue chinh."""
        top_venues = (
            bang_venue.sort_values("so_luong", ascending=False)
            .head(8)["venue"]
            .astype(str)
            .tolist()
        )
        top_venues.reverse()
        cac_day = [
            du_lieu.loc[du_lieu["venue"] == v, "price"].to_numpy(dtype=float)
            for v in top_venues
        ]
        fig, ax = plt.subplots(figsize=self._kich_thuoc)
        ax.boxplot(
            cac_day,
            orientation="horizontal",
            tick_labels=top_venues,
            showfliers=False,
            patch_artist=True,
            boxprops={"facecolor": "#bee3f8", "edgecolor": "#2b6cb0"},
            medianprops={"color": "#c53030", "linewidth": 2.0},
            whiskerprops={"color": "#2b6cb0"},
            capprops={"color": "#2b6cb0"},
        )
        chu_giai = [
            Patch(facecolor="#bee3f8", edgecolor="#2b6cb0", label="Khoảng tứ phân vị (Q25–Q75)"),
            Line2D([0], [0], color="#c53030", linewidth=2.0, label="Giá trung vị"),
            Line2D([0], [0], color="#2b6cb0", linewidth=1.5, label="Râu biểu đồ (1,5 × IQR)"),
        ]
        ax.legend(handles=chu_giai, loc="lower right", frameon=True)
        ax.set_xlim(left=0)
        ax.set_xlabel(f"Giá món ăn ({self._tien_te}, ẩn ngoại lai cực đoan khi hiển thị)")
        ax.set_ylabel("Loại địa điểm (venue)")
        ax.set_title(f"Phân bố giá món ăn theo các loại địa điểm chính ({self._tien_te})")
        ax.grid(True, axis="x", linestyle="--", alpha=0.4)
        self._trang_tri_truc(ax)

        return self._luu_hinh(fig, thu_muc / f"h5_phan_bo_gia_theo_venue.{self._dinh_dang}")

    def ve_tat_ca(self, thu_muc_ra: str | Path) -> list[Path]:
        """Ve toan bo 5 bieu do va luu vao thu muc `thu_muc_ra`.

        Tham so:
            thu_muc_ra: duong dan thu muc xuat cac tep hinh PNG.

        Tra ve:
            Danh sach `Path` toi cac tep hinh da tao.

        Ngoai le:
            LoiDuAnError: khi du lieu khong hop le de phan tich.
            OSError: khi khong ghi duoc tep hinh.
        """
        dich = Path(thu_muc_ra)
        dich.mkdir(parents=True, exist_ok=True)
        du_lieu = self._phan_tich.du_lieu_muc_tieu()
        bang_thap_ky = self._phan_tich.bang_theo_thap_ky(du_lieu)
        bang_venue = self._phan_tich.bang_theo_venue(du_lieu)
        bang_mon = self._phan_tich.bang_top_mon(du_lieu)
        bang_cheo = self._phan_tich.bang_cheo_thap_ky_venue(du_lieu)

        return [
            self._ve_gia_theo_thap_ky(bang_thap_ky, dich),
            self._ve_gia_theo_venue(bang_venue, dich),
            self._ve_top_mon_pho_bien(bang_mon, dich),
            self._ve_gia_theo_thap_ky_tung_venue(bang_cheo, bang_venue, dich),
            self._ve_phan_bo_gia_theo_venue(du_lieu, bang_venue, dich),
        ]

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta BoVeBieuDo voi dpi va kich thuoc mac dinh.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien doi tuong `BoVeBieuDo`.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return (
            f"BoVeBieuDo(dpi={self._dpi}, kich_thuoc={self._kich_thuoc}, "
            f"dinh_dang='{self._dinh_dang}')"
        )


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do ket qua tu bang da lam sach va luu vao `thu_muc_ra`.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: duong dan thu muc luu cac tep PNG.

    Tra ve:
        Danh sach duong dan `Path` cua cac tep bieu do da xuat.

    Ngoai le:
        BangRongError: khi `df` rong.
        ThieuCotError: khi `df` thieu cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        LoiDuAnError: khi khong co du lieu thoa dieu kien loc.
    """
    bo_phan_tich = BoPhanTich(df)
    return BoVeBieuDo(bo_phan_tich).ve_tat_ca(thu_muc_ra)
