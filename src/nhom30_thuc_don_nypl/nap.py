"""Doc 4 tep CSV NYPL va hop nhat thanh mot bang DataFrame theo hop dong du lieu."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    BangRongError,
    LoiNapDuLieuError,
    NguonDuLieu,
)

logger = logging.getLogger(__name__)

COT_TUY_CHON_MAC_DINH: dict[str, tuple[str, ...]] = {
    "menu": ("event", "place", "sponsor"),
    "menu_page": ("page_number",),
    "dish": ("first_appeared", "last_appeared", "menus_appeared", "times_appeared"),
    "menu_item": ("created_at", "updated_at"),
}


def _chuyen_so_nguyen_nullable(
    chuoi: pd.Series,
    tep: Path,
    cot: str,
    cho_phep_thieu: bool,
) -> pd.Series:
    """Ep mot cot ve kieu Int64, bao LoiNapDuLieuError neu co gia tri khong hop le."""
    so = pd.to_numeric(chuoi, errors="coerce")
    khong_phai_so = chuoi.notna() & so.isna()
    co_phan_thap_phan = so.notna() & (so % 1 != 0)
    if bool((khong_phai_so | co_phan_thap_phan).any()):
        raise LoiNapDuLieuError("Cot khoa khong phai so nguyen hop le.", tep=tep, cot=cot)
    if not cho_phep_thieu and bool(so.isna().any()):
        raise LoiNapDuLieuError("Cot khoa chinh khong duoc chua gia tri thieu.", tep=tep, cot=cot)
    return so.astype("Int64")


def _chuyen_khoa_chinh(chuoi: pd.Series, tep: Path, cot: str) -> pd.Series:
    """Ep kieu khoa chinh va kiem tra tinh duy nhat."""
    khoa = _chuyen_so_nguyen_nullable(chuoi, tep=tep, cot=cot, cho_phep_thieu=False)
    if bool(khoa.duplicated().any()):
        raise LoiNapDuLieuError("Cot khoa chinh chua gia tri trung lap.", tep=tep, cot=cot)
    return khoa


def _doc_csv_an_toan(
    duong_dan: Path,
    ma_hoa: str,
    kieu_cot: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Doc tep CSV, chuyen loi tep/cu phap thanh ngoai le nghiep vu cua du an."""
    if not duong_dan.is_file():
        raise LoiNapDuLieuError("Khong tim thay tep du lieu nguon.", tep=duong_dan)
    try:
        return pd.read_csv(duong_dan, encoding=ma_hoa, dtype=kieu_cot, low_memory=False)
    except pd.errors.EmptyDataError as loi:
        raise BangRongError("Tep CSV rong, khong co du lieu.", tep=duong_dan) from loi
    except (OSError, UnicodeDecodeError, pd.errors.ParserError) as loi:
        raise LoiNapDuLieuError(f"Khong doc duoc tep CSV: {loi}", tep=duong_dan) from loi


