"""Menu utama Isyara: semua fungsi lewat tombol, tanpa PowerShell.

Analogi web: launcher = halaman dashboard (frontend). Jendela kamera (rekam.py, jalankan.py)
dibuka sebagai PROSES TERPISAH, seperti membuka tab baru: kalau kamera bermasalah, menu utama
tetap hidup dan menampilkan pesan yang jelas. Latih model berjalan di thread latar supaya
jendela tidak "Not Responding".

Dibuat dengan Tkinter (bawaan Python): tidak menambah library.
"""
import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.font  # noqa: F401  (tk.font dipakai untuk tinggi baris tabel)
import zipfile
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from isyara import config, dataset, kosakata, lingkungan, model, pelatih, pembaruan, proses

LOG = lingkungan.siapkan_log()
SCRIPTS = lingkungan.PROGRAM / "scripts"
IKON = lingkungan.PROGRAM / "aset" / "isyara.ico"
TANPA_JENDELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)

HURUF_JUDUL = ("Segoe UI Semibold", 22)
HURUF_BESAR = ("Segoe UI Semibold", 15)
HURUF = ("Segoe UI", 11)
HURUF_KECIL = ("Segoe UI", 9)
HIJAU, BIRU, ABU, MERAH, KUNING_MUDA = "#1e8e3e", "#1a5fb4", "#5e5e5e", "#c01c28", "#fff4c2"
NAMA_SISTEM = {"sibi": "SIBI", "bisindo": "BISINDO"}
STATUS_TEKS = {"siap": "Siap", "kosong": "Belum direkam", "kurang": "Rekaman kurang",
               "latih": "Belum dilatih"}


# ---------------- bantuan umum ----------------

def info_model(sistem: str) -> dict | None:
    try:
        return model.muat(sistem)
    except FileNotFoundError:
        return None
    except Exception as e:  # model rusak / versi lama: dianggap belum ada, alasan dicatat
        LOG.warning("Model %s tidak bisa dimuat: %s", sistem, e)
        return None


def status_isyarat(baris: dict) -> str:
    if baris["di_model"]:
        return "siap"
    if baris["frame"] == 0:
        return "kosong"
    if baris["frame"] < config.MIN_FRAME_PER_ISYARAT:
        return "kurang"
    return "latih"


def nyala(t, aktif: bool):
    """Aktif/nonaktifkan tombol; tombol nonaktif dibuat pudar supaya jelas tidak bisa diklik."""
    t.config(state="normal" if aktif else "disabled", bg=t.warna if aktif else "#c9ced6")


def tombol(induk, teks, perintah, warna=BIRU, besar=False, **kw):
    t = tk.Button(induk, text=teks, command=perintah, bg=warna, fg="white", activebackground=warna,
                     activeforeground="white", disabledforeground="#f4f5f7", relief="flat", cursor="hand2",
                     font=HURUF_BESAR if besar else HURUF, padx=14, pady=10 if besar else 6, **kw)
    t.warna = warna
    return t


def pasang_ikon(jendela):
    try:
        if IKON.is_file():
            jendela.iconbitmap(str(IKON))
    except tk.TclError:
        pass


def tengahkan(jendela, induk=None):
    jendela.update_idletasks()
    w, h = jendela.winfo_width(), jendela.winfo_height()
    if induk is not None:
        x = induk.winfo_rootx() + (induk.winfo_width() - w) // 2
        y = induk.winfo_rooty() + (induk.winfo_height() - h) // 3
    else:
        x, y = (jendela.winfo_screenwidth() - w) // 2, (jendela.winfo_screenheight() - h) // 3
    jendela.geometry(f"+{max(x, 0)}+{max(y, 0)}")


class Tunggu(tk.Toplevel):
    """Jendela 'mohon tunggu' dengan progress bar, untuk pekerjaan di thread latar."""

    def __init__(self, induk, judul, pesan):
        super().__init__(induk)
        self.title(judul)
        pasang_ikon(self)
        self.resizable(False, False)
        self.transient(induk)
        self.protocol("WM_DELETE_WINDOW", lambda: None)  # tidak bisa ditutup saat bekerja
        self.pesan = tk.Label(self, text=pesan, font=HURUF, wraplength=380, justify="left")
        self.pesan.pack(padx=24, pady=(20, 10))
        self.bar = ttk.Progressbar(self, mode="indeterminate", length=380)
        self.bar.pack(padx=24, pady=(0, 22))
        self.bar.start(12)
        tengahkan(self, induk)
        self.grab_set()

    def ubah(self, pesan):
        self.pesan.config(text=pesan)


def kerjakan_latar(induk, judul, pesan, kerja, selesai, gagal):
    """Jalankan kerja() di thread latar + jendela tunggu. Lalu selesai(hasil) atau gagal(error) di thread Tk."""
    tunggu = Tunggu(induk, judul, pesan)
    hasil_q = queue.Queue()

    def pekerja():
        try:
            hasil_q.put(("ok", kerja(lambda p: hasil_q.put(("pesan", p)))))
        except Exception as e:  # diteruskan ke thread Tk
            LOG.exception("Gagal: %s", judul)
            hasil_q.put(("gagal", e))

    def cek():
        try:
            while True:
                jenis, isi = hasil_q.get_nowait()
                if jenis == "pesan":
                    tunggu.ubah(isi)
                    continue
                tunggu.grab_release()
                tunggu.destroy()
                (selesai if jenis == "ok" else gagal)(isi)
                return
        except queue.Empty:
            induk.after(150, cek)

    threading.Thread(target=pekerja, daemon=True).start()
    induk.after(150, cek)


# ---------------- menjalankan jendela kamera ----------------

