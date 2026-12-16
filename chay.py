"""Diem vao duy nhat cua chuong trinh phan tich thuc don NYPL (MTH10605)."""

from __future__ import annotations

import argparse
import json
import logging
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

GOC_KHO: Path = Path(__file__).resolve().parent
if (GOC_KHO / "src").is_dir() and str(GOC_KHO / "src") not in sys.path:
    sys.path.insert(0, str(GOC_KHO / "src"))

from nhom30_thuc_don_nypl.bieu_do import BoVeBieuDo  # noqa: E402
from nhom30_thuc_don_nypl.cau_hinh import CauHinh  # noqa: E402
from nhom30_thuc_don_nypl.lam_sach import BoLamSach  # noqa: E402
from nhom30_thuc_don_nypl.lop_co_so import (  # noqa: E402
    LoiCauHinhError,
    LoiDuAnError,
    LoiNapDuLieuError,
)
from nhom30_thuc_don_nypl.nap import BoHopNhat  # noqa: E402
from nhom30_thuc_don_nypl.phan_tich import BoPhanTich  # noqa: E402
from nhom30_thuc_don_nypl.tai_du_lieu import BoTaiDuLieu  # noqa: E402

CAC_GIAI_DOAN: tuple[str, ...] = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Tao bo phan tich tham so dong lenh cho chuong trinh.

    Tham so:
        Khong co tham so.

    Tra ve:
        Doi tuong ArgumentParser voi --giai-doan va --cau-hinh.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    bo_phan_tich = argparse.ArgumentParser(
        description="Chay pipeline phan tich du lieu thuc don lich su NYPL."
    )
    bo_phan_tich.add_argument(
        "--giai-doan",
        required=True,
        choices=CAC_GIAI_DOAN,
        help="Giai doan can chay.",
    )
    bo_phan_tich.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
        help="Duong dan toi tep cau hinh YAML (mac dinh: cau_hinh.yaml).",
    )
    return bo_phan_tich


def _giai_ma_duong_dan(goc: Path, duong_dan: str | Path) -> Path:
    """Giai ma duong dan tuong doi theo thu muc goc chua chay.py."""
    p = Path(duong_dan)
    return p.resolve() if p.is_absolute() else (goc / p).resolve()


def _kiem_tra_dich_ngoai_raw(
    dich: Path, cac_thu_muc_raw: tuple[Path, ...], khoa: str
) -> None:
    """Chan duong dan ghi tep neu nam trong goc/data/raw hoac thu_muc_raw cua YAML."""
    for thu_muc_raw in cac_thu_muc_raw:
        if dich.is_relative_to(thu_muc_raw):
            raise LoiCauHinhError(
                "Duong dan ghi tep khong duoc nam trong thu muc du lieu tho.",
                tep=dich,
                cot=khoa,
            )


def _kiem_tra_duong_dan_nap(
    goc: Path, tep_cau_hinh: Path, cau_hinh: CauHinh
) -> tuple[Path, Path, Path]:
    """Giai ma va kiem tra toan bo duong dan giai doan nap truoc khi mo log/ghi tep."""
    raw_mac_dinh = _giai_ma_duong_dan(goc, Path("data") / "raw")
    thu_muc_raw = _giai_ma_duong_dan(goc, cau_hinh.thu_muc_raw)
    tep_trung_gian = _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "du_lieu_trung_gian"))
    tep_nhat_ky = _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "tep_nhat_ky"))

    cac_raw = (raw_mac_dinh, thu_muc_raw)
    _kiem_tra_dich_ngoai_raw(tep_trung_gian, cac_raw, "duong_dan.du_lieu_trung_gian")
    _kiem_tra_dich_ngoai_raw(tep_nhat_ky, cac_raw, "duong_dan.tep_nhat_ky")

    if tep_trung_gian == tep_nhat_ky:
        raise LoiCauHinhError(
            "Duong dan CSV trung gian va tep nhat ky khong duoc trung nhau.",
            tep=tep_trung_gian,
            cot="duong_dan.du_lieu_trung_gian, duong_dan.tep_nhat_ky",
        )
    if tep_trung_gian == tep_cau_hinh:
        raise LoiCauHinhError(
            "Duong dan CSV trung gian khong duoc trung voi tep cau hinh dang dung.",
            tep=tep_trung_gian,
            cot="duong_dan.du_lieu_trung_gian",
        )
    if tep_nhat_ky == tep_cau_hinh:
        raise LoiCauHinhError(
            "Duong dan tep nhat ky khong duoc trung voi tep cau hinh dang dung.",
            tep=tep_nhat_ky,
            cot="duong_dan.tep_nhat_ky",
        )
    return thu_muc_raw, tep_trung_gian, tep_nhat_ky


