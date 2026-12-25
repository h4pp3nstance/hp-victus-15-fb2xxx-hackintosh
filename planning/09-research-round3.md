# 09 — Research round 3 (24 Des 2026, sambil shrink berjalan)

## 1. Video decode VCN: belum jalan (konfirmasi kuat)

- Repo MECHREVO WUJIE14XA (8745HS+780M) menyatakan kekurangan umum semua
  solusi 780M+nullarc: tidak ada hardware video decode (VCN belum didriver,
  HEVC/H.264 soft-decode CPU), USB4 mati, Photo Booth bisa hitam/terbalik,
  jalur screenshot/screen-recording belum diimplementasikan, eksternal
  4K60 tidak bisa (pixel clock maks 340 MHz).
- Repo Chuwi AuBox 8745HS: "VCN-capable kernel driver included, VCN
  bring-up and hardware decoding still pending".
- Klaim VCN jalan di repo Lecoo (vcnboot) adalah outlier; perlakukan decode
  hardware sebagai TIDAK tersedia sampai terbukti di mesin kita (M5+).

## 2. NullMoth + RTX 3050 (non-Ti) + Tahoe: bermasalah

- Issue #507: RTX 3050 di Tahoe 26.7.1 dengan NullMoth 2.7.2 kembali 1 FPS
  (Heaven slideshow), padahal Sequoia 15.8.1 normal.
- Issue #557 (RTX 3050, Tahoe 26.7.1, driver 2.9): ikon yang sudah ter-render
  "lupa", menu aplikasi transparan, window tidak stabil.
- Issue #372: RTX 3050 (Yeston) tanpa akselerasi sama sekali.
Implikasi: M6b (HDMI via NullMoth) sangat mungkin gagal/ditinggalkan untuk
3050 non-Ti kita — sesuai kriteria doc 02 bahwa abandon M6b = hasil sukses
bila M5 stabil. Panel internal tetap jalur utama.

## 3. Docker di AMD Hackintosh: ada jalur emulasi

- Penyebab mati: Apple Virtualization Framework tidak mendukung hypervisor
  AMD (VirtioFS Docker Desktop ikut mati). Dikonfirmasi Dortania + panduan
  AMD 2026.
- Jalur baru: repo `osx86-ijb/docker-amd-hackintosh` (update Mei 2026) —
  QEMU + Colima dengan TCG software emulation (multithread), tanpa
  Hypervisor.framework, tanpa Docker Desktop. Lambat (emulasi CPU penuh)
  tapi berfungsi untuk build/run container ringan.
- Alternatif tetap: container di sisi Linux / remote ke host Linux.

## 4. Wi-Fi/BT: kandidat driver baru untuk Bluetooth

- AirPort_RTW89 mengklaim AirDrop dua arah + Handoff jalan di 8852BE/
  BTE/CE pada Tahoe 26.7.x; varian 8852BT `10ec:b520` teruji di laptop HP
  Tahoe 26.7.3.
- Driver baru `HungLe17/airportRTL` v0.1.4: kext Realtek rtw89 PCIe Wi-Fi +
  USB Bluetooth combo dengan AirDrop/Continuity untuk Tahoe — kandidat
  pertama yang mungkin menghidupkan sisi BT USB `0bda:b85c` kita.
  Masuk daftar kandidat M4 doc 03 (setelah RTLAirLink).

## 5. Repo Victus baru (GitHub search, sort updated)

- `IbadS17/OpenCoreLab` (updated 2026-12-24): HP Victus 15-fa0353tx
  (Intel) + panduan Tahoe. Belum di-clone; nilai quirk HP-nya untuk
  transfer ke fb2xxx.
- Tidak ada repo baru untuk 8645HS/fb2xxx. `bhardwaj-nihal/hackintosh-
  victus16-e0162ax` (2026-12-20) generasi lama.