class NguonCsvDanhMuc(NguonDuLieu):
    """Doc bang danh muc CSV (Menu, MenuPage, Dish) va kiem tra khoa chinh duy nhat.

    Tham so:
        duong_dan: duong dan toi tep CSV danh muc.
        cot_bat_buoc: danh sach cot bat buoc phai co trong tep.
        cot_tuy_chon: danh sach cot giu them neu ton tai trong tep.
        cot_bo_qua: danh sach cot loai bo ngay sau khi doc.
        doi_ten: anh xa ten cot goc -> ten cot chuan sau khi doc.
        cot_khoa_chinh: ten cot khoa chinh (mac dinh 'id').
        cot_so_nguyen: cac cot khac can ep kieu Int64 neu ton tai.
        ma_hoa: bang ma ky tu khi doc tep.

    Tra ve:
        Doi tuong NguonCsvDanhMuc san sang goi `doc()`.

    Ngoai le:
        LoiNapDuLieuError: khi duong dan rong.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        cot_bat_buoc: Iterable[str],
        cot_tuy_chon: Iterable[str] = (),
        cot_bo_qua: Iterable[str] = (),
        doi_ten: dict[str, str] | None = None,
        cot_khoa_chinh: str = "id",
        cot_so_nguyen: Iterable[str] = (),
        ma_hoa: str = "utf-8",
    ) -> None:
        """Khoi tao bo doc CSV cho bang danh muc.

        Tham so:
            duong_dan: duong dan toi tep CSV danh muc.
            cot_bat_buoc: danh sach cot bat buoc phai co trong tep.
            cot_tuy_chon: danh sach cot giu them neu ton tai trong tep.
            cot_bo_qua: danh sach cot loai bo ngay sau khi doc.
            doi_ten: anh xa ten cot goc sang ten cot chuan sau khi doc.
            cot_khoa_chinh: ten cot khoa chinh (mac dinh 'id').
            cot_so_nguyen: cac cot khac can ep kieu Int64 neu ton tai.
            ma_hoa: bang ma ky tu khi doc tep, mac dinh 'utf-8'.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiNapDuLieuError: khi duong dan rong.
        """
        super().__init__(duong_dan=duong_dan, cot_bat_buoc=cot_bat_buoc, ma_hoa=ma_hoa)
        self._cot_tuy_chon: tuple[str, ...] = tuple(cot_tuy_chon)
        self._cot_bo_qua: tuple[str, ...] = tuple(cot_bo_qua)
        self._doi_ten: dict[str, str] = dict(doi_ten) if doi_ten else {}
        self._cot_khoa_chinh: str = cot_khoa_chinh
        self._cot_so_nguyen: tuple[str, ...] = tuple(cot_so_nguyen)

    def doc(self) -> pd.DataFrame:
        """Doc CSV danh muc, kiem tra khoa chinh duy nhat va doi ten cot chuan.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bang DataFrame danh muc da kiem tra va doi ten cot.

        Ngoai le:
            LoiNapDuLieuError: khi tep khong doc duoc, khoa sai kieu hoac khoa chinh thieu/trung.
            BangRongError: khi bang co 0 dong.
            ThieuCotError: khi thieu cot bat buoc.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        kieu_cot = {
            cot: "string"
            for cot, ten_chuan in self._doi_ten.items()
            if ten_chuan == "menu_date"
        }
        df = _doc_csv_an_toan(self.duong_dan, self.ma_hoa, kieu_cot)
        bo_qua = [c for c in self._cot_bo_qua if c in df.columns and c not in self.cot_bat_buoc]
        if bo_qua:
            df = df.drop(columns=bo_qua)

        self.kiem_tra_hop_le(df)
        self.kiem_tra_cot_toan_thieu(df, self.cot_bat_buoc, tep=self.duong_dan)

        cot_giu = list(self.cot_bat_buoc) + [
            c for c in self._cot_tuy_chon if c in df.columns and c not in self.cot_bat_buoc
        ]
        df = df[cot_giu].copy()

        df[self._cot_khoa_chinh] = _chuyen_khoa_chinh(
            df[self._cot_khoa_chinh],
            tep=self.duong_dan,
            cot=self._cot_khoa_chinh,
        )

        for cot in self._cot_so_nguyen:
            if cot in self.cot_bat_buoc:
                df[cot] = _chuyen_so_nguyen_nullable(
                    df[cot], tep=self.duong_dan, cot=cot, cho_phep_thieu=True
                )
            elif cot in df.columns:
                df[cot] = pd.to_numeric(df[cot], errors="coerce").astype("Int64")

        if self._doi_ten:
            df = df.rename(columns=self._doi_ten)
        return df


