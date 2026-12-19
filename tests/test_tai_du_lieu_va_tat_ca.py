"""Kiem thu BoTaiDuLieu va giai doan tat-ca cua chay.py."""

from __future__ import annotations

import io
import json
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

import yaml

GOC_KHO = Path(__file__).resolve().parents[1]
if str(GOC_KHO) not in sys.path:
    sys.path.insert(0, str(GOC_KHO))

import chay  # noqa: E402
from nhom30_thuc_don_nypl.tai_du_lieu import BoTaiDuLieu  # noqa: E402

THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"


def _tao_kho_tam(tmp_path: Path) -> tuple[Path, Path]:
    """Tao ban sao toi thieu cua kho trong tmp_path kem du lieu mau trong data/raw."""
    shutil.copytree(THU_MUC_MAU, tmp_path / "data" / "raw")
    with (GOC_KHO / "cau_hinh.yaml").open(encoding="utf-8") as f:
        du_lieu = yaml.safe_load(f)
    # Du lieu mau chi co 6 dong (< 100 KB) nen dat nguong nhom = 1 trong cau hinh tam
    du_lieu["phan_tich"]["so_luong_toi_thieu_moi_nhom"] = 1
    tep_yaml = tmp_path / "cau_hinh_tam.yaml"
    tep_yaml.write_text(yaml.safe_dump(du_lieu, sort_keys=False), encoding="utf-8")
    return tmp_path, tep_yaml


def test_bo_tai_du_lieu_bo_dem_san(tmp_path: Path) -> None:
    """Kiem tra neu da co du 4 CSV trong data/raw/ thi khong tai lai."""
    raw = tmp_path / "data" / "raw"
    shutil.copytree(THU_MUC_MAU, raw)
    bo_tai = BoTaiDuLieu(raw, ("Menu.csv", "MenuPage.csv", "Dish.csv", "MenuItem.csv"))
    assert bo_tai.dam_bao_du_lieu() is False


def test_bo_tai_du_lieu_tu_dong_tai_khi_thieu(tmp_path: Path, monkeypatch) -> None:
    """Kiem tra BoTaiDuLieu tu dong tai va giai nen 4 CSV khi data/raw/ trong."""
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)

    bo_dem = io.BytesIO()
    with tarfile.open(fileobj=bo_dem, mode="w:gz") as kho_nen:
        for tep in THU_MUC_MAU.glob("*.csv"):
            du_lieu_bytes = tep.read_bytes()
            thong_tin = tarfile.TarInfo(name=f"nypl/{tep.name}")
            thong_tin.size = len(du_lieu_bytes)
            kho_nen.addfile(thong_tin, io.BytesIO(du_lieu_bytes))

    class _PhanHoiGia:
        def __enter__(self):
            return io.BytesIO(bo_dem.getvalue())

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=300: _PhanHoiGia())
    bo_tai = BoTaiDuLieu(raw, ("Menu.csv", "MenuPage.csv", "Dish.csv", "MenuItem.csv"))
    assert bo_tai.dam_bao_du_lieu() is True
    for ten in ("Menu.csv", "MenuPage.csv", "Dish.csv", "MenuItem.csv"):
        assert (raw / ten).is_file()


def test_chay_tat_ca_va_tao_tom_tat(tmp_path: Path, capsys) -> None:
    """Kiem tra chay --giai-doan tat-ca sinh du CSV, 5 PNG, log va tom_tat.json."""
    goc, tep_yaml = _tao_kho_tam(tmp_path)
    truoc_raw = {p.name: p.read_bytes() for p in (goc / "data" / "raw").iterdir()}

    ma = chay.main(["--giai-doan", "tat-ca", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
    ket_qua_in = capsys.readouterr()

    assert ma == 0
    for gd in ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"):
        assert f"[xong] {gd}" in ket_qua_in.out

    tep_tom_tat = goc / "ket_qua" / "tom_tat.json"
    assert tep_tom_tat.is_file()
    du_lieu = json.loads(tep_tom_tat.read_text(encoding="utf-8"))
    for khoa in (
        "nhom",
        "thanh_vien",
        "cau_hoi",
        "nguon_du_lieu",
        "so_dong_tho",
        "so_dong_sach",
        "thong_ke_lam_sach",
        "ket_qua",
        "hinh",
        "bang",
        "seed",
        "phien_ban_python",
        "thoi_gian_chay_giay",
    ):
        assert khoa in du_lieu
    assert len(du_lieu["ket_qua"]) >= 3
    assert len(du_lieu["hinh"]) == 5
    assert len(du_lieu["bang"]) == 4
    assert {p.name: p.read_bytes() for p in (goc / "data" / "raw").iterdir()} == truoc_raw