def _kiem_tra_duong_dan_lam_sach(
    goc: Path, tep_cau_hinh: Path, cau_hinh: CauHinh
) -> tuple[Path, Path, Path]:
    """Giai ma va kiem tra duong dan giai doan lam sach (vao, ra, nhat ky)."""
    cac_raw = (
        _giai_ma_duong_dan(goc, Path("data") / "raw"),
        _giai_ma_duong_dan(goc, cau_hinh.thu_muc_raw),
    )
    tep_vao = _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "du_lieu_trung_gian"))
    tep_ra = _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "du_lieu_sach"))
    tep_nhat_ky = _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "tep_nhat_ky"))
    _kiem_tra_dich_ngoai_raw(tep_ra, cac_raw, "duong_dan.du_lieu_sach")
    _kiem_tra_dich_ngoai_raw(tep_nhat_ky, cac_raw, "duong_dan.tep_nhat_ky")
    for ten, p in (
        ("tep nhat ky", tep_nhat_ky),
        ("tep cau hinh", tep_cau_hinh),
        ("CSV trung gian (dau vao)", tep_vao),
    ):
        if tep_ra == p:
            raise LoiCauHinhError(
                f"Duong dan CSV sach khong duoc trung voi {ten}.",
                tep=tep_ra,
                cot="duong_dan.du_lieu_sach",
            )
    return tep_vao, tep_ra, tep_nhat_ky


def _kiem_tra_duong_dan_dau_ra(
    goc: Path, tep_cau_hinh: Path, cau_hinh: CauHinh
) -> dict[str, Path]:
    """Giai ma va kiem tra duong dan phan-tich, bieu-do, tom_tat nam ngoai raw."""
    cac_raw = (
        _giai_ma_duong_dan(goc, Path("data") / "raw"),
        _giai_ma_duong_dan(goc, cau_hinh.thu_muc_raw),
    )
    duong_dan = {
        "du_lieu_sach": _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "du_lieu_sach")),
        "thu_muc_hinh": _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "thu_muc_hinh")),
        "thu_muc_bang": _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "thu_muc_bang")),
        "tep_tom_tat": _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "tep_tom_tat")),
        "tep_nhat_ky": _giai_ma_duong_dan(goc, cau_hinh.lay("duong_dan", "tep_nhat_ky")),
    }
    for khoa in ("thu_muc_hinh", "thu_muc_bang", "tep_tom_tat", "tep_nhat_ky"):
        _kiem_tra_dich_ngoai_raw(duong_dan[khoa], cac_raw, f"duong_dan.{khoa}")
    if duong_dan["tep_tom_tat"] in (duong_dan["tep_nhat_ky"], tep_cau_hinh):
        raise LoiCauHinhError(
            "Duong dan tep tom tat khong duoc trung voi nhat ky hoac cau hinh.",
            tep=duong_dan["tep_tom_tat"],
            cot="duong_dan.tep_tom_tat",
        )
    return duong_dan


