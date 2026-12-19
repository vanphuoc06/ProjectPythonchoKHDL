"""Kiem thu diem vao CLI chay.py cho giai doan nap."""

from __future__ import annotations

import copy
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

GOC_KHO = Path(__file__).resolve().parents[1]
if str(GOC_KHO) not in sys.path:
    sys.path.insert(0, str(GOC_KHO))

import chay  # noqa: E402

THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"


def _tao_kho_tam(tmp_path: Path, sua_cau_hinh: dict | None = None) -> tuple[Path, Path]:
    """Dung ban sao toi thieu cua kho trong tmp_path kem du lieu mau trong data/raw."""
    shutil.copytree(THU_MUC_MAU, tmp_path / "data" / "raw")
    with (GOC_KHO / "cau_hinh.yaml").open(encoding="utf-8") as f:
        du_lieu = yaml.safe_load(f)

    if sua_cau_hinh:
        ban_sao = copy.deepcopy(du_lieu)
        for nhom, gia_tri in sua_cau_hinh.items():
            ban_sao[nhom].update(gia_tri)
        du_lieu = ban_sao

    tep_yaml = tmp_path / "cau_hinh_tam.yaml"
    tep_yaml.write_text(yaml.safe_dump(du_lieu, sort_keys=False), encoding="utf-8")
    return tmp_path, tep_yaml


def test_chay_nap_dung_cau_hinh_inner(tmp_path, capsys):
    """Kiem tra --cau-hinh voi kieu_ghep='inner' va duong dan CSV/log tuy chon."""
    goc, tep_yaml = _tao_kho_tam(
        tmp_path,
        {
            "duong_dan": {
                "du_lieu_trung_gian": "data/interim/hop_nhat_inner.csv",
                "tep_nhat_ky": "ket_qua/nhat_ky_rieng.log",
            },
            "nap_du_lieu": {"kieu_ghep": "inner"},
        },
    )
    truoc_raw = {p.name: p.read_bytes() for p in (goc / "data" / "raw").iterdir()}

    ma = chay.main(
        ["--giai-doan", "nap", "--cau-hinh", tep_yaml.name],
        thu_muc_goc=goc,
    )
    ket_qua_in = capsys.readouterr()

    assert ma == 0
    assert ket_qua_in.out.strip() == "[xong] nap"
    assert ket_qua_in.err == ""

    tep_csv = goc / "data" / "interim" / "hop_nhat_inner.csv"
    tep_log = goc / "ket_qua" / "nhat_ky_rieng.log"
    assert tep_csv.is_file()
    assert tep_log.is_file()
    assert len(pd.read_csv(tep_csv)) == 3

    noi_dung_log = tep_log.read_text(encoding="utf-8")
    assert "vao=6, ra=3, bi_loai=3" in noi_dung_log
    assert {p.name: p.read_bytes() for p in (goc / "data" / "raw").iterdir()} == truoc_raw