class PeluncurKamera:
    """Menjalankan rekam.py / jalankan.py sebagai proses terpisah dan membaca hasilnya."""

    def __init__(self, app):
        self.app = app
        self.proses = None

    @property
    def sibuk(self) -> bool:
        return self.proses is not None and self.proses.poll() is None

    def jalankan(self, script: str, argumen: list, saat_selesai):
        if self.sibuk:
            messagebox.showinfo("Isyara", "Jendela kamera masih terbuka. Tutup dulu jendela kamera itu.",
                                parent=self.app.root)
            return
        config.LOG.mkdir(parents=True, exist_ok=True)
        path_hasil = config.LOG / f"hasil_{script}.json"
        path_hasil.unlink(missing_ok=True)
        perintah = [lingkungan.python_tanpa_konsol(), str(SCRIPTS / f"{script}.py"), *argumen,
                    "--hasil", str(path_hasil)]
        LOG.info("Jalankan: %s", perintah)
        log_script = open(config.LOG / f"{script}.log", "w", encoding="utf-8")
        self.proses = subprocess.Popen(perintah, stdout=log_script, stderr=subprocess.STDOUT,
                                       cwd=str(lingkungan.PROGRAM), creationflags=TANPA_JENDELA,
                                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.app.tampilkan_sibuk(True)
        mulai = time.time()

        def tunggu():
            if self.proses.poll() is None:
                self.app.root.after(400, tunggu)
                return
            log_script.close()
            kode = self.proses.returncode
            self.app.tampilkan_sibuk(False)
            hasil = proses.baca_hasil(path_hasil)
            LOG.info("%s selesai, kode %s, %.0f dtk, hasil %s", script, kode, time.time() - mulai, hasil)
            if not hasil:
                hasil = {"ok": kode == 0, "pesan": "Jendela kamera tertutup karena kesalahan yang tidak "
                         "terduga. Klik 'Laporan Masalah' lalu kirim filenya ke pembuat aplikasi."}
            if not hasil.get("ok"):
                messagebox.showerror("Isyara", hasil.get("pesan", "Terjadi kesalahan."), parent=self.app.root)
            saat_selesai(hasil)

        self.app.root.after(400, tunggu)


# ---------------- jendela Kelola Isyarat ----------------

class KelolaIsyarat(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Kelola Isyarat")
        pasang_ikon(self)
        self.sistem = tk.StringVar(value=app.sistem.get())

        atas = tk.Frame(self)
        atas.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(atas, text="Kelola Isyarat", font=HURUF_BESAR).pack(side="left")
        pilih = tk.Frame(atas)
        pilih.pack(side="right")
        tk.Label(pilih, text="Sistem:", font=HURUF).pack(side="left", padx=6)
        for s in dataset.SISTEM:
            tk.Radiobutton(pilih, text=NAMA_SISTEM[s], variable=self.sistem, value=s, font=HURUF,
                           command=self.segarkan, indicatoron=False, padx=14, pady=4,
                           selectcolor="#cfe0fc").pack(side="left", padx=2)

        tengah = tk.Frame(self)
        tengah.pack(fill="both", expand=True, padx=16)
        kolom = ("isyarat", "jenis", "rekaman", "perekam", "status")
        self.tabel = ttk.Treeview(tengah, columns=kolom, show="headings", selectmode="browse", height=15)
        for k, judul, lebar in [("isyarat", "Isyarat", 200), ("jenis", "Jenis", 90), ("rekaman", "Rekaman", 180),
                                ("perekam", "Perekam", 120), ("status", "Status", 130)]:
            self.tabel.heading(k, text=judul)
            self.tabel.column(k, width=lebar, anchor="w")
        gulir = ttk.Scrollbar(tengah, orient="vertical", command=self.tabel.yview)
        self.tabel.configure(yscrollcommand=gulir.set)
        self.tabel.tag_configure("kata", background="#eef4ff")
        self.tabel.tag_configure("perlu", foreground=MERAH)
        self.tabel.pack(side="left", fill="both", expand=True)
        gulir.pack(side="left", fill="y")
        self.tabel.bind("<<TreeviewSelect>>", lambda e: self.atur_tombol())

        samping = tk.Frame(tengah)
        samping.pack(side="left", fill="y", padx=(12, 0))
        self.t_tambah = tombol(samping, "+ Tambah Kata Baru", self.tambah_kata, HIJAU)
        self.t_ubah = tombol(samping, "Ubah Teks", self.ubah_teks)
        self.t_rekam = tombol(samping, "Tambah Rekaman", self.tambah_rekaman)
        self.t_ulang = tombol(samping, "Rekam Ulang", self.rekam_ulang)
        self.t_hapus = tombol(samping, "Hapus Kata", self.hapus_kata, MERAH)
        self.t_sampah = tombol(samping, "Sampah (Pulihkan)", self.buka_sampah, ABU)
        self.t_latih = tombol(samping, "Latih Ulang Model", self.latih, HIJAU)
        self.t_kembali = tombol(samping, "Kembalikan Model Lama", self.kembalikan_model, ABU)
        for i, t in enumerate([self.t_tambah, self.t_ubah, self.t_rekam, self.t_ulang, self.t_hapus,
                               self.t_sampah, self.t_latih, self.t_kembali]):
            t.pack(fill="x", pady=(14 if i in (6,) else 3, 3))

        self.pita = tk.Label(self, font=HURUF, anchor="w", justify="left", padx=12, pady=8)
        self.pita.pack(fill="x", padx=16, pady=(8, 4))
        tk.Label(self, text="Tips: pilih baris isyarat di tabel, lalu klik tombol di kanan. Huruf A-Z, SPASI, dan "
                 "HAPUS adalah bawaan (tidak bisa dihapus, tapi bisa direkam ulang).",
                 font=HURUF_KECIL, fg=ABU, wraplength=760, justify="left").pack(fill="x", padx=16, pady=(0, 12))
        self.segarkan()
        tengahkan(self, app.root)

    # --- data tabel ---
    def segarkan(self):
        sistem = self.sistem.get()
        info = info_model(sistem)
        kelas = info["model"].classes_ if info else []
        pilihan = self.terpilih_id()
        self.tabel.delete(*self.tabel.get_children())
        self.baris = {}
        perlu = 0
        for b in kosakata.daftar(sistem, kelas_model=kelas):
            self.baris[b["id"]] = b
            st = status_isyarat(b)
            perlu += st in ("latih",) or (st != "siap" and b["jenis"] == "kata")
            rekaman = f"{b['frame']} frame, {b['sesi']} sesi" if b["frame"] else "-"
            tag = ["kata"] if b["jenis"] == "kata" else []
            if st != "siap":
                tag.append("perlu")
            self.tabel.insert("", "end", iid=b["id"], values=(
                b["teks"], b["jenis"].capitalize(), rekaman, ", ".join(b["penanda"]) or "-", STATUS_TEKS[st]),
                tags=tag)
        if pilihan in self.baris:
            self.tabel.selection_set(pilihan)
            self.tabel.see(pilihan)
        if not info:
            self.pita.config(text=f"Model {NAMA_SISTEM[sistem]} belum ada. Rekam isyarat lalu klik Latih Ulang Model.",
                             bg=KUNING_MUDA)
        elif perlu:
            self.pita.config(text="Ada isyarat yang belum dikenali model (status merah). Rekam isyaratnya "
                                  "kalau belum, lalu klik Latih Ulang Model.", bg=KUNING_MUDA)
        else:
            akurasi = info.get("akurasi")
            teks_akurasi = f"{akurasi:.1%}" if akurasi is not None else "-"
            self.pita.config(text=f"Model {NAMA_SISTEM[sistem]} siap: {len(kelas)} isyarat, akurasi uji "
                                  f"{teks_akurasi} ({info.get('jenis_uji', '-')}), dilatih "
                                  f"{str(info.get('dibuat', '-')).replace('T', ' ')}.", bg="#e6f4ea")
        self.atur_tombol()
        self.app.segarkan_status()

    def terpilih_id(self):
        pilih = self.tabel.selection()
        return pilih[0] if pilih else None

    def atur_tombol(self):
        i = self.terpilih_id()
        ada = i is not None
        kata = ada and kosakata.jenis(i) == "kata"
        punya_rekaman = ada and self.baris.get(i, {}).get("frame", 0) > 0
        nyala(self.t_ubah, kata)
        nyala(self.t_hapus, kata)
        nyala(self.t_rekam, ada)
        nyala(self.t_ulang, punya_rekaman)

    def nama(self, i):
        return self.baris.get(i, {}).get("teks", i)

    # --- CRUD ---
    def tambah_kata(self):
        sistem = self.sistem.get()
        teks = simpledialog.askstring(
            "Tambah Kata Baru",
            f"Tulis kata atau kalimat untuk isyarat baru ({NAMA_SISTEM[sistem]}).\n"
            "Contoh: HALO, TERIMA KASIH, SELAMAT PAGI\n\n"
            "Catatan: hanya isyarat DIAM (pose tangan ditahan), bukan isyarat yang bergerak.",
            parent=self)
        if teks is None:
            return
        try:
            i = kosakata.tambah(sistem, teks)
        except ValueError as e:
            messagebox.showwarning("Tambah Kata", str(e), parent=self)
            return
        LOG.info("Tambah kata %s %s = %s", sistem, i, kosakata.teks(sistem, i))
        self.segarkan()
        self.tabel.selection_set(i)
        self.tabel.see(i)
        self.mulai_rekam(i, baru=True)

    def ubah_teks(self):
        i, sistem = self.terpilih_id(), self.sistem.get()
        teks = simpledialog.askstring("Ubah Teks", f"Teks baru untuk isyarat '{self.nama(i)}':\n"
                                      "(pose tidak berubah, tidak perlu rekam atau latih ulang)",
                                      initialvalue=self.nama(i), parent=self)
        if teks is None:
            return
        try:
            baru = kosakata.ubah_teks(sistem, i, teks)
        except ValueError as e:
            messagebox.showwarning("Ubah Teks", str(e), parent=self)
            return
        LOG.info("Ubah teks %s %s -> %s", sistem, i, baru)
        self.segarkan()

    def hapus_kata(self):
        i, sistem = self.terpilih_id(), self.sistem.get()
        if not messagebox.askyesno("Hapus Kata", f"Hapus isyarat '{self.nama(i)}'?\n\nRekamannya dipindah ke "
                                   "Sampah dan masih bisa dipulihkan. Setelah ini model dilatih ulang "
                                   "supaya isyarat ini tidak muncul lagi.", parent=self):
            return
        nama = self.nama(i)
        kosakata.hapus(sistem, i)
        LOG.info("Hapus kata %s %s (%s)", sistem, i, nama)
        self.segarkan()
        self.latih(alasan=f"'{nama}' sudah dipindah ke Sampah.")

    def buka_sampah(self):
        Sampah(self)

    # --- rekam ---
    def tambah_rekaman(self):
        self.mulai_rekam(self.terpilih_id())

    def rekam_ulang(self):
        i, sistem = self.terpilih_id(), self.sistem.get()
        if not messagebox.askyesno("Rekam Ulang", f"Rekam ulang '{self.nama(i)}'?\n\nRekaman lama baru dipindah "
                                   "ke arsip SETELAH rekaman baru berhasil disimpan. Kalau kamu membatalkan, "
                                   "rekaman lama tetap dipakai.", parent=self):
            return
        self.mulai_rekam(i, lama=kosakata.file_rekaman(sistem, i))

    def mulai_rekam(self, i, baru=False, lama=None):
        sistem = self.sistem.get()
        atur = DialogRekam(self, self.nama(i), sistem).hasil
        if not atur:
            if baru:
                self.tawarkan_hapus_kata_kosong(i)
            return
        argumen = ["--sistem", sistem, "--penanda", atur["penanda"], "--label", i,
                   "--sesi", str(atur["sesi"]), "--kamera", str(self.app.pengaturan["kamera"])]

        def selesai(hasil):
            jumlah = sum(hasil.get("tersimpan", {}).values()) if hasil.get("ok") else 0
            if jumlah and lama:
                n = kosakata.arsipkan_rekaman(sistem, i, hanya=lama)
                LOG.info("Rekam ulang %s %s: %s file lama diarsipkan", sistem, i, n)
            self.segarkan()
            if jumlah:
                self.latih(alasan=f"{jumlah} sesi rekaman '{self.nama(i)}' tersimpan.")
            elif baru:
                self.tawarkan_hapus_kata_kosong(i)

        self.app.peluncur.jalankan("rekam", argumen, selesai)

    def tawarkan_hapus_kata_kosong(self, i):
        sistem = self.sistem.get()
        if kosakata.file_rekaman(sistem, i):
            return
        if messagebox.askyesno("Kata belum direkam", f"Isyarat '{self.nama(i)}' belum punya rekaman.\n\n"
                               "Hapus lagi dari daftar? (Pilih No kalau mau merekamnya nanti.)", parent=self):
            kosakata.hapus(sistem, i)
            self.segarkan()

    # --- latih & model ---
    def latih(self, alasan: str = ""):
        sistem = self.sistem.get()
        pesan = (alasan + "\n\n" if alasan else "") + f"Melatih model {NAMA_SISTEM[sistem]}... (biasanya 10-60 detik)"
        kerjakan_latar(self, "Latih Ulang Model", pesan,
                       lambda kabar: pelatih.latih(sistem, catat=lambda t: kabar(pesan + "\n" + t)),
                       lambda hasil: HasilLatih(self, hasil),
                       lambda e: messagebox.showwarning(
                           "Latih Ulang Model", str(e) if isinstance(e, pelatih.KurangData)
                           else f"Gagal melatih: {e}", parent=self))

    def kembalikan_model(self):
        sistem = self.sistem.get()
        daftar = model.daftar_cadangan(sistem)
        if not daftar:
            messagebox.showinfo("Kembalikan Model Lama", "Belum ada model lama yang dicadangkan.", parent=self)
            return
        PilihCadangan(self, sistem, daftar)


class DialogRekam(tk.Toplevel):
    """Tanya siapa yang merekam dan berapa sesi, sebelum jendela kamera dibuka."""

    def __init__(self, kelola, nama, sistem):
        super().__init__(kelola)
        self.hasil = None
        self.title("Rekam Isyarat")
        pasang_ikon(self)
        self.resizable(False, False)
        self.transient(kelola)
        p = kelola.app.pengaturan
        tk.Label(self, text=f"Rekam isyarat: {nama}", font=HURUF_BESAR).grid(row=0, column=0, columnspan=2,
                                                                            sticky="w", padx=20, pady=(18, 8))
        tk.Label(self, text="Siapa yang merekam?", font=HURUF).grid(row=1, column=0, sticky="w", padx=20)
        self.penanda = ttk.Combobox(self, values=[f"S{n:02d}" for n in range(1, 21)], width=8, state="readonly",
                                    font=HURUF)
        self.penanda.set(p.get("penanda", "S01"))
        self.penanda.grid(row=1, column=1, sticky="w", padx=(0, 20), pady=4)
        tk.Label(self, text="Setiap orang punya nomor tetap (mis. Budi = S02). Pakai nomor yang SAMA setiap kali "
                 "orang yang sama merekam. Nama asli tidak disimpan.", font=HURUF_KECIL, fg=ABU,
                 wraplength=420, justify="left").grid(row=2, column=0, columnspan=2, sticky="w", padx=20)
        tk.Label(self, text="Jumlah sesi:", font=HURUF).grid(row=3, column=0, sticky="w", padx=20, pady=(10, 4))
        self.sesi = ttk.Spinbox(self, from_=1, to=6, width=6, font=HURUF, state="readonly")
        self.sesi.set(p.get("sesi", 3))
        self.sesi.grid(row=3, column=1, sticky="w", pady=(10, 4))
        tips = ("Cara merekam: bentuk pose, klik 'Rekam', tahan pose ±5 detik sambil sedikit digeser/diputar. "
                "Ulangi untuk setiap sesi (jarak dekat, sedang, jauh). Jendela kamera menutup sendiri setelah selesai, "
                "lalu model otomatis dilatih.")
        if sistem == "sibi":
            tips += "\n\nSIBI membaca SATU tangan. Untuk isyarat dua tangan, pakai sistem BISINDO."
        tk.Label(self, text=tips, font=HURUF_KECIL, wraplength=420, justify="left", bg=KUNING_MUDA,
                 padx=10, pady=8).grid(row=4, column=0, columnspan=2, sticky="we", padx=20, pady=10)
        bawah = tk.Frame(self)
        bawah.grid(row=5, column=0, columnspan=2, pady=(0, 18))
        tombol(bawah, "Buka Kamera & Rekam", self.ok, HIJAU).pack(side="left", padx=6)
        tombol(bawah, "Batal", self.destroy, ABU).pack(side="left", padx=6)
        tengahkan(self, kelola)
        self.grab_set()
        self.wait_window()

    def ok(self):
        self.hasil = {"penanda": self.penanda.get(), "sesi": int(self.sesi.get())}
        app = self.master.app
        app.pengaturan.update(penanda=self.hasil["penanda"], sesi=self.hasil["sesi"])
        lingkungan.simpan_pengaturan(app.pengaturan)
        self.destroy()


class HasilLatih(tk.Toplevel):
    """Tampilkan hasil uji, lalu pengguna memilih: pakai model baru atau batal."""

    def __init__(self, kelola, hasil):
        super().__init__(kelola)
        self.kelola, self.hasil = kelola, hasil
        sistem = hasil["sistem"]
        self.title("Hasil Latihan")
        pasang_ikon(self)
        self.resizable(False, False)
        self.transient(kelola)
        teks_kata = kosakata.peta_teks(sistem)
        tk.Label(self, text=f"Model {NAMA_SISTEM[sistem]} selesai dilatih", font=HURUF_BESAR).pack(
            anchor="w", padx=20, pady=(18, 6))
        tk.Label(self, text=f"{len(hasil['label'])} isyarat, {hasil['jumlah_frame']} frame, perekam "
                 f"{', '.join(hasil['penanda'])}", font=HURUF, fg=ABU).pack(anchor="w", padx=20)
        tk.Label(self, text="\n".join(pelatih.ringkas(hasil, teks_kata)), font=HURUF, justify="left",
                 wraplength=520).pack(anchor="w", padx=20, pady=10)
        lemah = pelatih.peringatan(hasil)
        if lemah:
            nama = ", ".join(teks_kata.get(l, l) for l in lemah)
            tk.Label(self, text=f"Perhatian: {nama} sering salah dikenali. Biasanya karena posenya mirip isyarat "
                     "lain. Coba Rekam Ulang dengan bentuk yang lebih jelas berbeda.", font=HURUF, bg=KUNING_MUDA,
                     wraplength=520, justify="left", padx=10, pady=8).pack(fill="x", padx=20, pady=(0, 10))
        if hasil["uji"]["akurasi"] is not None and "1 orang" in hasil["uji"]["jenis_uji"]:
            tk.Label(self, text="Angka ini dari 1 orang perekam, jadi masih optimis. Akurasi untuk orang lain "
                     "biasanya lebih rendah; rekam dengan beberapa orang supaya lebih akurat.",
                     font=HURUF_KECIL, fg=ABU, wraplength=520, justify="left").pack(anchor="w", padx=20)
        bawah = tk.Frame(self)
        bawah.pack(pady=18)
        tombol(bawah, "Pakai Model Baru", self.pakai, HIJAU).pack(side="left", padx=6)
        tombol(bawah, "Batal (tetap model lama)", self.destroy, ABU).pack(side="left", padx=6)
        tengahkan(self, kelola)
        self.grab_set()

    def pakai(self):
        path = pelatih.simpan(self.hasil, catat=LOG.info)
        LOG.info("Model baru dipakai: %s", path)
        self.destroy()
        self.kelola.segarkan()
        messagebox.showinfo("Isyara", "Model baru sudah dipakai. Model lama disimpan sebagai cadangan.",
                            parent=self.kelola)


class PilihCadangan(tk.Toplevel):
    def __init__(self, kelola, sistem, daftar):
        super().__init__(kelola)
        self.kelola, self.sistem, self.daftar = kelola, sistem, daftar
        self.title("Kembalikan Model Lama")
        pasang_ikon(self)
        self.transient(kelola)
        tk.Label(self, text="Pilih model lama yang mau dipakai lagi:", font=HURUF).pack(anchor="w", padx=20, pady=(16, 6))
        self.kotak = tk.Listbox(self, font=HURUF, width=60, height=min(len(daftar), 6))
        for p in daftar:
            try:
                info = model.muat(sistem, p)
                akurasi = info.get("akurasi")
                teks = (f"Dilatih {str(info.get('dibuat', '-')).replace('T', ' ')} - "
                        f"{len(info['model'].classes_)} isyarat, akurasi "
                        f"{f'{akurasi:.1%}' if akurasi is not None else '-'}")
            except Exception:
                teks = f"{p.name} (tidak cocok dengan versi program ini)"
            self.kotak.insert("end", teks)
        self.kotak.pack(padx=20)
        self.kotak.selection_set(0)
        bawah = tk.Frame(self)
        bawah.pack(pady=14)
        tombol(bawah, "Pakai Model Ini", self.pakai, HIJAU).pack(side="left", padx=6)
        tombol(bawah, "Batal", self.destroy, ABU).pack(side="left", padx=6)
        tengahkan(self, kelola)
        self.grab_set()

    def pakai(self):
        pilih = self.kotak.curselection()
        if not pilih:
            return
        try:
            model.pulihkan_cadangan(self.sistem, self.daftar[pilih[0]])
        except Exception as e:
            messagebox.showerror("Kembalikan Model Lama", f"Model itu tidak bisa dipakai: {e}", parent=self)
            return
        LOG.info("Model %s dipulihkan dari %s", self.sistem, self.daftar[pilih[0]])
        self.destroy()
        self.kelola.segarkan()
        messagebox.showinfo("Isyara", "Model lama sudah dipakai lagi.", parent=self.kelola)


class Sampah(tk.Toplevel):
    def __init__(self, kelola):
        super().__init__(kelola)
        self.kelola = kelola
        self.sistem = kelola.sistem.get()
        self.title(f"Sampah {NAMA_SISTEM[self.sistem]}")
        pasang_ikon(self)
        self.transient(kelola)
        self.isi = kosakata.daftar_sampah(self.sistem)
        if not self.isi:
            tk.Label(self, text="Sampah kosong.", font=HURUF).pack(padx=40, pady=30)
            tombol(self, "Tutup", self.destroy, ABU).pack(pady=(0, 16))
        else:
            tk.Label(self, text="Isyarat yang pernah dihapus:", font=HURUF).pack(anchor="w", padx=20, pady=(16, 6))
            self.kotak = tk.Listbox(self, font=HURUF, width=45, height=min(len(self.isi), 8))
            for s in self.isi:
                self.kotak.insert("end", f"{s['teks']}   (dihapus {s['dihapus']})")
            self.kotak.pack(padx=20)
            self.kotak.selection_set(0)
            bawah = tk.Frame(self)
            bawah.pack(pady=14)
            tombol(bawah, "Pulihkan", self.pulihkan, HIJAU).pack(side="left", padx=6)
            tombol(bawah, "Tutup", self.destroy, ABU).pack(side="left", padx=6)
        tengahkan(self, kelola)
        self.grab_set()

    def pulihkan(self):
        pilih = self.kotak.curselection()
        if not pilih:
            return
        s = self.isi[pilih[0]]
        try:
            kosakata.pulihkan(self.sistem, s["nama"])
        except ValueError as e:
            messagebox.showwarning("Pulihkan", f"{e}\nUbah dulu teks kata yang sama, lalu coba lagi.", parent=self)
            return
        LOG.info("Pulihkan %s %s", self.sistem, s["nama"])
        self.destroy()
        self.kelola.segarkan()
        self.kelola.latih(alasan=f"'{s['teks']}' dipulihkan dari Sampah.")


# ---------------- Cek Laptop & Pengaturan ----------------

def coba_kamera(indeks: int) -> str:
    """'' kalau kamera bisa dipakai, selain itu pesan masalahnya."""
    import cv2
    from isyara.kamera import buka_kamera
    try:
        cap = buka_kamera(indeks)
    except RuntimeError:
        return "tidak bisa dibuka (dipakai aplikasi lain, atau nomor kamera salah)"
    try:
        for _ in range(5):  # beberapa frame pertama kadang kosong
            ok, frame = cap.read()
            if ok and frame is not None:
                return ""
            time.sleep(0.1)
        return "terbuka, tapi tidak mengirim gambar"
    finally:
        cap.release()
        cv2.destroyAllWindows()


class CekLaptop(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Cek Laptop")
        pasang_ikon(self)
        self.resizable(False, False)
        tk.Label(self, text="Cek Laptop", font=HURUF_BESAR).pack(anchor="w", padx=20, pady=(16, 4))
        self.kotak = tk.Frame(self)
        self.kotak.pack(fill="x", padx=20)
        bawah = tk.Frame(self)
        bawah.pack(pady=16)
        tombol(bawah, "Tes Kamera (lihat gambar)", self.tes_kamera).pack(side="left", padx=5)
        tombol(bawah, "Pengaturan Suara Windows", lambda: os.startfile("ms-settings:speech"), ABU).pack(side="left", padx=5)
        tombol(bawah, "Tutup", self.destroy, ABU).pack(side="left", padx=5)
        tengahkan(self, app.root)
        kerjakan_latar(self, "Cek Laptop", "Memeriksa kamera, model, dan suara...", self.periksa, self.tampilkan,
                       lambda e: messagebox.showerror("Cek Laptop", str(e), parent=self))

    def periksa(self, kabar):
        from isyara import suara
        kamera = self.app.pengaturan["kamera"]
        hasil = []
        masalah = coba_kamera(kamera)
        hasil.append(("Kamera", not masalah, f"Kamera nomor {kamera} siap." if not masalah else
                      f"Kamera nomor {kamera} {masalah}. Tutup Zoom/Meet/WA, atau ganti nomor kamera di Pengaturan."))
        for s in dataset.SISTEM:
            info = info_model(s)
            hasil.append((f"Model {NAMA_SISTEM[s]}", info is not None,
                          f"{len(info['model'].classes_)} isyarat siap dipakai." if info else
                          "Belum ada. Buka Kelola Isyarat, rekam, lalu Latih Ulang Model."))
        ada = suara.ada_suara_indonesia()
        hasil.append(("Suara Indonesia", ada, "Terpasang: kata baru bisa diucapkan." if ada else
                      "Belum terpasang. Huruf tetap bersuara (file bawaan), tapi kata baru tidak. Pasang lewat "
                      "Pengaturan Suara Windows > Add voices > Indonesian."))
        info = lingkungan.info_sistem()
        ruang = info.get("ruang_kosong_gb", 99)
        hasil.append(("Ruang penyimpanan", ruang >= 1, f"Sisa {ruang} GB."))
        hasil.append(("Versi Isyara", True, f"{lingkungan.VERSI}. Data disimpan di {config.DATA}"))
        LOG.info("Cek laptop: %s", hasil)
        return hasil

    def tampilkan(self, hasil):
        for i, (nama, ok, pesan) in enumerate(hasil):
            tk.Label(self.kotak, text="OK" if ok else "!", font=HURUF_BESAR, fg=HIJAU if ok else MERAH, width=3
                     ).grid(row=i, column=0, sticky="n", pady=4)
            tk.Label(self.kotak, text=nama, font=("Segoe UI Semibold", 11)).grid(row=i, column=1, sticky="nw", pady=6)
            tk.Label(self.kotak, text=pesan, font=HURUF, wraplength=420, justify="left").grid(
                row=i, column=2, sticky="w", padx=10, pady=6)

    def tes_kamera(self):
        self.app.peluncur.jalankan("cek_kamera", ["--kamera", str(self.app.pengaturan["kamera"])], lambda h: None)


class Pengaturan(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Pengaturan")
        pasang_ikon(self)
        self.resizable(False, False)
        self.transient(app.root)
        p = app.pengaturan
        tk.Label(self, text="Pengaturan", font=HURUF_BESAR).grid(row=0, column=0, columnspan=3, sticky="w",
                                                                padx=20, pady=(16, 10))
        tk.Label(self, text="Nomor kamera:", font=HURUF).grid(row=1, column=0, sticky="w", padx=20)
        self.kamera = ttk.Combobox(self, values=["0", "1", "2", "3"], width=5, state="readonly", font=HURUF)
        self.kamera.set(str(p["kamera"]))
        self.kamera.grid(row=1, column=1, sticky="w")
        tombol(self, "Coba", self.coba, ABU).grid(row=1, column=2, padx=(8, 20))
        self.info_kamera = tk.Label(self, text="0 = kamera bawaan laptop. 1, 2 = kamera USB tambahan.",
                                    font=HURUF_KECIL, fg=ABU)
        self.info_kamera.grid(row=2, column=0, columnspan=3, sticky="w", padx=20)
        self.suara = tk.BooleanVar(value=p["suara"])
        self.penuh = tk.BooleanVar(value=p["layar_penuh"])
        tk.Checkbutton(self, text="Suara nyala saat mulai", variable=self.suara, font=HURUF).grid(
            row=3, column=0, columnspan=3, sticky="w", padx=16, pady=(12, 0))
        tk.Checkbutton(self, text="Langsung layar penuh saat mulai (untuk demo)", variable=self.penuh,
                       font=HURUF).grid(row=4, column=0, columnspan=3, sticky="w", padx=16)
        bawah = tk.Frame(self)
        bawah.grid(row=5, column=0, columnspan=3, pady=16)
        tombol(bawah, "Simpan", self.simpan, HIJAU).pack(side="left", padx=6)
        tombol(bawah, "Batal", self.destroy, ABU).pack(side="left", padx=6)
        tengahkan(self, app.root)
        self.grab_set()

    def coba(self):
        n = int(self.kamera.get())
        self.info_kamera.config(text=f"Mencoba kamera {n}...", fg=ABU)
        self.update_idletasks()
        masalah = coba_kamera(n)
        self.info_kamera.config(text=f"Kamera {n}: bisa dipakai." if not masalah else f"Kamera {n}: {masalah}.",
                                fg=HIJAU if not masalah else MERAH)

    def simpan(self):
        self.app.pengaturan.update(kamera=int(self.kamera.get()), suara=self.suara.get(),
                                   layar_penuh=self.penuh.get())
        lingkungan.simpan_pengaturan(self.app.pengaturan)
        LOG.info("Pengaturan disimpan: %s", self.app.pengaturan)
        self.destroy()


# ---------------- Laporan masalah ----------------

def buat_laporan() -> Path:
    """ZIP berisi log, pengaturan, kosakata, ringkasan data & model. Tanpa rekaman dan tanpa nama."""
    tujuan = lingkungan.folder_desktop() / f"Laporan-Isyara-{datetime.now():%Y%m%d-%H%M}.zip"
    with zipfile.ZipFile(tujuan, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("info_laptop.json", json.dumps(lingkungan.info_sistem(), indent=2))
        if config.LOG.is_dir():
            for f in config.LOG.glob("*"):
                if f.is_file():
                    z.write(f, f"log/{f.name}")
        if lingkungan.PENGATURAN.is_file():
            z.write(lingkungan.PENGATURAN, "pengaturan.json")
        ringkas = {}
        for s in dataset.SISTEM:
            info = info_model(s)
            ringkas[s] = {
                "kosakata": kosakata.muat(s), "rekaman": dataset.ringkasan(s),
                "model": None if not info else {k: info.get(k) for k in ("dibuat", "akurasi", "jenis_uji",
                                                                         "penanda", "jumlah_frame", "versi_fitur")}
                | {"isyarat": [str(c) for c in info["model"].classes_]},
            }
            if kosakata.path_kosakata(s).is_file():
                z.write(kosakata.path_kosakata(s), f"kosakata_{s}.json")
        z.writestr("ringkasan_data.json", json.dumps(ringkas, indent=2, default=str))
    return tujuan


# ---------------- jendela utama ----------------

class Aplikasi:
    def __init__(self):
        self.pengaturan = lingkungan.muat_pengaturan()
        self.root = tk.Tk()
        self.root.title("Isyara")
        pasang_ikon(self.root)
        self.root.resizable(False, False)
        self.root.configure(padx=26, pady=20)
        gaya = ttk.Style(self.root)
        tinggi_baris = tk.font.Font(font=HURUF).metrics("linespace")
        gaya.configure("Treeview", font=HURUF, rowheight=int(tinggi_baris * 1.45))
        gaya.configure("Treeview.Heading", font=("Segoe UI Semibold", 10))
        self.peluncur = PeluncurKamera(self)
        self.sistem = tk.StringVar(value=self.pengaturan.get("sistem", "sibi"))

        tk.Label(self.root, text="Isyara", font=HURUF_JUDUL).grid(row=0, column=0, sticky="w")
        tk.Label(self.root, text=f"versi {lingkungan.VERSI}", font=HURUF_KECIL, fg=ABU).grid(row=0, column=1, sticky="e")
        tk.Label(self.root, text="Pose tangan di depan kamera jadi subtitle dan suara.", font=HURUF, fg=ABU).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 14))

        mode = tk.Frame(self.root)
        mode.grid(row=2, column=0, columnspan=2, sticky="w")
        tk.Label(mode, text="Bahasa isyarat:", font=HURUF).pack(side="left", padx=(0, 8))
        self.pilih_sistem = {}
        for s in dataset.SISTEM:
            b = tk.Radiobutton(mode, text=NAMA_SISTEM[s], variable=self.sistem, value=s, font=HURUF_BESAR,
                               indicatoron=False, padx=18, pady=4, selectcolor="#cfe0fc", command=self.ganti_sistem)
            b.pack(side="left", padx=3)
            self.pilih_sistem[s] = b

        self.t_mulai = tombol(self.root, "MULAI ISYARA", self.mulai, HIJAU, besar=True)
        self.t_mulai.grid(row=3, column=0, columnspan=2, sticky="we", pady=(12, 4))
        self.sibuk = tk.Label(self.root, text="", font=HURUF, fg=BIRU, wraplength=420, justify="left")
        self.sibuk.grid(row=4, column=0, columnspan=2, sticky="w")

        grid = tk.Frame(self.root)
        grid.grid(row=5, column=0, columnspan=2, sticky="we", pady=(10, 0))
        grid.columnconfigure((0, 1), weight=1, uniform="a")
        isi = [("Kelola Isyarat", lambda: KelolaIsyarat(self), BIRU),
               ("Cek Laptop", lambda: CekLaptop(self), BIRU),
               ("Pengaturan", lambda: Pengaturan(self), ABU),
               ("Panduan", self.panduan, ABU),
               ("Perbarui Aplikasi", self.perbarui, ABU),
               ("Laporan Masalah", self.laporan, ABU)]
        self.t_menu = []
        for n, (teks, perintah, warna) in enumerate(isi):
            t = tombol(grid, teks, perintah, warna)
            t.grid(row=n // 2, column=n % 2, sticky="we", padx=3, pady=3)
            self.t_menu.append(t)

        self.status = tk.Label(self.root, text="", font=HURUF_KECIL, fg=ABU, justify="left", wraplength=440)
        self.status.grid(row=6, column=0, columnspan=2, sticky="w", pady=(14, 0))
        self.segarkan_status()
        tengahkan(self.root)
        self.root.protocol("WM_DELETE_WINDOW", self.tutup)

    def segarkan_status(self):
        baris, ada_model = [], False
        for s in dataset.SISTEM:
            info = info_model(s)
            if info:
                ada_model = True
                kata = sum(1 for c in info["model"].classes_ if kosakata.jenis(str(c)) == "kata")
                baris.append(f"{NAMA_SISTEM[s]}: siap ({len(info['model'].classes_)} isyarat"
                             + (f", {kata} kata" if kata else "") + ")")
                self.pilih_sistem[s].config(state="normal")
            else:
                baris.append(f"{NAMA_SISTEM[s]}: belum dilatih")
                self.pilih_sistem[s].config(state="disabled")
                if self.sistem.get() == s:
                    self.sistem.set(next((x for x in dataset.SISTEM if info_model(x)), s))
        nyala(self.t_mulai, ada_model and not self.peluncur.sibuk)
        self.status.config(text="   |   ".join(baris) + f"\nData: {config.DATA}")

    def ganti_sistem(self):
        self.pengaturan["sistem"] = self.sistem.get()
        lingkungan.simpan_pengaturan(self.pengaturan)

    def tampilkan_sibuk(self, sibuk: bool):
        self.sibuk.config(text="Jendela kamera sedang dibuka... tunggu 10-30 detik. Tutup jendela kamera "
                               "(tombol Keluar/Selesai) untuk kembali ke sini." if sibuk else "")
        nyala(self.t_mulai, not sibuk)
        if not sibuk:
            self.segarkan_status()
            for w in self.root.winfo_children():
                if isinstance(w, KelolaIsyarat):
                    w.segarkan()

    def mulai(self):
        argumen = ["--sistem", self.sistem.get(), "--kamera", str(self.pengaturan["kamera"])]
        if not self.pengaturan["suara"]:
            argumen.append("--tanpa-suara")
        if self.pengaturan["layar_penuh"]:
            argumen.append("--layar-penuh")
        self.peluncur.jalankan("jalankan", argumen, lambda hasil: None)

    def panduan(self):
        for nama in ("PANDUAN.html", "GUIDELINE.md", "README.md"):
            path = lingkungan.PROGRAM / nama
            if path.is_file():
                os.startfile(path)
                return
        messagebox.showinfo("Panduan", "File panduan tidak ditemukan.", parent=self.root)

    def perbarui(self):
        if not lingkungan.terpasang():
            messagebox.showinfo("Perbarui Aplikasi", "Ini versi pengembang (dijalankan dari folder repo). "
                                "Pembaruan hanya untuk aplikasi yang dipasang lewat installer.", parent=self.root)
            return
        PerbaruiAplikasi(self)

    def laporan(self):
        try:
            path = buat_laporan()
        except Exception as e:
            LOG.exception("Laporan gagal")
            messagebox.showerror("Laporan Masalah", f"Gagal membuat laporan: {e}", parent=self.root)
            return
        LOG.info("Laporan dibuat: %s", path)
        subprocess.Popen(["explorer", "/select,", str(path)])
        messagebox.showinfo("Laporan Masalah", f"File laporan sudah dibuat di Desktop:\n{path.name}\n\n"
                            "Kirim file ini ke pembuat aplikasi (mis. lewat WhatsApp). File ini tidak berisi "
                            "rekaman video atau nama orang.", parent=self.root)

    def tutup(self):
        if self.peluncur.sibuk:
            messagebox.showinfo("Isyara", "Tutup dulu jendela kamera, baru tutup menu ini.", parent=self.root)
            return
        self.root.destroy()


class PerbaruiAplikasi(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Perbarui Aplikasi")
        pasang_ikon(self)
        self.resizable(False, False)
        self.transient(app.root)
        rumah = lingkungan.RUMAH
        tk.Label(self, text=f"Versi sekarang: {lingkungan.VERSI}", font=HURUF_BESAR).pack(anchor="w", padx=20, pady=(16, 4))
        tk.Label(self, text="Rekaman, model, dan kata buatanmu TIDAK ikut berubah saat aplikasi diperbarui.",
                 font=HURUF, fg=ABU, wraplength=440, justify="left").pack(anchor="w", padx=20)
        bawah = tk.Frame(self)
        bawah.pack(pady=16, padx=20, fill="x")
        t = tombol(bawah, "Cek Pembaruan Lewat Internet", self.internet, HIJAU)
        t.pack(fill="x", pady=3)
        if not pembaruan.url_manifest(rumah):
            nyala(t, False)
        tombol(bawah, "Perbarui dari File (ZIP kiriman)", self.dari_file).pack(fill="x", pady=3)
        if (rumah / "sebelumnya.txt").is_file():
            tombol(bawah, "Kembali ke Versi Sebelumnya", self.kembali, ABU).pack(fill="x", pady=3)
        tombol(bawah, "Tutup", self.destroy, ABU).pack(fill="x", pady=(12, 0))
        tengahkan(self, app.root)
        self.grab_set()

    def _selesai(self, versi):
        if versi is None:
            messagebox.showinfo("Perbarui Aplikasi", "Aplikasi sudah versi terbaru.", parent=self)
            return
        LOG.info("Diperbarui ke versi %s", versi)
        messagebox.showinfo("Perbarui Aplikasi", f"Berhasil diperbarui ke versi {versi}.\n\nIsyara akan dibuka ulang.",
                            parent=self)
        mulai_ulang()

    def _gagal(self, e):
        messagebox.showerror("Perbarui Aplikasi", str(e), parent=self)

    def internet(self):
        kerjakan_latar(self, "Perbarui Aplikasi", "Mengecek dan mengunduh pembaruan...",
                       lambda kabar: pembaruan.perbarui_dari_internet(
                           lingkungan.RUMAH, lambda p: kabar(f"Mengunduh pembaruan... {p:.0f}%")),
                       self._selesai, self._gagal)

    def dari_file(self):
        path = filedialog.askopenfilename(parent=self, title="Pilih file pembaruan Isyara",
                                          filetypes=[("Paket pembaruan Isyara", "*.zip")])
        if not path:
            return
        kerjakan_latar(self, "Perbarui Aplikasi", "Memasang pembaruan...",
                       lambda kabar: pembaruan.pasang_zip(Path(path), lingkungan.RUMAH), self._selesai, self._gagal)

    def kembali(self):
        try:
            versi = pembaruan.kembali_ke_sebelumnya(lingkungan.RUMAH)
        except pembaruan.GagalPerbarui as e:
            self._gagal(e)
            return
        messagebox.showinfo("Perbarui Aplikasi", f"Kembali ke versi {versi}. Isyara akan dibuka ulang.", parent=self)
        mulai_ulang()


def mulai_ulang():
    """Tutup launcher lalu buka lagi lewat mulai.pyw (versi aktif yang baru)."""
    mulai = lingkungan.RUMAH / "mulai.pyw"
    subprocess.Popen([lingkungan.python_tanpa_konsol(), str(mulai)], cwd=str(lingkungan.RUMAH),
                     creationflags=TANPA_JENDELA)
    os._exit(0)


def sudah_terbuka() -> bool:
    """Cegah dua menu Isyara terbuka bersamaan (dua-duanya akan berebut kamera)."""
    if not sys.platform.startswith("win"):
        return False
    ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\IsyaraLauncher")
    return ctypes.windll.kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def main():
    try:  # tulisan tajam di layar dengan skala 125%/150%
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    if sudah_terbuka():
        r = tk.Tk()
        r.withdraw()
        messagebox.showinfo("Isyara", "Isyara sudah terbuka. Cek jendela Isyara di taskbar.")
        return
    LOG.info("=== Isyara %s mulai (terpasang=%s, data=%s) ===", lingkungan.VERSI, lingkungan.terpasang(), config.DATA)
    disalin = lingkungan.siapkan_data()
    if disalin:
        LOG.info("Data bawaan disalin: %s", disalin)
    app = Aplikasi()
    app.root.mainloop()


if __name__ == "__main__":
    main()
