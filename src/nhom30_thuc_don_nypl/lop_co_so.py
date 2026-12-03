"""Lop truu tuong va he thong ngoai le dung chung cho goi nhom30_thuc_don_nypl."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable

import pandas as pd


class LoiDuAnError(Exception):
    """Ngoai le goc cho moi loi nghiep vu trong chuong trinh.

    Tham so:
        thong_diep: mo ta ngan gon nguyen nhan loi.
        tep: ten hoac duong dan tep lien quan den loi (neu co).
        cot: ten cot du lieu lien quan den loi (neu co).

    Tra ve:
        Khong tra ve gia tri (khoi tao doi tuong ngoai le).

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """

    def __init__(
        self,
        thong_diep: str,
        tep: str | Path | None = None,
        cot: str | None = None,
    ) -> None:
        """Khoi tao ngoai le kem ngu canh tep va cot.

        Tham so:
            thong_diep: mo ta ngan gon nguyen nhan loi.
            tep: ten hoac duong dan tep lien quan den loi (neu co).
            cot: ten cot du lieu lien quan den loi (neu co).

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        self.thong_diep: str = thong_diep
        self.tep: str | None = str(tep) if tep is not None else None
        self.cot: str | None = cot
        chi_tiet: list[str] = []
        if self.tep:
            chi_tiet.append(f"tep='{self.tep}'")
        if self.cot:
            chi_tiet.append(f"cot='{self.cot}'")
        noi_dung = f"{thong_diep} ({', '.join(chi_tiet)})" if chi_tiet else thong_diep
        super().__init__(noi_dung)