def test_chay_nap_left_tach_dong_bi_loai_khoi_khong_khop(tmp_path, capsys):
    """Voi left join, dong khong khop van duoc giu nen bi_loai=0 du khong_khop > 0."""
    goc, tep_yaml = _tao_kho_tam(tmp_path)
    ma = chay.main(["--giai-doan", "nap", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
    ket_qua_in = capsys.readouterr()

    assert ma == 0
    assert ket_qua_in.out.strip() == "[xong] nap"
    assert len(pd.read_csv(goc / "data" / "interim" / "nypl_hop_nhat.csv")) == 6

    noi_dung_log = (goc / "ket_qua" / "nhat_ky.log").read_text(encoding="utf-8")
    assert "khong_khop=1" in noi_dung_log
    assert "khong_khop=2" in noi_dung_log
    assert "vao=6, ra=6, bi_loai=0" in noi_dung_log


def test_chay_chan_dich_csv_va_log_trong_raw(tmp_path, capsys):
    """Kiem tra chan dich CSV/log trong thu_muc_raw va khong tao log moi khi sai."""
    for khoa, gia_tri in (
        ("du_lieu_trung_gian", "data/raw/trung_gian.csv"),
        ("tep_nhat_ky", "data/raw/nhat_ky.log"),
    ):
        thu_muc_thu = tmp_path / khoa
        goc, tep_yaml = _tao_kho_tam(thu_muc_thu, {"duong_dan": {khoa: gia_tri}})
        truoc_raw = {p.name: p.read_bytes() for p in (goc / "data" / "raw").iterdir()}

        ma = chay.main(["--giai-doan", "nap", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
        ket_qua_in = capsys.readouterr()

        assert ma == 1
        assert "[xong] nap" not in ket_qua_in.out
        assert f"duong_dan.{khoa}" in ket_qua_in.err
        assert {p.name: p.read_bytes() for p in (goc / "data" / "raw").iterdir()} == truoc_raw
        assert not (goc / "ket_qua" / "nhat_ky.log").exists()


def test_chay_doi_thu_muc_raw_van_chan_ghi_vao_data_raw(tmp_path, capsys):
    """Doi thu_muc_raw sang noi khac nhung tro dau ra ve goc/data/raw van bi chan."""
    for khoa, gia_tri in (
        ("du_lieu_trung_gian", "data/raw/Menu.csv"),
        ("tep_nhat_ky", "data/raw/nhat_ky_moi.log"),
    ):
        thu_muc_thu = tmp_path / khoa
        shutil.copytree(THU_MUC_MAU, thu_muc_thu / "nguon_khac")
        goc, tep_yaml = _tao_kho_tam(
            thu_muc_thu,
            {
                "duong_dan": {
                    "thu_muc_raw": "nguon_khac",
                    "tep_nhat_ky": "ket_qua/log_moi.log",
                    khoa: gia_tri,
                }
            },
        )
        truoc_raw = {p.name: p.read_bytes() for p in (goc / "data" / "raw").iterdir()}

        ma = chay.main(["--giai-doan", "nap", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
        ket_qua_in = capsys.readouterr()

        assert ma == 1
        assert "[xong] nap" not in ket_qua_in.out
        assert f"duong_dan.{khoa}" in ket_qua_in.err
        assert {p.name: p.read_bytes() for p in (goc / "data" / "raw").iterdir()} == truoc_raw
        assert not (goc / "ket_qua" / "log_moi.log").exists()


def test_chay_chan_csv_trung_log(tmp_path, capsys):
    """Kiem tra CSV trung gian trung duong dan log thi bao loi, giu nguyen tep da co."""
    goc_chua_co, yaml_chua_co = _tao_kho_tam(
        tmp_path / "chua_co",
        {
            "duong_dan": {
                "du_lieu_trung_gian": "ket_qua/trung.log",
                "tep_nhat_ky": "ket_qua/trung.log",
            }
        },
    )
    ma = chay.main(
        ["--giai-doan", "nap", "--cau-hinh", yaml_chua_co.name], thu_muc_goc=goc_chua_co
    )
    ket_qua_in = capsys.readouterr()
    assert ma == 1
    assert "[xong] nap" not in ket_qua_in.out
    assert "duong_dan.du_lieu_trung_gian" in ket_qua_in.err
    assert "duong_dan.tep_nhat_ky" in ket_qua_in.err
    assert not (goc_chua_co / "ket_qua" / "trung.log").exists()

    goc_da_co, yaml_da_co = _tao_kho_tam(
        tmp_path / "da_co",
        {
            "duong_dan": {
                "du_lieu_trung_gian": "ket_qua/da_co.txt",
                "tep_nhat_ky": "ket_qua/da_co.txt",
            }
        },
    )
    tep_da_co = goc_da_co / "ket_qua" / "da_co.txt"
    tep_da_co.parent.mkdir(parents=True, exist_ok=True)
    noi_dung_goc = b"du lieu cu khong duoc ghi de\n"
    tep_da_co.write_bytes(noi_dung_goc)

    ma_2 = chay.main(["--giai-doan", "nap", "--cau-hinh", yaml_da_co.name], thu_muc_goc=goc_da_co)
    ket_qua_in_2 = capsys.readouterr()
    assert ma_2 == 1
    assert "[xong] nap" not in ket_qua_in_2.out
    assert tep_da_co.read_bytes() == noi_dung_goc


def test_chay_chan_dau_ra_trung_tep_yaml(tmp_path, capsys):
    """Kiem tra CSV trung gian hoac log trung tep YAML dang dung thi giu nguyen YAML."""
    for khoa in ("du_lieu_trung_gian", "tep_nhat_ky"):
        thu_muc_thu = tmp_path / khoa
        goc, tep_yaml = _tao_kho_tam(
            thu_muc_thu,
            {
                "duong_dan": {
                    "tep_nhat_ky": "ket_qua/log_chua_tao.log",
                    khoa: "cau_hinh_tam.yaml",
                }
            },
        )
        bytes_yaml_truoc = tep_yaml.read_bytes()

        ma = chay.main(["--giai-doan", "nap", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
        ket_qua_in = capsys.readouterr()

        assert ma == 1
        assert "[xong] nap" not in ket_qua_in.out
        assert f"duong_dan.{khoa}" in ket_qua_in.err
        assert tep_yaml.read_bytes() == bytes_yaml_truoc
        assert not (goc / "ket_qua" / "log_chua_tao.log").exists()


def test_chay_bat_loi_ghi_tep_oserror(tmp_path, capsys):
    """Kiem tra OSError khi ghi CSV khong lo traceback, bao duong dan va khong in [xong]."""
    goc, tep_yaml = _tao_kho_tam(
        tmp_path,
        {"duong_dan": {"du_lieu_trung_gian": "da_ton_tai_tep/hop_nhat.csv"}},
    )
    (goc / "da_ton_tai_tep").write_text("tep can duong", encoding="utf-8")

    ma = chay.main(["--giai-doan", "nap", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
    ket_qua_in = capsys.readouterr()

    assert ma == 1
    assert "[xong]" not in ket_qua_in.out
    assert "Traceback" not in ket_qua_in.err
    assert "hop_nhat.csv" in ket_qua_in.err


def test_chay_giai_doan_cho_va_tham_so_sai(capsys):
    """Kiem tra tham so --giai-doan khong hop le thoat ma khac 0 va khong lo traceback."""
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(sys.path)
    tien_trinh = subprocess.run(
        [sys.executable, str(GOC_KHO / "chay.py"), "--giai-doan", "khong-hop-le"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert tien_trinh.returncode != 0
    assert "Traceback" not in tien_trinh.stderr


def test_chay_khong_lo_traceback_khi_loi_bat_ngo(tmp_path, monkeypatch, capsys):
    """Kiem tra ngoai le bat ngo van bi chan, bao ro tep va thoat ma 1."""
    goc, tep_yaml = _tao_kho_tam(tmp_path)

    def _gay_loi(self):
        raise RuntimeError("loi bat ngo khi ghep")

    monkeypatch.setattr(chay.BoHopNhat, "hop_nhat", _gay_loi)
    ma = chay.main(["--giai-doan", "nap", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
    ket_qua_in = capsys.readouterr()

    assert ma == 1
    assert "[xong]" not in ket_qua_in.out
    assert "Traceback" not in ket_qua_in.err
    assert "tep=" in ket_qua_in.err


def test_chay_bao_dung_tep_dau_vao_khi_thieu_cot(tmp_path, capsys):
    """Kiem tra lam-sach, phan-tich, bieu-do thieu cot bao dung tep CSV dau vao."""
    goc, tep_yaml = _tao_kho_tam(tmp_path, {"phan_tich": {"so_luong_toi_thieu_moi_nhom": 1}})
    tep_trung_gian = goc / "data" / "interim" / "nypl_hop_nhat.csv"
    tep_trung_gian.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"menu_item_id": [1]}).to_csv(tep_trung_gian, index=False)

    assert chay.main(["--giai-doan", "lam-sach", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc) == 1
    err_ls = capsys.readouterr().err
    assert "nypl_hop_nhat.csv" in err_ls
    assert "nypl_sach.csv" not in err_ls

    tep_sach = goc / "data" / "processed" / "nypl_sach.csv"
    tep_sach.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"menu_item_id": [1]}).to_csv(tep_sach, index=False)

    for gd, thu_muc_sai in (("phan-tich", "ket_qua/bang"), ("bieu-do", "ket_qua/hinh")):
        assert chay.main(["--giai-doan", gd, "--cau-hinh", tep_yaml.name], thu_muc_goc=goc) == 1
        err = capsys.readouterr().err
        assert "nypl_sach.csv" in err
        assert thu_muc_sai not in err


def test_chay_nhat_ky_ghi_moi_va_dung_duong_dan_tuong_doi(tmp_path, capsys):
    """Kiem tra nhat_ky.log ghi moi (khong don log cu) va khong chua duong dan tuyet doi."""
    goc, tep_yaml = _tao_kho_tam(tmp_path)
    tep_log = goc / "ket_qua" / "nhat_ky.log"
    tep_log.parent.mkdir(parents=True, exist_ok=True)
    tep_log.write_text("LOG_CU_CAN_BI_GHI_DE\n", encoding="utf-8")

    ma = chay.main(["--giai-doan", "nap", "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
    _ = capsys.readouterr()
    assert ma == 0

    noi_dung = tep_log.read_text(encoding="utf-8")
    assert "LOG_CU_CAN_BI_GHI_DE" not in noi_dung
    assert "thu_muc_raw=data/raw" in noi_dung
    assert "tep_ra=data/interim/nypl_hop_nhat.csv" in noi_dung
    assert str(goc) not in noi_dung


def test_chay_giu_ngay_chi_co_nam_khi_co_o_trong(tmp_path, capsys):
    """End-to-end nap->lam-sach->phan-tich giu duoc date chi co nam kem o trong."""
    goc, tep_yaml = _tao_kho_tam(tmp_path, {"phan_tich": {"so_luong_toi_thieu_moi_nhom": 1}})
    tep_menu = goc / "data" / "raw" / "Menu.csv"
    menu_df = pd.read_csv(tep_menu, dtype={"date": "string"})
    menu_df["date"] = ["1905", "1912", ""]
    menu_df.to_csv(tep_menu, index=False)

    for gd in ("nap", "lam-sach", "phan-tich"):
        ma = chay.main(["--giai-doan", gd, "--cau-hinh", tep_yaml.name], thu_muc_goc=goc)
        _ = capsys.readouterr()
        assert ma == 0

    sach = pd.read_csv(goc / "data" / "processed" / "nypl_sach.csv", dtype={"menu_date": "string"})
    ngay_1905 = sach.loc[sach["menu_id"] == 10, "menu_date"]
    ngay_1912 = sach.loc[sach["menu_id"] == 20, "menu_date"]
    ngay_trong = sach.loc[sach["menu_id"] == 30, "menu_date"]
    assert not ngay_1905.empty and ngay_1905.str.startswith("1905-").all()
    assert not ngay_1912.empty and ngay_1912.str.startswith("1912-").all()
    assert not ngay_trong.empty and ngay_trong.isna().all()

    b1 = pd.read_csv(goc / "ket_qua" / "bang" / "b1_gia_theo_thap_ky.csv")
    assert set(b1["thap_ky"]) == {1900, 1910}
