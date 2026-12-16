"""Tu dong tai va giai nen bo du lieu NYPL vao data/raw/ khi chua co san."""

from __future__ import annotations

import logging
import shutil
import tarfile
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Iterable

from .lop_co_so import LoiNapDuLieuError

logger = logging.getLogger(__name__)

URL_NYPL_MAC_DINH: str = (
    "https://s3.amazonaws.com/menusdata.nypl.org/gzips/2021_08_01_07_01_17_data.tgz"
)


class BoTaiDuLieu:
    """Tu dong tai va giai nen bo du lieu NYPL vao data/raw/ neu chua co san.

    Tham so:
        thu_muc_raw: duong dan thu muc luu cac tep CSV tho.
        ten_tep_can_co: danh sach ten tep CSV bat buoc phai co trong `thu_muc_raw`.
        url_nguon: duong dan URL tep nen .tgz chua du lieu NYPL.

    Tra ve:
        Doi tuong BoTaiDuLieu san sang goi `dam_bao_du_lieu()`.

    Ngoai le:
        LoiNapDuLieuError: khi URL rong.
    """

    def __init__(
        self,
        thu_muc_raw: str | Path,
        ten_tep_can_co: Iterable[str],
        url_nguon: str = URL_NYPL_MAC_DINH,
    ) -> None:
        """Khoi tao bo tai du lieu voi thu muc dich va URL nguon.

        Tham so:
            thu_muc_raw: duong dan thu muc chua du lieu tho.
            ten_tep_can_co: danh sach ten tep CSV can kiem tra/giai nen.
            url_nguon: URL tep nen .tgz (mac dinh URL kho luu tru NYPL).

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiNapDuLieuError: khi `url_nguon` rong.
        """
        url_sach = url_nguon.strip()
        if not url_sach:
            raise LoiNapDuLieuError("URL tai du lieu khong duoc rong.", tep=thu_muc_raw)
        self._thu_muc_raw: Path = Path(thu_muc_raw)
        self._ten_tep: tuple[str, ...] = tuple(ten_tep_can_co)
        self._url_nguon: str = url_sach

    @property
    def cac_tep_thieu(self) -> list[str]:
        """Tra ve danh sach ten tep chua ton tai hoac rong trong `thu_muc_raw`.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Danh sach ten tep con thieu.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        thieu: list[str] = []
        for ten in self._ten_tep:
            tep = self._thu_muc_raw / ten
            if not tep.is_file() or tep.stat().st_size == 0:
                thieu.append(ten)
        return thieu

    def dam_bao_du_lieu(self) -> bool:
        """Kiem tra bo dem trong `thu_muc_raw`; neu thieu thi tai va giai nen tu URL.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            True neu da thuc hien tai du lieu moi, False neu da co san trong bo dem.

        Ngoai le:
            LoiNapDuLieuError: khi tai tep, giai nen that bai hoac van thieu tep CSV.
        """
        thieu = self.cac_tep_thieu
        if not thieu:
            logger.info("Du lieu tho da co san trong '%s', bo qua buoc tai.", self._thu_muc_raw)
            return False

        self._thu_muc_raw.mkdir(parents=True, exist_ok=True)
        logger.info(
            "Thieu %d tep trong '%s' (%s). Dang tai tu %s ...",
            len(thieu),
            self._thu_muc_raw,
            ", ".join(thieu),
            self._url_nguon,
        )
        tep_can_lay = set(self._ten_tep)
        try:
            with tempfile.TemporaryDirectory() as thu_muc_tam:
                tep_nen = Path(thu_muc_tam) / "nypl_data.tgz"
                yeu_cau = urllib.request.Request(
                    self._url_nguon,
                    headers={"User-Agent": "MTH10605-NYPL-Downloader/1.0"},
                )
                with urllib.request.urlopen(yeu_cau, timeout=300) as phan_hoi:
                    with tep_nen.open("wb") as dich:
                        shutil.copyfileobj(phan_hoi, dich, length=1024 * 1024)

                with tarfile.open(tep_nen, "r:gz") as kho_nen:
                    for thanh_vien in kho_nen.getmembers():
                        if not thanh_vien.isfile():
                            continue
                        ten_goc = Path(thanh_vien.name).name
                        if ten_goc not in tep_can_lay:
                            continue
                        nguon = kho_nen.extractfile(thanh_vien)
                        if nguon is None:
                            continue
                        with nguon, (self._thu_muc_raw / ten_goc).open("wb") as dich:
                            shutil.copyfileobj(nguon, dich, length=1024 * 1024)
        except (urllib.error.URLError, TimeoutError, tarfile.TarError, OSError) as loi:
            raise LoiNapDuLieuError(
                f"Khong the tai hoac giai nen bo du lieu tu '{self._url_nguon}': {loi}",
                tep=self._thu_muc_raw,
            ) from loi

        con_thieu = self.cac_tep_thieu
        if con_thieu:
            raise LoiNapDuLieuError(
                f"Sau khi giai nen van thieu tep CSV bat buoc: {', '.join(con_thieu)}.",
                tep=self._thu_muc_raw,
            )
        logger.info(
            "Da tai va giai nen xong %d tep CSV vao '%s'.",
            len(self._ten_tep),
            self._thu_muc_raw,
        )
        return True

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta BoTaiDuLieu.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien doi tuong `BoTaiDuLieu`.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return (
            f"BoTaiDuLieu(thu_muc_raw='{self._thu_muc_raw.as_posix()}', "
            f"so_tep={len(self._ten_tep)})"
        )