class NguonCsvMonTrenTrang(NguonDuLieu):
    """Doc bang MenuItem, giu nguyen cot gia va cho phep thieu dish_id tung dong.

    Tham so:
        duong_dan: duong dan toi tep CSV MenuItem.
        cot_bat_buoc: danh sach cot bat buoc phai co trong tep.
        cot_tuy_chon: danh sach cot giu them neu ton tai trong tep.
        doi_ten: anh xa ten cot goc -> ten cot chuan sau khi doc.
        ma_hoa: bang ma ky tu khi doc tep.

    Tra ve:
        Doi tuong NguonCsvMonTrenTrang san sang goi `doc()`.

    Ngoai le:
        LoiNapDuLieuError: khi duong dan rong.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        cot_bat_buoc: Iterable[str],
        cot_tuy_chon: Iterable[str] = (),
        doi_ten: dict[str, str] | None = None,
        ma_hoa: str = "utf-8",
    ) -> None:
        """Khoi tao bo doc CSV cho bang MenuItem.

        Tham so:
            duong_dan: duong dan toi tep CSV MenuItem.
            cot_bat_buoc: danh sach cot bat buoc phai co trong tep.
            cot_tuy_chon: danh sach cot giu them neu ton tai trong tep.
            doi_ten: anh xa ten cot goc sang ten cot chuan sau khi doc.
            ma_hoa: bang ma ky tu khi doc tep, mac dinh 'utf-8'.

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiNapDuLieuError: khi duong dan rong.
        """
        super().__init__(duong_dan=duong_dan, cot_bat_buoc=cot_bat_buoc, ma_hoa=ma_hoa)
        self._cot_tuy_chon: tuple[str, ...] = tuple(cot_tuy_chon)
        self._doi_ten: dict[str, str] = dict(doi_ten) if doi_ten else {}

    def doc(self) -> pd.DataFrame:
        """Doc CSV MenuItem, giu nguyen price/high_price va ep dish_id sang Int64.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bang DataFrame MenuItem da doi ten cot va chuan hoa kieu khoa.

        Ngoai le:
            LoiNapDuLieuError: khi tep khong doc duoc, khoa sai kieu hoac id trung.
            BangRongError: khi bang co 0 dong.
            ThieuCotError: khi thieu cot bat buoc.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        df = _doc_csv_an_toan(self.duong_dan, self.ma_hoa)
        self.kiem_tra_hop_le(df)
        self.kiem_tra_cot_toan_thieu(df, self.cot_bat_buoc, tep=self.duong_dan)

        cot_giu = list(self.cot_bat_buoc) + [
            c for c in self._cot_tuy_chon if c in df.columns and c not in self.cot_bat_buoc
        ]
        df = df[cot_giu].copy()

        df["id"] = _chuyen_khoa_chinh(df["id"], tep=self.duong_dan, cot="id").astype("int64")
        df["menu_page_id"] = _chuyen_so_nguyen_nullable(
            df["menu_page_id"], tep=self.duong_dan, cot="menu_page_id", cho_phep_thieu=False
        ).astype("int64")
        df["dish_id"] = _chuyen_so_nguyen_nullable(
            df["dish_id"], tep=self.duong_dan, cot="dish_id", cho_phep_thieu=True
        )

        if self._doi_ten:
            df = df.rename(columns=self._doi_ten)
        return df


