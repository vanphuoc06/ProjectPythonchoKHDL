"""Kiem thu giai doan tat-ca cua chay.py tren du lieu mau offline."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import yaml

GOC_KHO = Path(__file__).resolve().parents[1]
if str(GOC_KHO) not in sys.path:
    sys.path.insert(0, str(GOC_KHO))

import chay  # noqa: E402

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

    tep_log = goc / "ket_qua" / "nhat_ky.log"
    assert tep_log.is_file()
    noi_dung_log = tep_log.read_text(encoding="utf-8")
    assert str(goc) not in noi_dung_log
    assert goc.as_posix() not in noi_dung_log
    assert str(GOC_KHO) not in noi_dung_log
    assert GOC_KHO.as_posix() not in noi_dung_log
    assert "bang/b1_gia_theo_thap_ky.csv" in noi_dung_log
    assert "hinh/h1_gia_trung_vi_theo_thap_ky.png" in noi_dung_log