def _mo_nhat_ky(tep_nhat_ky: Path) -> tuple[logging.Logger, logging.Handler]:
    """Thiet lap logging ghi ra tep nhat ky va tra ve logger + handler de dong sau."""
    tep_nhat_ky.parent.mkdir(parents=True, exist_ok=True)
    nhat_ky = logging.getLogger("nhom30_thuc_don_nypl")
    nhat_ky.setLevel(logging.INFO)
    nhat_ky.propagate = False
    bo_ghi = logging.FileHandler(tep_nhat_ky, mode="a", encoding="utf-8")
    bo_ghi.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    nhat_ky.addHandler(bo_ghi)
    return nhat_ky, bo_ghi


def _chay_nap(
    cau_hinh: CauHinh, thu_muc_raw: Path, tep_trung_gian: Path, nhat_ky: logging.Logger
) -> tuple[Path, int]:
    """Thuc thi giai doan nap: tu dong tai neu thieu, ghep 4 nguon CSV va ghi bang trung gian."""
    nhat_ky.info("Bat dau giai doan nap: thu_muc_raw=%s", thu_muc_raw)
    bo_tai = BoTaiDuLieu(thu_muc_raw=thu_muc_raw, ten_tep_can_co=cau_hinh.tep_raw.values())
    if bo_tai.dam_bao_du_lieu():
        nhat_ky.info("Da tu dong tai bo du lieu tho vao '%s'.", thu_muc_raw)

    bo_hop_nhat = BoHopNhat.tu_thu_muc(thu_muc_raw, cau_hinh)
    df = bo_hop_nhat.hop_nhat()

    so_vao = bo_hop_nhat.so_dong_vao
    so_ra = len(df)
    so_bi_loai = so_vao - so_ra

    tep_trung_gian.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(tep_trung_gian, index=False, encoding=cau_hinh.ma_hoa_nap)
    nhat_ky.info(
        "Ket thuc giai doan nap: vao=%d, ra=%d, bi_loai=%d, tep_ra=%s",
        so_vao,
        so_ra,
        so_bi_loai,
        tep_trung_gian,
    )
    return tep_trung_gian, so_vao


def _chay_lam_sach(
    cau_hinh: CauHinh, tep_vao: Path, tep_ra: Path, nhat_ky: logging.Logger
) -> tuple[Path, int, int, dict[str, int]]:
    """Doc CSV trung gian, lam sach, ghi CSV sach va ghi nhat ky thong ke 4 nhom khuyet tat."""
    if not tep_vao.is_file():
        raise LoiNapDuLieuError(
            "Khong tim thay CSV trung gian; hay chay '--giai-doan nap' truoc.", tep=tep_vao
        )
    nhat_ky.info("Bat dau giai doan lam-sach: tep_vao=%s", tep_vao)
    truoc = pd.read_csv(tep_vao, encoding=cau_hinh.ma_hoa_nap, low_memory=False)
    bo = BoLamSach(truoc, cau_hinh)
    sau = bo.chay()
    thong_ke = bo.thong_ke(truoc, sau)
    chi_tiet = bo.chi_tiet_truoc_sau(truoc, sau)
    tep_ra.parent.mkdir(parents=True, exist_ok=True)
    sau.to_csv(tep_ra, index=False, encoding=cau_hinh.ma_hoa_nap)
    nhat_ky.info("Thong ke lam sach: %s", json.dumps(thong_ke))
    nhat_ky.info("Chi tiet truoc/sau: %s", json.dumps(chi_tiet))
    nhat_ky.info(
        "Ket thuc giai doan lam-sach: vao=%d, ra=%d, tep_ra=%s", len(truoc), len(sau), tep_ra
    )
    return tep_ra, len(truoc), len(sau), thong_ke


