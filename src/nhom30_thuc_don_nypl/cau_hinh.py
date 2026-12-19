"""Doc, kiem tra va cung cap gia tri tu tep cau_hinh.yaml."""

from __future__ import annotations

import math
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

import yaml

from .lop_co_so import LoiCauHinhError

NHOM_BAT_BUOC: tuple[str, ...] = (
    "du_an",
    "duong_dan",
    "nap_du_lieu",
    "lam_sach",
    "phan_tich",
    "bieu_do",
)
TEP_RAW_BAT_BUOC: tuple[str, ...] = ("menu", "menu_page", "dish", "menu_item")
DUONG_DAN_DON: tuple[str, ...] = (
    "thu_muc_raw",
    "du_lieu_trung_gian",
    "du_lieu_sach",
    "thu_muc_hinh",
    "thu_muc_bang",
    "tep_tom_tat",
    "tep_nhat_ky",
)
KIEU_GHEP_HOP_LE: frozenset[str] = frozenset({"inner", "left"})
DPI_TOI_THIEU: int = 150
TEP_BANG_PHAN_TICH_BAT_BUOC: tuple[str, ...] = (
    "theo_thap_ky",
    "theo_venue",
    "top_mon",
    "thap_ky_venue",
)


class CauHinh:
    """Giu noi dung cau_hinh.yaml da kiem tra va tra gia tri cho cac giai doan.

    Tham so:
        du_lieu: tu dien da doc tu YAML.
        tep: duong dan tep YAML nguon, chi dung de ghi vao thong bao loi.

    Tra ve:
        Doi tuong CauHinh da kiem tra hop le.

    Ngoai le:
        LoiCauHinhError: khi thieu nhom khoa, sai kieu, duong dan tuyet doi hoac
            gia tri ngoai mien cho phep.
    """

    def __init__(self, du_lieu: dict[str, Any], tep: str | Path | None = None) -> None:
        """Luu cau hinh roi kiem tra toan bo nhom khoa va gia tri.

        Tham so:
            du_lieu: tu dien cau hinh da doc tu tep YAML.
            tep: duong dan tep YAML nguon dung de ghi vao thong bao loi (neu co).

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiCauHinhError: khi thieu nhom khoa, sai kieu, duong dan tuyet doi
                hoac gia tri nam ngoai mien cho phep.
        """
        self._du_lieu: dict[str, Any] = du_lieu
        self._tep: str | None = str(tep) if tep is not None else None
        self._kiem_tra_nhom()
        self._kiem_tra_duong_dan()
        self._kiem_tra_nap_du_lieu()
        self._kiem_tra_so()
        self._kiem_tra_phan_tich()

    @classmethod
    def tu_tep(cls, duong_dan: str | Path = "cau_hinh.yaml") -> CauHinh:
        """Doc tep YAML va tao doi tuong CauHinh.

        Tham so:
            duong_dan: duong dan toi tep YAML; duoc phep la duong dan tuyet doi
                de caller chi dinh tep (vi du tep trong thu muc tam khi kiem thu).

        Tra ve:
            Doi tuong CauHinh da kiem tra hop le.

        Ngoai le:
            LoiCauHinhError: khi tep khong ton tai, khong doc duoc, sai cu phap YAML
                hoac noi dung goc khong phai tu dien.
        """
        tep = Path(duong_dan)
        if not tep.is_file():
            raise LoiCauHinhError("Khong tim thay tep cau hinh.", tep=tep)
        try:
            with tep.open(encoding="utf-8") as f:
                du_lieu = yaml.safe_load(f)
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as loi:
            raise LoiCauHinhError(f"Khong doc duoc tep cau hinh: {loi}", tep=tep) from loi
        if not isinstance(du_lieu, dict):
            raise LoiCauHinhError("Noi dung goc cua tep cau hinh phai la tu dien.", tep=tep)
        return cls(du_lieu, tep=tep)

    @staticmethod
    def kiem_tra_duong_dan_tuong_doi(
        gia_tri: object, khoa: str, tep: str | Path | None = None
    ) -> None:
        """Kiem tra mot gia tri la chuoi duong dan khong rong va tuong doi.

        Tham so:
            gia_tri: gia tri can kiem tra.
            khoa: ten khoa cau hinh, dung de bao loi.
            tep: duong dan tep YAML de gan vao thong bao loi (neu co).

        Tra ve:
            Khong tra ve gia tri neu hop le.

        Ngoai le:
            LoiCauHinhError: khi gia tri khong phai chuoi, rong, co o dia (D:Menu.csv)
                hoac bat dau tu goc (\\Menu.csv, /home/...).
        """
        if not isinstance(gia_tri, str) or not gia_tri.strip():
            raise LoiCauHinhError("Duong dan phai la chuoi khong rong.", tep=tep, cot=khoa)
        for kieu in (PureWindowsPath, PurePosixPath):
            duong = kieu(gia_tri)
            if duong.drive or duong.root:
                raise LoiCauHinhError(
                    f"Duong dan phai la duong dan tuong doi, nhan '{gia_tri}'.",
                    tep=tep,
                    cot=khoa,
                )

    def lay(self, *khoa: str) -> Any:
        """Tra ve gia tri o cuoi chuoi khoa long nhau.

        Tham so:
            khoa: cac khoa di tu nhom ngoai vao trong, vi du ("bieu_do", "dpi").

        Tra ve:
            Gia tri tai khoa do (kieu bat ky theo YAML).

        Ngoai le:
            LoiCauHinhError: khi thieu khoa hoac gap gia tri khong phai tu dien
                giua duong di; thong bao kem ten khoa day du.
        """
        hien_tai: Any = self._du_lieu
        for ten in khoa:
            if not isinstance(hien_tai, dict) or ten not in hien_tai:
                raise LoiCauHinhError(
                    "Thieu khoa cau hinh hoac gia tri trung gian khong phai tu dien.",
                    tep=self._tep,
                    cot=".".join(khoa),
                )
            hien_tai = hien_tai[ten]
        return hien_tai

    @property
    def seed(self) -> int:
        """Tra ve gia tri seed cho moi buoc co yeu to ngau nhien.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen `seed` tu `du_an.seed`.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `du_an.seed`.
        """
        return self.lay("du_an", "seed")

    @property
    def thu_muc_raw(self) -> Path:
        """Tra ve thu muc chua du lieu tho (chi doc).

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong `Path` tro toi thu muc du lieu tho.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `duong_dan.thu_muc_raw`.
        """
        return Path(self.lay("duong_dan", "thu_muc_raw"))

    @property
    def tep_raw(self) -> dict[str, str]:
        """Tra ve tu dien ten nguon -> ten tep CSV trong thu muc raw.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien `dict[str, str]` anh xa ten nguon sang ten tep CSV.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `duong_dan.tep_raw`.
        """
        return dict(self.lay("duong_dan", "tep_raw"))

    @property
    def kieu_ghep(self) -> str:
        """Tra ve kieu ghep bang ('inner' hoac 'left') khi hop nhat 4 nguon.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi `'inner'` hoac `'left'`.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `nap_du_lieu.kieu_ghep`.
        """
        return self.lay("nap_du_lieu", "kieu_ghep")

    @property
    def ma_hoa_nap(self) -> str:
        """Tra ve bang ma ky tu dung khi doc cac tep CSV nguon.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi ten bang ma ky tu (vi du `'utf-8'`).

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `nap_du_lieu.ma_hoa`.
        """
        return self.lay("nap_du_lieu", "ma_hoa")

    @property
    def cot_bo_qua(self) -> tuple[str, ...]:
        """Tra ve danh sach cot bi loai bo khi doc du lieu tho.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tuple ten cac cot can bo qua khi nap du lieu.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `nap_du_lieu.cot_bo_qua`.
        """
        return tuple(self.lay("nap_du_lieu", "cot_bo_qua"))

    @property
    def cot_bat_buoc_nap(self) -> dict[str, tuple[str, ...]]:
        """Tra ve tu dien ten nguon -> tuple ten cot bat buoc khi nap.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien `dict[str, tuple[str, ...]]` cua 4 nguon CSV.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `nap_du_lieu.cot_bat_buoc`.
        """
        cot_raw = self.lay("nap_du_lieu", "cot_bat_buoc")
        return {nguon: tuple(cot_raw[nguon]) for nguon in TEP_RAW_BAT_BUOC}

    @property
    def nam_hop_le(self) -> tuple[int, int]:
        """Tra ve (nam_nho_nhat, nam_lon_nhat) cua ngay thuc don hop le.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tuple hai so nguyen `(min, max)` cua khoang nam hop le.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `lam_sach.nam_hop_le.min` hoac `max`.
        """
        return self.lay("lam_sach", "nam_hop_le", "min"), self.lay("lam_sach", "nam_hop_le", "max")

    @property
    def dpi(self) -> int:
        """Tra ve do phan giai (dpi) khi xuat bieu do PNG.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen do phan giai `dpi`.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa `bieu_do.dpi`.
        """
        return self.lay("bieu_do", "dpi")

    def _kiem_tra_nhom(self) -> None:
        """Kiem tra du 6 nhom khoa ngoai cung va moi nhom la tu dien.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiCauHinhError: khi thieu nhom bat buoc hoac gia tri khong phai dict.
        """
        for nhom in NHOM_BAT_BUOC:
            if not isinstance(self.lay(nhom), dict):
                raise LoiCauHinhError("Nhom cau hinh phai la tu dien.", tep=self._tep, cot=nhom)

    def _kiem_tra_duong_dan(self) -> None:
        """Kiem tra moi duong dan va ca 4 ten tep trong tep_raw la tuong doi.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiCauHinhError: khi thieu khoa duong dan, `tep_raw` sai kieu hoac
                duong dan la tuyet doi/rong.
        """
        for khoa in DUONG_DAN_DON:
            self.kiem_tra_duong_dan_tuong_doi(
                self.lay("duong_dan", khoa), f"duong_dan.{khoa}", self._tep
            )
        tep_raw = self.lay("duong_dan", "tep_raw")
        if not isinstance(tep_raw, dict):
            raise LoiCauHinhError(
                "tep_raw phai la tu dien.", tep=self._tep, cot="duong_dan.tep_raw"
            )
        for nguon in TEP_RAW_BAT_BUOC:
            self.kiem_tra_duong_dan_tuong_doi(
                self.lay("duong_dan", "tep_raw", nguon), f"duong_dan.tep_raw.{nguon}", self._tep
            )

    def _kiem_tra_nap_du_lieu(self) -> None:
        """Kiem tra ma_hoa, cot_bo_qua va cot_bat_buoc cua 4 nguon CSV.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiCauHinhError: khi `ma_hoa`, `cot_bo_qua` hoac `cot_bat_buoc`
                thieu hoac sai kieu/rong.
        """
        ma_hoa = self.lay("nap_du_lieu", "ma_hoa")
        if not isinstance(ma_hoa, str) or not ma_hoa.strip():
            raise LoiCauHinhError(
                "ma_hoa phai la chuoi khong rong.", tep=self._tep, cot="nap_du_lieu.ma_hoa"
            )
        cot_bo_qua = self.lay("nap_du_lieu", "cot_bo_qua")
        if not isinstance(cot_bo_qua, list) or not all(
            isinstance(c, str) and c.strip() for c in cot_bo_qua
        ):
            raise LoiCauHinhError(
                "cot_bo_qua phai la danh sach chuoi khong rong.",
                tep=self._tep,
                cot="nap_du_lieu.cot_bo_qua",
            )
        cot_bat_buoc = self.lay("nap_du_lieu", "cot_bat_buoc")
        if not isinstance(cot_bat_buoc, dict):
            raise LoiCauHinhError(
                "cot_bat_buoc phai la tu dien.", tep=self._tep, cot="nap_du_lieu.cot_bat_buoc"
            )
        for nguon in TEP_RAW_BAT_BUOC:
            ds_cot = self.lay("nap_du_lieu", "cot_bat_buoc", nguon)
            if (
                not isinstance(ds_cot, list)
                or not ds_cot
                or not all(isinstance(c, str) and c.strip() for c in ds_cot)
            ):
                raise LoiCauHinhError(
                    "Danh sach cot bat buoc phai khong rong va chua chuoi hop le.",
                    tep=self._tep,
                    cot=f"nap_du_lieu.cot_bat_buoc.{nguon}",
                )

    def _kiem_tra_so(self) -> None:
        """Kiem tra kieu so nguyen (loai bool), thu tu moc nam, dpi va kieu ghep.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiCauHinhError: khi gia tri khong phai int, moc nam nguoc, `dpi`
                nho hon muc toi thieu hoac `kieu_ghep` khong hop le.
        """
        khoa_so = (
            ("du_an", "seed"),
            ("lam_sach", "nam_hop_le", "min"),
            ("lam_sach", "nam_hop_le", "max"),
            ("phan_tich", "nam_bat_dau"),
            ("phan_tich", "nam_ket_thuc"),
            ("bieu_do", "dpi"),
        )
        for khoa in khoa_so:
            gia_tri = self.lay(*khoa)
            if isinstance(gia_tri, bool) or not isinstance(gia_tri, int):
                raise LoiCauHinhError(
                    "Gia tri phai la so nguyen.", tep=self._tep, cot=".".join(khoa)
                )
        nho, lon = self.nam_hop_le
        if nho > lon:
            raise LoiCauHinhError("nam_hop_le.min lon hon max.", tep=self._tep, cot="lam_sach")
        if self.lay("phan_tich", "nam_bat_dau") > self.lay("phan_tich", "nam_ket_thuc"):
            raise LoiCauHinhError(
                "nam_bat_dau lon hon nam_ket_thuc.", tep=self._tep, cot="phan_tich"
            )
        if self.dpi < DPI_TOI_THIEU:
            raise LoiCauHinhError(
                f"dpi phai tu {DPI_TOI_THIEU} tro len.", tep=self._tep, cot="bieu_do.dpi"
            )
        if self.kieu_ghep not in KIEU_GHEP_HOP_LE:
            raise LoiCauHinhError(
                "kieu_ghep chi nhan 'inner' hoac 'left'.",
                tep=self._tep,
                cot="nap_du_lieu.kieu_ghep",
            )

    def _kiem_tra_phan_tich(self) -> None:
        """Kiem tra cac tham so nghiep vu tuy chon va bat buoc trong muc phan_tich.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiCauHinhError: khi cac tham so phan_tich sai kieu, am, khong huu han,
                thieu hoac trung ten tep bang CSV.
        """
        pt = self.lay("phan_tich")
        if "tien_te_muc_tieu" in pt:
            tien_te = pt["tien_te_muc_tieu"]
            if not isinstance(tien_te, str) or not tien_te.strip():
                raise LoiCauHinhError(
                    "tien_te_muc_tieu phai la chuoi khong rong.",
                    tep=self._tep,
                    cot="phan_tich.tien_te_muc_tieu",
                )
        for khoa in ("top_n_mon_pho_bien", "so_luong_toi_thieu_moi_nhom"):
            if khoa in pt:
                gt = pt[khoa]
                if isinstance(gt, bool) or not isinstance(gt, int) or gt <= 0:
                    raise LoiCauHinhError(
                        f"{khoa} phai la so nguyen duong (> 0).",
                        tep=self._tep,
                        cot=f"phan_tich.{khoa}",
                    )
        if "gia_toi_thieu" in pt:
            gia_min = pt["gia_toi_thieu"]
            if (
                isinstance(gia_min, bool)
                or not isinstance(gia_min, (int, float))
                or not math.isfinite(float(gia_min))
                or float(gia_min) < 0
            ):
                raise LoiCauHinhError(
                    "gia_toi_thieu phai la so huu han khong am.",
                    tep=self._tep,
                    cot="phan_tich.gia_toi_thieu",
                )
        if "cot_bat_buoc" in pt:
            ds_cot = pt["cot_bat_buoc"]
            if (
                not isinstance(ds_cot, list)
                or not ds_cot
                or not all(isinstance(c, str) and c.strip() for c in ds_cot)
                or len(set(ds_cot)) != len(ds_cot)
            ):
                raise LoiCauHinhError(
                    "cot_bat_buoc phai la danh sach chuoi khong rong va khong trung.",
                    tep=self._tep,
                    cot="phan_tich.cot_bat_buoc",
                )
        if "tep_bang" in pt:
            tep_bang = pt["tep_bang"]
            if not isinstance(tep_bang, dict):
                raise LoiCauHinhError(
                    "tep_bang phai la tu dien.", tep=self._tep, cot="phan_tich.tep_bang"
                )
            ten_da_thay: set[str] = set()
            for khoa in TEP_BANG_PHAN_TICH_BAT_BUOC:
                if khoa not in tep_bang:
                    raise LoiCauHinhError(
                        "Thieu khoa cau hinh trong tep_bang.",
                        tep=self._tep,
                        cot=f"phan_tich.tep_bang.{khoa}",
                    )
                ten_tep = tep_bang[khoa]
                self.kiem_tra_duong_dan_tuong_doi(
                    ten_tep, f"phan_tich.tep_bang.{khoa}", self._tep
                )
                p = Path(ten_tep)
                if ".." in p.parts or p.suffix.lower() != ".csv":
                    raise LoiCauHinhError(
                        "Ten tep bang phai la tep .csv nam trong thu muc bang dau ra.",
                        tep=self._tep,
                        cot=f"phan_tich.tep_bang.{khoa}",
                    )
                chuan = ten_tep.casefold()
                if chuan in ten_da_thay:
                    raise LoiCauHinhError(
                        "Ten tep bang dau ra khong duoc trung nhau.",
                        tep=self._tep,
                        cot=f"phan_tich.tep_bang.{khoa}",
                    )
                ten_da_thay.add(chuan)

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta tep nguon, seed va cac nhom khoa da nap.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien doi tuong `CauHinh`.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return f"CauHinh(tep={self._tep!r}, seed={self.seed}, nhom={sorted(self._du_lieu)})"

    def __eq__(self, other: object) -> bool:
        """So sanh hai cau hinh theo noi dung tu dien.

        Tham so:
            other: doi tuong can so sanh voi `CauHinh` hien tai.

        Tra ve:
            `True` neu cung la `CauHinh` va trung noi dung, `False` neu khac,
            hoac `NotImplemented` neu khac kieu.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if not isinstance(other, CauHinh):
            return NotImplemented
        return self._du_lieu == other._du_lieu
