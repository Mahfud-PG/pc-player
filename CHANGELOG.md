## Versi 2.1.2 (Pembaruan Otomatis)
- **Pembaruan otomatis penuh**: aplikasi memeriksa rilis GitHub saat dibuka, mengunduh pembaruan di latar belakang tanpa merebut fokus, lalu memasangnya otomatis saat PC Player ditutup.
- **Control+U**: memasang pembaruan yang sudah diunduh dan memulai ulang aplikasi segera.
- **Pilihan di menu**: item "Pembaruan Otomatis" (bisa dicentang) untuk menyalakan atau mematikan fitur; pilihan disimpan di pengaturan.
- **Pemeriksaan versi lebih akurat**: perbandingan angka versi (2.1.10 lebih baru dari 2.1.9), menolak draf dan pra-rilis, serta memilih aset `.exe` yang benar.
- **Keamanan unduhan**: berkas divalidasi harus executable PE (MZ) dan berukuran wajar sebelum dipasang; unduhan rusak dibuang.
- **Pemasangan lebih andal**: skrip pembaruan menunggu proses lama benar-benar berhenti sebelum menimpa berkas, bukan sekadar menunggu dua detik.
- **Pengumuman suara NVDA**: seluruh pintasan transport, termasuk daftar pintasan (H) dan status pembaruan, diucapkan dalam bahasa aplikasi.
- **Repeat bertahan**: status ulangi lagu tidak lagi mati saat berganti lagu atau membuka ulang aplikasi.

## Versi 2.1.1
- Perbaikan transisi fade in/out, pemulihan pemutaran BASS, dan peluncur pembaruan.

## Versi 2.0.0 (Python Asli)
- **Rombak Total**: Beralih dari teknologi web (Electron) ke aplikasi Windows murni menggunakan Python dan PyQt6.
- **Perbaikan Masalah**: Mengatasi masalah *drag and drop* yang gagal karena kendala URL pada sistem lama.
- **Klik Kanan Cerdas**: Menambahkan menu *context* (Klik Kanan) pada aplikasi untuk:
  1. Mengganti tema (Gelap / Terang).
  2. Beralih ke layar penuh (khusus video).
  3. Mendaftarkan aplikasi ke Windows sebagai pemutar utama (Open With).
- **Desain Baru**: Antarmuka QSS bergaya elegan layaknya aplikasi profesional.
- **Multimedia Utuh**: Dukungan putar video (.mp4, .webm) dengan layar terpisah yang otomatis muncul, dan tentu saja semua format audio (.mp3, .wav, .flac, .opus, dll).

## Versi 1.0.0 (Ditinggalkan)
- *Eksperimen awal menggunakan Electron, ditinggalkan karena kurangnya integrasi dengan sistem operasi Windows.*