class BoHopNhat:
    """Hop nhat 4 nguon NYPL theo chuoi khoa va ghi nhat ky dong khong khop.

    Tham so:
        nguon_menu_item: doi tuong NguonDuLieu doc bang MenuItem.
        nguon_menu_page: doi tuong NguonDuLieu doc bang MenuPage.
        nguon_menu: doi tuong NguonDuLieu doc bang Menu.
        nguon_dish: doi tuong NguonDuLieu doc bang Dish.
        kieu_ghep: 'left' hoac 'inner' (doc tu cau_hinh.yaml).

    Tra ve:
        Doi tuong BoHopNhat chua 4 nguon du lieu.

    Ngoai le:
        LoiNapDuLieuError: khi kieu_ghep khong hop le.
    """

    def __init__(
        self,
        nguon_menu_item: NguonDuLieu,
        nguon_menu_page: NguonDuLieu,
        nguon_menu: NguonDuLieu,
        nguon_dish: NguonDuLieu,
        kieu_ghep: str = "left",
    ) -> None:
        """Luu 4 doi tuong nguon du lieu theo quan he chua (composition).

        Tham so:
            nguon_menu_item: doi tuong NguonDuLieu doc bang MenuItem.
            nguon_menu_page: doi tuong NguonDuLieu doc bang MenuPage.
            nguon_menu: doi tuong NguonDuLieu doc bang Menu.
            nguon_dish: doi tuong NguonDuLieu doc bang Dish.
            kieu_ghep: kieu ghep 'left' hoac 'inner' (mac dinh 'left').

        Tra ve:
            Khong tra ve gia tri (None).

        Ngoai le:
            LoiNapDuLieuError: khi `kieu_ghep` khong phai 'left' hoac 'inner'.
        """
        if kieu_ghep not in {"left", "inner"}:
            raise LoiNapDuLieuError(f"Kieu ghep khong hop le: '{kieu_ghep}'.")
        self._nguon_menu_item: NguonDuLieu = nguon_menu_item
        self._nguon_menu_page: NguonDuLieu = nguon_menu_page
        self._nguon_menu: NguonDuLieu = nguon_menu
        self._nguon_dish: NguonDuLieu = nguon_dish
        self._kieu_ghep: str = kieu_ghep
        self._thong_ke_khong_khop: dict[str, int] = {}
        self._so_dong_vao: int = 0

    @classmethod
    def tu_thu_muc(cls, thu_muc: str | Path, cau_hinh: CauHinh) -> BoHopNhat:
        """Tao BoHopNhat tu thu muc chua 4 tep CSV va doi tuong CauHinh.

        Tham so:
            thu_muc: duong dan thu muc chua 4 tep CSV nguon.
            cau_hinh: doi tuong CauHinh cung cap ten tep, ma hoa, cot bat buoc, kieu ghep.

        Tra ve:
            Doi tuong BoHopNhat san sang goi `hop_nhat()`.

        Ngoai le:
            LoiNapDuLieuError: khi `thu_muc` khong ton tai hoac khong phai thu muc.
        """
        goc = Path(thu_muc)
        if not goc.is_dir():
            raise LoiNapDuLieuError("Khong tim thay thu muc chua du lieu nguon.", tep=goc)

        tep = cau_hinh.tep_raw
        cot = cau_hinh.cot_bat_buoc_nap
        ma_hoa = cau_hinh.ma_hoa_nap

        nguon_menu_item = NguonCsvMonTrenTrang(
            duong_dan=goc / tep["menu_item"],
            cot_bat_buoc=cot["menu_item"],
            cot_tuy_chon=COT_TUY_CHON_MAC_DINH["menu_item"],
            doi_ten={"id": "menu_item_id"},
            ma_hoa=ma_hoa,
        )
        nguon_menu_page = NguonCsvDanhMuc(
            duong_dan=goc / tep["menu_page"],
            cot_bat_buoc=cot["menu_page"],
            cot_tuy_chon=COT_TUY_CHON_MAC_DINH["menu_page"],
            doi_ten={"id": "menu_page_id"},
            cot_so_nguyen=("menu_id", "page_number"),
            ma_hoa=ma_hoa,
        )
        nguon_menu = NguonCsvDanhMuc(
            duong_dan=goc / tep["menu"],
            cot_bat_buoc=cot["menu"],
            cot_tuy_chon=COT_TUY_CHON_MAC_DINH["menu"],
            cot_bo_qua=cau_hinh.cot_bo_qua,
            doi_ten={"id": "menu_id", "date": "menu_date"},
            ma_hoa=ma_hoa,
        )
        nguon_dish = NguonCsvDanhMuc(
            duong_dan=goc / tep["dish"],
            cot_bat_buoc=cot["dish"],
            cot_tuy_chon=COT_TUY_CHON_MAC_DINH["dish"],
            doi_ten={"id": "dish_id", "name": "dish_name"},
            cot_so_nguyen=("first_appeared", "last_appeared", "menus_appeared", "times_appeared"),
            ma_hoa=ma_hoa,
        )
        return cls(
            nguon_menu_item=nguon_menu_item,
            nguon_menu_page=nguon_menu_page,
            nguon_menu=nguon_menu,
            nguon_dish=nguon_dish,
            kieu_ghep=cau_hinh.kieu_ghep,
        )

    @property
    def thong_ke_khong_khop(self) -> dict[str, int]:
        """Tra ve so dong khong khop o tung phep ghep gan nhat.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien gom 3 khoa 'menu_page', 'menu', 'dish'.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._thong_ke_khong_khop)

    @property
    def so_dong_vao(self) -> int:
        """Tra ve so dong MenuItem dau vao o lan hop nhat gan nhat.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen la so dong cua bang MenuItem truoc khi ghep.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._so_dong_vao

    def _ghep_mot_buoc(
        self,
        goc: pd.DataFrame,
        phai: pd.DataFrame,
        khoa: str,
        ten_buoc: str,
    ) -> tuple[pd.DataFrame, int]:
        """Ghep nhieu-mot va dem so dong khong khop truoc khi loc theo kieu_ghep."""
        try:
            ket_qua = pd.merge(
                goc, phai, on=khoa, how="left", indicator=True, validate="many_to_one"
            )
        except pd.errors.MergeError as loi:
            raise LoiNapDuLieuError(
                f"Vi pham quan he nhieu-mot khi ghep {ten_buoc}: {loi}", cot=khoa
            ) from loi

        so_khong_khop = int((ket_qua["_merge"] == "left_only").sum())
        if self._kieu_ghep == "inner":
            ket_qua = ket_qua[ket_qua["_merge"] == "both"].copy()
        ket_qua = ket_qua.drop(columns=["_merge"])

        logger.info(
            "Ghep %s theo '%s' (%s): vao=%d, ra=%d, khong_khop=%d",
            ten_buoc,
            khoa,
            self._kieu_ghep,
            len(goc),
            len(ket_qua),
            so_khong_khop,
        )
        return ket_qua, so_khong_khop

    def hop_nhat(self) -> pd.DataFrame:
        """Doc 4 bang va ghep tuan tu MenuItem -> MenuPage -> Menu -> Dish.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bang DataFrame da hop nhat theo luoc do chuan dau ra cua khau nap.

        Ngoai le:
            LoiNapDuLieuError: khi doc tep that bai hoac vi pham quan he nhieu-mot.
            BangRongError: khi mot tep nguon rong.
            ThieuCotError: khi mot tep nguon thieu cot bat buoc.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        df_item = self._nguon_menu_item.doc()
        df_page = self._nguon_menu_page.doc()
        df_menu = self._nguon_menu.doc()
        df_dish = self._nguon_dish.doc()
        self._so_dong_vao = len(df_item)

        # Ep menu_page_id cua MenuPage ve int64 de khop kieu voi MenuItem
        df_page["menu_page_id"] = df_page["menu_page_id"].astype("int64")

        df, lech_page = self._ghep_mot_buoc(df_item, df_page, "menu_page_id", "MenuPage")
        df, lech_menu = self._ghep_mot_buoc(df, df_menu, "menu_id", "Menu")
        df, lech_dish = self._ghep_mot_buoc(df, df_dish, "dish_id", "Dish")

        self._thong_ke_khong_khop = {
            "menu_page": lech_page,
            "menu": lech_menu,
            "dish": lech_dish,
        }
        df["menu_id"] = df["menu_id"].astype("Int64")
        df["dish_id"] = df["dish_id"].astype("Int64")
        return df.reset_index(drop=True)

    def __len__(self) -> int:
        """Tra ve so luong nguon du lieu duoc hop nhat (4 bang).

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen luon bang 4, tuong ung 4 bang nguon NYPL.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return 4

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta kieu ghep va 4 nguon du lieu thanh phan.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien doi tuong `BoHopNhat`.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        ten_cac_nguon = [
            self._nguon_menu_item.ten_nguon,
            self._nguon_menu_page.ten_nguon,
            self._nguon_menu.ten_nguon,
            self._nguon_dish.ten_nguon,
        ]
        return f"BoHopNhat(kieu_ghep='{self._kieu_ghep}', nguon={ten_cac_nguon})"