def _doc_du_lieu_sach(cau_hinh: CauHinh, tep_sach: Path) -> pd.DataFrame:
    """Doc CSV da lam sach phuc vu giai doan phan-tich va bieu-do."""
    if not tep_sach.is_file():
        raise LoiNapDuLieuError(
            "Khong tim thay CSV da lam sach; hay chay '--giai-doan lam-sach' truoc.",
            tep=tep_sach,
        )
    return pd.read_csv(tep_sach, encoding=cau_hinh.ma_hoa_nap, low_memory=False)


def _chay_phan_tich(
    cau_hinh: CauHinh,
    tep_sach: Path,
    thu_muc_bang: Path,
    nhat_ky: logging.Logger,
) -> tuple[dict[str, object], list[Path]]:
    """Doc CSV sach, chay BoPhanTich va xuat cac bang CSV ket qua."""
    nhat_ky.info("Bat dau giai doan phan-tich: tep_vao=%s", tep_sach)
    df_sach = _doc_du_lieu_sach(cau_hinh, tep_sach)
    bo_pt = BoPhanTich(df_sach, cau_hinh)
    ket_qua = bo_pt.tra_loi_cau_hoi()
    cac_bang = bo_pt.xuat_cac_bang(thu_muc_bang)
    nhat_ky.info(
        "Ket thuc giai doan phan-tich: vao=%d, ra=%d, bi_loai=%d, so_bang=%d",
        len(df_sach),
        int(ket_qua["so_dong_usd_hop_le"]),
        len(df_sach) - int(ket_qua["so_dong_usd_hop_le"]),
        len(cac_bang),
    )
    return ket_qua, cac_bang


def _chay_bieu_do(
    cau_hinh: CauHinh,
    tep_sach: Path,
    thu_muc_hinh: Path,
    nhat_ky: logging.Logger,
) -> list[Path]:
    """Doc CSV sach va ve tat ca bieu do PNG vao thu_muc_hinh."""
    nhat_ky.info("Bat dau giai doan bieu-do: tep_vao=%s", tep_sach)
    df_sach = _doc_du_lieu_sach(cau_hinh, tep_sach)
    bo_pt = BoPhanTich(df_sach, cau_hinh)
    bo_vd = BoVeBieuDo(bo_pt, cau_hinh)
    cac_hinh = bo_vd.ve_tat_ca(thu_muc_hinh)
    nhat_ky.info(
        "Ket thuc giai doan bieu-do: vao=%d, so_hinh=%d, thu_muc=%s",
        len(df_sach),
        len(cac_hinh),
        thu_muc_hinh,
    )
    return cac_hinh


def _duong_dan_tuong_doi_posix(duong_dan: Path, goc: Path) -> str:
    """Chuyen Path tuyet doi thanh chuoi tuong doi POSIX so voi goc kho."""
    try:
        return duong_dan.relative_to(goc).as_posix()
    except ValueError:
        return duong_dan.as_posix()


def _ghi_tom_tat(
    goc: Path,
    cau_hinh: CauHinh,
    tep_tom_tat: Path,
    so_dong_tho: int,
    so_dong_sach: int,
    thong_ke_lam_sach: dict[str, int],
    ket_qua: dict[str, object],
    cac_hinh: list[Path],
    cac_bang: list[Path],
    thoi_gian_chay_giay: float,
) -> Path:
    """Ghi tep ket_qua/tom_tat.json ma hoa UTF-8 dung khuon Muc 5.4."""
    thu_muc_raw_rel = Path(cau_hinh.lay("duong_dan", "thu_muc_raw"))
    nguon_du_lieu = [
        {
            "ten": ten,
            "loai": "csv",
            "duong_dan": (thu_muc_raw_rel / ten_tep).as_posix(),
        }
        for ten, ten_tep in cau_hinh.tep_raw.items()
    ]
    noi_dung: dict[str, object] = {
        "nhom": str(cau_hinh.lay("du_an", "nhom")),
        "thanh_vien": [str(tv) for tv in cau_hinh.lay("du_an", "thanh_vien")],
        "cau_hoi": str(cau_hinh.lay("du_an", "cau_hoi")),
        "nguon_du_lieu": nguon_du_lieu,
        "so_dong_tho": int(so_dong_tho),
        "so_dong_sach": int(so_dong_sach),
        "thong_ke_lam_sach": {k: int(v) for k, v in thong_ke_lam_sach.items()},
        "ket_qua": ket_qua,
        "hinh": [_duong_dan_tuong_doi_posix(p, goc) for p in cac_hinh],
        "bang": [_duong_dan_tuong_doi_posix(p, goc) for p in cac_bang],
        "seed": int(cau_hinh.seed),
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(float(thoi_gian_chay_giay), 2),
    }
    tep_tom_tat.parent.mkdir(parents=True, exist_ok=True)
    with tep_tom_tat.open("w", encoding="utf-8") as f:
        json.dump(noi_dung, f, ensure_ascii=False, indent=2)
    return tep_tom_tat


