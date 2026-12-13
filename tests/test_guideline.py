"""Menjaga GUIDELINE.md tetap sesuai kode.

Setiap blok kode di GUIDELINE yang diawali '# Sumber: <file>' harus sama persis
(baris per baris, berurutan) dengan file aslinya. Kalau kode berubah, test ini gagal,
dan itu tanda GUIDELINE wajib diperbarui.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUIDE = (ROOT / "GUIDELINE.md").read_text(encoding="utf-8")
BLOK = re.findall(r"```python\n# Sumber: (\S+)\n(.*?)```", GUIDE, re.S)


def test_ada_blok_kode():
    assert len(BLOK) >= 10


@pytest.mark.parametrize("sumber,isi", BLOK, ids=[f"{i}:{s}" for i, (s, _) in enumerate(BLOK)])
def test_kode_di_guideline_sama_dengan_file(sumber, isi):
    asli = (ROOT / sumber).read_text(encoding="utf-8").splitlines()
    pos = 0
    for baris in (b for b in isi.splitlines() if b.strip()):
        assert baris in asli[pos:], f"GUIDELINE tidak cocok dengan {sumber}: {baris!r}"
        pos = asli.index(baris, pos) + 1


def test_script_yang_disebut_ada():
    for nama in set(re.findall(r"scripts\\(\w+\.pyw?)\b", GUIDE)):
        assert (ROOT / "scripts" / nama).is_file(), nama
