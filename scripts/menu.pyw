"""Buka menu Isyara (launcher) dari folder repo, mode pengembang: data = folder repo ini.

Klik dua kali file ini, atau:  & "$HOME\.venvs\isyara\Scripts\pythonw.exe" scripts\menu.pyw
Di laptop tim, menu dibuka lewat ikon Isyara di Desktop (mulai.pyw dari installer).
"""
import _path  # noqa: F401

from isyara import launcher

launcher.main()