def _tai_cau_hinh_mac_dinh() -> CauHinh:
    """Doc cau_hinh.yaml o thu muc hien tai, du phong goc kho neu chay tu noi khac."""
    tep_hien_tai = Path("cau_hinh.yaml")
    if tep_hien_tai.is_file():
        return CauHinh.tu_tep(tep_hien_tai)
    return CauHinh.tu_tep(Path(__file__).resolve().parents[2] / "cau_hinh.yaml")


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Doc 4 tep CSV NYPL trong thu muc `duong_dan` va tra ve bang da hop nhat.

    Tham so:
        duong_dan: duong dan thu muc chua 4 tep CSV nguon (Menu, MenuPage, Dish, MenuItem).

    Tra ve:
        Bang pandas DataFrame da hop nhat theo luoc do dau vao cua khau lam sach.

    Ngoai le:
        LoiCauHinhError: khi tep cau_hinh.yaml khong hop le.
        LoiNapDuLieuError: khi thieu thu muc/tep hoac vi pham khoa chinh/quan he ghep.
        BangRongError: khi mot tep nguon rong.
        ThieuCotError: khi mot tep nguon thieu cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    cau_hinh = _tai_cau_hinh_mac_dinh()
    return BoHopNhat.tu_thu_muc(duong_dan, cau_hinh).hop_nhat()
