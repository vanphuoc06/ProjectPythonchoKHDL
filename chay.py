"""Diem vao duy nhat cua chuong trinh phan tich thuc don NYPL (MTH10605)."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import pandas as pd

GOC_KHO: Path = Path(__file__).resolve().parent
if (GOC_KHO / "src").is_dir() and str(GOC_KHO / "src") not in sys.path:
    sys.path.insert(0, str(GOC_KHO / "src"))

from nhom30_thuc_don_nypl.cau_hinh import CauHinh  # noqa: E402
from nhom30_thuc_don_nypl.lop_co_so import LoiCauHinhError, LoiDuAnError  # noqa: E402
from nhom30_thuc_don_nypl.nap import BoHopNhat  # noqa: E402
from nhom30_thuc_don_nypl.lam_sach import BoLamSach  # noqa: E402
from nhom30_thuc_don_nypl.lop_co_so import LoiNapDuLieuError  # noqa: E402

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
) -> Path:
    """Thuc thi giai doan nap: ghep 4 nguon CSV va ghi bang trung gian."""
    nhat_ky.info("Bat dau giai doan nap: thu_muc_raw=%s", thu_muc_raw)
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
    return tep_trung_gian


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
    for ten, p in (("tep nhat ky", tep_nhat_ky), ("tep cau hinh", tep_cau_hinh),
                   ("CSV trung gian (dau vao)", tep_vao)):
        if tep_ra == p:
            raise LoiCauHinhError(
                f"Duong dan CSV sach khong duoc trung voi {ten}.",
                tep=tep_ra,
                cot="duong_dan.du_lieu_sach",
            )
    return tep_vao, tep_ra, tep_nhat_ky


def _chay_lam_sach(
    cau_hinh: CauHinh, tep_vao: Path, tep_ra: Path, nhat_ky: logging.Logger
) -> Path:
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
    for khoa, gia_tri in thong_ke.items():
        print(f"  {khoa}: {gia_tri}")
    return tep_ra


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
    if tham_so.giai_doan not in ("nap", "lam-sach"):
        print(
            f"Giai doan '{tham_so.giai_doan}' chua duoc cai dat.",
            file=sys.stderr,
        )
        return 1

    goc = Path(thu_muc_goc).resolve() if thu_muc_goc is not None else GOC_KHO
    tep_cau_hinh = _giai_ma_duong_dan(goc, tham_so.cau_hinh)
    tep_dang_ghi: Path = tep_cau_hinh
    nhat_ky: logging.Logger | None = None
    bo_ghi: logging.Handler | None = None

    try:
        cau_hinh = CauHinh.tu_tep(tep_cau_hinh)
        gd = tham_so.giai_doan
        if gd == "nap":
            thu_muc_raw, tep_trung_gian, tep_nhat_ky = _kiem_tra_duong_dan_nap(
                goc, tep_cau_hinh, cau_hinh
            )
        else:
            tep_vao, tep_sach, tep_nhat_ky = _kiem_tra_duong_dan_lam_sach(
                goc, tep_cau_hinh, cau_hinh
            )

        tep_dang_ghi = tep_nhat_ky
        nhat_ky, bo_ghi = _mo_nhat_ky(tep_nhat_ky)

        if gd == "nap":
            tep_dang_ghi = tep_trung_gian
            _chay_nap(cau_hinh, thu_muc_raw, tep_trung_gian, nhat_ky)
        else:
            tep_dang_ghi = tep_sach
            _chay_lam_sach(cau_hinh, tep_vao, tep_sach, nhat_ky)
        print(f"[xong] {gd}")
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