class LoiCauHinhError(LoiDuAnError):
    """Ngoai le khi tep cau hinh thieu, sai cu phap YAML hoac thieu khoa bat buoc.

    Tham so:
        thong_diep: mo ta loi cau hinh.
        tep: duong dan tep cau hinh (neu co).
        cot: ten khoa cau hinh bi loi (neu co).

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class LoiNapDuLieuError(LoiDuAnError):
    """Ngoai le khi khong tim thay tep nguon hoac doc tep du lieu that bai.

    Tham so:
        thong_diep: mo ta loi nap du lieu.
        tep: duong dan tep nguon bi loi (neu co).
        cot: ten cot lien quan (neu co).

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class BangRongError(LoiDuAnError):
    """Ngoai le khi bang du lieu dau vao khong co dong nao.

    Tham so:
        thong_diep: mo ta loi bang rong.
        tep: duong dan tep nguon (neu co).
        cot: ten cot lien quan (neu co).

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class ThieuCotError(LoiDuAnError):
    """Ngoai le khi bang du lieu thieu mot hoac nhieu cot bat buoc.

    Tham so:
        thong_diep: mo ta loi thieu cot.
        tep: duong dan tep nguon (neu co).
        cot: danh sach hoac ten cot bi thieu (neu co).

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class CotToanThieuError(LoiDuAnError):
    """Ngoai le khi mot cot bat buoc chi chua toan gia tri thieu (NaN/None).

    Tham so:
        thong_diep: mo ta loi cot toan gia tri thieu.
        tep: duong dan tep nguon (neu co).
        cot: ten cot toan gia tri thieu (neu co).

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class NguonDuLieu(ABC):
    """Lop truu tuong dinh nghia giao dien chung cho cac nguon du lieu dau vao.

    Tham so:
        duong_dan: duong dan tuong doi toi tep du lieu nguon.
        cot_bat_buoc: danh sach ten cot bat buoc phai co trong bang.
        ma_hoa: bang ma ky tu khi doc tep, mac dinh 'utf-8'.

    Tra ve:
        Khong tra ve gia tri (lop truu tuong khong khoi tao truc tiep).

    Ngoai le:
        LoiNapDuLieuError: khi duong dan rong.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        cot_bat_buoc: Iterable[str] | None = None,
        ma_hoa: str = "utf-8",
    ) -> None:
        """Khoi tao thong tin chung cua mot nguon du lieu.

        Tham so:
            duong_dan: duong dan toi tep du lieu nguon.
            cot_bat_buoc: danh sach ten cot bat buoc phai co trong bang.
            ma_hoa: bang ma ky tu khi doc tep, mac dinh 'utf-8'.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiNapDuLieuError: khi duong dan rong.
        """
        duong_dan_str = str(duong_dan).strip()
        if not duong_dan_str:
            raise LoiNapDuLieuError("Duong dan nguon du lieu khong duoc rong.")
        self._duong_dan: Path = Path(duong_dan_str)
        self._cot_bat_buoc: tuple[str, ...] = tuple(cot_bat_buoc) if cot_bat_buoc else ()
        self._ma_hoa: str = ma_hoa

    @property
    def duong_dan(self) -> Path:
        """Tra ve duong dan tep du lieu nguon.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong Path tro toi tep du lieu nguon.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._duong_dan

    @property
    def ten_nguon(self) -> str:
        """Tra ve ten tep nguon dung de ghi nhat ky va bao loi.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi ten tep cua nguon du lieu.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._duong_dan.name

    @property
    def cot_bat_buoc(self) -> tuple[str, ...]:
        """Tra ve bo ten cot bat buoc cua nguon du lieu.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tuple cac ten cot bat buoc.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._cot_bat_buoc

    @property
    def ma_hoa(self) -> str:
        """Tra ve bang ma ky tu dung de doc tep nguon.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Ten bang ma ky tu (mac dinh 'utf-8').

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._ma_hoa

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc du lieu tu nguon va tra ve bang pandas DataFrame.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bang du lieu da doc va kiem tra co ban.

        Ngoai le:
            LoiNapDuLieuError: khi tep khong ton tai hoac khong doc duoc.
            BangRongError: khi bang du lieu doc len bi rong.
            ThieuCotError: khi bang thieu cot bat buoc.
        """

    def kiem_tra_hop_le(self, df: pd.DataFrame) -> None:
        """Kiem tra bang khong rong va co du cac cot bat buoc.

        Tham so:
            df: bang du lieu vua doc tu nguon.

        Tra ve:
            Khong tra ve gia tri neu du lieu hop le.

        Ngoai le:
            BangRongError: khi bang co 0 dong.
            ThieuCotError: khi thieu mot hoac nhieu cot trong `cot_bat_buoc`.
        """
        if df.empty:
            raise BangRongError("Bang du lieu rong, khong co dong nao.", tep=self._duong_dan)
        thieu = [cot for cot in self._cot_bat_buoc if cot not in df.columns]
        if thieu:
            raise ThieuCotError(
                "Bang du lieu thieu cot bat buoc.",
                tep=self._duong_dan,
                cot=", ".join(thieu),
            )

    @staticmethod
    def kiem_tra_cot_toan_thieu(
        df: pd.DataFrame,
        danh_sach_cot: Iterable[str],
        tep: str | Path | None = None,
    ) -> None:
        """Kiem tra khong co cot bat buoc nao chua toan gia tri thieu.

        Tham so:
            df: bang du lieu can kiem tra.
            danh_sach_cot: danh sach ten cot khong duoc phep toan gia tri thieu.
            tep: duong dan tep nguon de gan vao thong bao loi (neu co).

        Tra ve:
            Khong tra ve gia tri neu tat ca cac cot deu co it nhat mot gia tri.

        Ngoai le:
            ThieuCotError: khi mot cot trong `danh_sach_cot` khong ton tai trong `df`.
            CotToanThieuError: khi mot cot chi chua toan NaN/None.
        """
        for cot in danh_sach_cot:
            if cot not in df.columns:
                raise ThieuCotError(
                    "Khong tim thay cot can kiem tra gia tri thieu.",
                    tep=tep,
                    cot=cot,
                )
            if df[cot].isna().all():
                raise CotToanThieuError(
                    "Cot du lieu chi chua toan gia tri thieu.",
                    tep=tep,
                    cot=cot,
                )

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien doi tuong phuc vu ghi nhat ky va go loi.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi mo ta ten lop, duong dan va so cot bat buoc.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return (
            f"{self.__class__.__name__}("
            f"duong_dan='{self._duong_dan.as_posix()}', "
            f"so_cot_bat_buoc={len(self._cot_bat_buoc)})"
        )

    def __eq__(self, other: object) -> bool:
        """So sanh hai nguon du lieu cung lop va cung duong dan.

        Tham so:
            other: doi tuong can so sanh.

        Tra ve:
            True neu cung lop va cung duong dan tep, nguoc lai False.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if type(self) is not type(other):
            return False
        assert isinstance(other, NguonDuLieu)
        return self._duong_dan == other._duong_dan