def main(argv: list[str] | None = None, thu_muc_goc: Path | None = None) -> int:
    """Chay chuong trinh theo tham so dong lenh va tra ve ma thoat.

    Tham so:
        argv: danh sach tham so dong lenh (None de doc tu sys.argv).
        thu_muc_goc: thu muc goc de giai ma duong dan trong YAML (mac dinh noi chua chay.py).

    Tra ve:
        0 neu thanh cong, khac 0 neu co loi cau hinh, du lieu hoac ghi tep.

    Ngoai le:
        Khong de ngoai le nghiep vu hoac OSError tran ra ngoai.
    """
    tham_so = tao_bo_phan_tich_tham_so().parse_args(argv)
    goc = Path(thu_muc_goc).resolve() if thu_muc_goc is not None else GOC_KHO
    tep_cau_hinh = _giai_ma_duong_dan(goc, tham_so.cau_hinh)
    tep_dang_ghi: Path = tep_cau_hinh
    nhat_ky: logging.Logger | None = None
    bo_ghi: logging.Handler | None = None
    bat_dau = time.perf_counter()

    try:
        cau_hinh = CauHinh.tu_tep(tep_cau_hinh)
        random.seed(cau_hinh.seed)
        np.random.seed(cau_hinh.seed)

        gd = tham_so.giai_doan
        if gd == "nap":
            thu_muc_raw, tep_trung_gian, tep_nhat_ky = _kiem_tra_duong_dan_nap(
                goc, tep_cau_hinh, cau_hinh
            )
        elif gd == "lam-sach":
            tep_vao, tep_sach, tep_nhat_ky = _kiem_tra_duong_dan_lam_sach(
                goc, tep_cau_hinh, cau_hinh
            )
        elif gd in ("phan-tich", "bieu-do"):
            duong_dan_ra = _kiem_tra_duong_dan_dau_ra(goc, tep_cau_hinh, cau_hinh)
            tep_nhat_ky = duong_dan_ra["tep_nhat_ky"]
        else:
            thu_muc_raw, tep_trung_gian, tep_nhat_ky = _kiem_tra_duong_dan_nap(
                goc, tep_cau_hinh, cau_hinh
            )
            _, tep_sach, _ = _kiem_tra_duong_dan_lam_sach(goc, tep_cau_hinh, cau_hinh)
            duong_dan_ra = _kiem_tra_duong_dan_dau_ra(goc, tep_cau_hinh, cau_hinh)

        tep_dang_ghi = tep_nhat_ky
        nhat_ky, bo_ghi = _mo_nhat_ky(tep_nhat_ky)

        if gd == "nap":
            tep_dang_ghi = tep_trung_gian
            _chay_nap(cau_hinh, thu_muc_raw, tep_trung_gian, nhat_ky)
            print("[xong] nap")
        elif gd == "lam-sach":
            tep_dang_ghi = tep_sach
            _chay_lam_sach(cau_hinh, tep_vao, tep_sach, nhat_ky)
            print("[xong] lam-sach")
        elif gd == "phan-tich":
            tep_dang_ghi = duong_dan_ra["thu_muc_bang"]
            _chay_phan_tich(
                cau_hinh, duong_dan_ra["du_lieu_sach"], duong_dan_ra["thu_muc_bang"], nhat_ky
            )
            print("[xong] phan-tich")
        elif gd == "bieu-do":
            tep_dang_ghi = duong_dan_ra["thu_muc_hinh"]
            _chay_bieu_do(
                cau_hinh, duong_dan_ra["du_lieu_sach"], duong_dan_ra["thu_muc_hinh"], nhat_ky
            )
            print("[xong] bieu-do")
        else:
            tep_dang_ghi = tep_trung_gian
            _, so_tho = _chay_nap(cau_hinh, thu_muc_raw, tep_trung_gian, nhat_ky)
            print("[xong] nap")

            tep_dang_ghi = tep_sach
            _, _, so_sach, thong_ke_ls = _chay_lam_sach(
                cau_hinh, tep_trung_gian, tep_sach, nhat_ky
            )
            print("[xong] lam-sach")

            tep_dang_ghi = duong_dan_ra["thu_muc_bang"]
            ket_qua, cac_bang = _chay_phan_tich(
                cau_hinh, tep_sach, duong_dan_ra["thu_muc_bang"], nhat_ky
            )
            print("[xong] phan-tich")

            tep_dang_ghi = duong_dan_ra["thu_muc_hinh"]
            cac_hinh = _chay_bieu_do(
                cau_hinh, tep_sach, duong_dan_ra["thu_muc_hinh"], nhat_ky
            )
            print("[xong] bieu-do")

            tep_dang_ghi = duong_dan_ra["tep_tom_tat"]
            _ghi_tom_tat(
                goc=goc,
                cau_hinh=cau_hinh,
                tep_tom_tat=duong_dan_ra["tep_tom_tat"],
                so_dong_tho=so_tho,
                so_dong_sach=so_sach,
                thong_ke_lam_sach=thong_ke_ls,
                ket_qua=ket_qua,
                cac_hinh=cac_hinh,
                cac_bang=cac_bang,
                thoi_gian_chay_giay=time.perf_counter() - bat_dau,
            )
            nhat_ky.info("Da ghi tep tom tat '%s'.", duong_dan_ra["tep_tom_tat"])
            print("[xong] tat-ca")
        return 0
    except LoiDuAnError as loi:
        thong_bao = str(loi)
        if loi.tep is None:
            chi_tiet = [f"tep='{tep_dang_ghi}'"]
            if loi.cot:
                chi_tiet.append(f"cot='{loi.cot}'")
            thong_bao = f"{loi.thong_diep} ({', '.join(chi_tiet)})"
        if nhat_ky is not None:
            nhat_ky.error("Loi thuc thi giai doan %s: %s", tham_so.giai_doan, thong_bao)
        print(f"Loi: {thong_bao}", file=sys.stderr)
        return 1
    except OSError as loi:
        tep_loi = str(tep_dang_ghi)
        if nhat_ky is not None:
            nhat_ky.error("Loi ghi/doc tep (tep='%s'): %s", tep_loi, loi)
        print(f"Loi tep: {loi} (tep='{tep_loi}')", file=sys.stderr)
        return 1
    except Exception as loi:  # Chan moi ngoai le la de khong lo traceback ra man hinh
        tep_loi = str(tep_dang_ghi)
        if nhat_ky is not None:
            nhat_ky.error("Loi khong mong doi (tep='%s'): %s", tep_loi, loi)
        print(f"Loi he thong: {loi} (tep='{tep_loi}')", file=sys.stderr)
        return 1
    finally:
        if nhat_ky is not None and bo_ghi is not None:
            nhat_ky.removeHandler(bo_ghi)
            bo_ghi.close()


if __name__ == "__main__":
    sys.exit(main())
