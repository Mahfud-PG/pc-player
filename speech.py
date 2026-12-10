# -*- coding: utf-8 -*-
"""Pengumuman pintasan PC Player lewat NVDA (nvdaControllerClient).

Pintasan yang bekerja tanpa suara membuat pengguna pembaca layar tidak tahu
apa yang baru terjadi. Modul ini memanggil NVDA secara langsung (bukan lewat
kotak dialog) supaya setiap tombol transport menjawab dengan hasilnya.

Dipakai oleh main.py:

    self.speaker = Speech()
    self.speaker.speak("Volume 55 persen", interrupt=True)

DLL dicari di beberapa lokasi agar tetap jalan saat dijalankan dari source,
dari folder dist, maupun dari PyInstaller (sys._MEIPASS). Kalau DLL tidak ada
atau NVDA tidak aktif, fungsi speak() hanya mengembalikan kode error dan tidak
pernah melempar exception ke pemanggil.
"""

import ctypes
import os
import sys
import time

LOG_ENV = "PC_PLAYER_SPEECH_LOG"
DLL_NAMES = ("nvdaControllerClient64.dll", "nvdaControllerClient32.dll")


def _candidate_dirs():
    """Folder yang mungkin memuat nvdaControllerClient*.dll, berurutan."""
    dirs = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        dirs.append(meipass)
        dirs.append(os.path.join(meipass, "assets"))
    here = os.path.dirname(os.path.abspath(__file__))
    dirs.append(here)
    dirs.append(os.path.join(here, "assets"))
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    dirs.append(exe_dir)
    dirs.append(os.path.join(exe_dir, "assets"))
    seen = set()
    unique = []
    for path in dirs:
        key = os.path.normcase(os.path.normpath(path))
        if key in seen or not os.path.isdir(path):
            continue
        seen.add(key)
        unique.append(path)
    return unique


class Speech:
    """Pembungkus tipis nvdaController_speakText dengan log diagnostik opsional."""

    def __init__(self, log_path=None):
        self.log_path = log_path or os.environ.get(LOG_ENV)
        self.dll_path = None
        self.last_text = ""
        self._dll = None
        self._load_done = False
        # Baris ini membuat laporan "tidak ada suara" bisa diperiksa: kalau log
        # tidak berisi init, aplikasi memang tidak pernah membuat Speech().
        self._log("init")

    # ------------------------------------------------------------------ log
    def _log(self, message):
        if not self.log_path:
            return
        try:
            with open(self.log_path, "a", encoding="utf-8") as handle:
                handle.write("%s %s\n" % (time.strftime("%H:%M:%S"), message))
        except Exception:
            pass

    # ------------------------------------------------------------------ dll
    def _load(self):
        if self._load_done:
            return self._dll
        self._load_done = True
        for folder in _candidate_dirs():
            for name in DLL_NAMES:
                path = os.path.join(folder, name)
                if not os.path.exists(path):
                    continue
                try:
                    dll = ctypes.WinDLL(path)
                    dll.nvdaController_testIfRunning.restype = ctypes.c_long
                    dll.nvdaController_speakText.argtypes = [ctypes.c_wchar_p]
                    dll.nvdaController_speakText.restype = ctypes.c_long
                    dll.nvdaController_cancelSpeech.restype = ctypes.c_long
                    self._dll = dll
                    self.dll_path = path
                    self._log("dll: %s" % path)
                    return dll
                except (OSError, AttributeError):
                    continue
        self._log("dll: tidak ditemukan")
        return None

    # ---------------------------------------------------------------- speech
    def speak(self, text, interrupt=False):
        """Ucapkan teks. Kode 0 berarti NVDA menerima; selain itu gagal senyap."""
        text = (text or "").strip()
        if not text:
            return 0
        self.last_text = text
        self._log("speak: %s" % text)
        dll = self._load()
        if dll is None:
            return -1
        try:
            if dll.nvdaController_testIfRunning() != 0:
                self._log("nvda: tidak berjalan")
                return -2
            if interrupt:
                dll.nvdaController_cancelSpeech()
            result = dll.nvdaController_speakText(text)
            self._log("nvda: result=%s" % result)
            return result
        except OSError:
            return -3

    def stop(self):
        dll = self._load()
        if dll is None:
            return -1
        try:
            return dll.nvdaController_cancelSpeech()
        except OSError:
            return -3
