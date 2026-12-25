# 06 — Runbook hari-restart (saat user bisa restart laptop)

Semua persiapan offline sudah selesai: stick installer + EFI Phase-0 terisi
dan tervalidasi ocvalidate, workspace ter-backup internal, layout disk
dirancang. Urutan di bawah aman dan reversibel sampai M1 dinyatakan lolos.
Jangan menjalankan shrink disk (`make-layout.sh --apply`) pada hari yang
sama dengan boot test pertama — satu perubahan besar per sesi.

## Sebelum restart

- [ ] Daya AC terpasang. Baterai penuh bila memungkinkan.
- [ ] Stick SanDisk (label OPENCORE) siap; akan dicolok ke port USB-A native
      (bukan USB-C/USB4) di sisi bodi.
- [ ] HP Victus: BIOS = F10 saat nyala; Boot Menu = F9 (tekan berulang saat
      logo HP). Escape = Esc untuk menu start HP bila perlu.
- [ ] Siapkan HP/ponsel untuk memotret layar BIOS dan pesan error apa pun.
- [ ] Tutup aplikasi; tidak ada proses penting yang berjalan.

## Fase 1 — Foto BIOS (belum mengubah apa pun, ±10 menit)

Masuk F10, foto setiap halaman dan setiap submenu (gulir ke bawah):

- [ ] Main / informasi sistem (versi BIOS terkonfirmasi F.07)
- [ ] Security: Secure Boot (ekspektasi: Disabled — sudah terverifikasi dari efivars Linux)
- [ ] Advanced (atau nama setaranya): cari dan foto keberadaan:
  - Above 4G Decoding / ReBAR
  - UMA Frame Buffer Size / iGPU Configuration
  - Fast Boot, CSM/Legacy, VT-d/IOMMU, SVM/Virtualization
  - VMD/RAID/SATA mode NVMe
  - Wake on LAN / Wake on USB
  - USB4/Thunderbolt, Graphics/Hybrid/MUX bila ada
- [ ] Catat mana yang terlihat vs tersembunyi. Jangan ubah setting apa pun
      di fase ini selain keluar tanpa menyimpan (Exit Discarding Changes bila ada).

Kirim foto ke sesi ini. Dari situlah tabel BIOS doc 03 dijawab dan urutan
UMAF (bila perlu) ditentukan. Tidak ada penulisan variabel BIOS sebelum
IFR F.07 di-dump dari file update BIOS resmi.

## Fase 2 — Boot test M1 dari stick (±20–45 menit di USB2)

1. Colok stick ke USB-A native. Nyala + F9, pilih SanDisk (UEFI).
2. OpenCore picker muncul: pilih **Reset NVRAM** sekali. Mesin akan
   restart sendiri — itu normal (bertugas me-reset variabel NVRAM).
   Setelah restart, boot OpenCore lagi (lewat rEFInd: "Boot
   EFI\OC\OpenCore.efi from OPENCORE", atau F9 -> SanDisk), lalu pilih
   entri **OPENCORE (external) (dmg)** — suffix `(dmg)` adalah installer
   macOS dari BaseSystem.dmg. Jangan Reset NVRAM lagi. (Terealisasi
   persis seperti ini pada boot test pertama user, 24 Des 2026.)
   (Stick berisi config.plist utama; `config-install.plist` varian B tinggal
   rename bila boot pertama bermasalah — instruksi di doc 01 Delta A.)
3. Ekspektasi: logo Apple + verbose (-v) -> Recovery Tahoe -> Disk Utility
   terbuka. JANGAN install ke disk internal (PM9A1) pada tahap ini.
4. Di Disk Utility: View -> Show All Devices. Tujuan hanya verifikasi:
   SSD eksternal MidasForce terlihat (belum diformat, layout doc 05 belum
   dieksekusi) dan Disk Utility bisa me-erase partisi FAT32 stick uji coba
   HANYA bila yakin memilih disk yang benar — bila ragu, berhenti dan foto.
5. Keluar Recovery, matikan. Boot normal kembali ke Linux.

Lulus M1 (doc 04): Recovery termuat, Disk Utility bekerja, target eksternal
terlihat. Gagal di titik mana pun: foto pesan persis (termasuk kode panic
bila ada), cabut stick, boot Linux seperti biasa — tidak ada yang berubah
di disk internal.

## Fase 3 — Setelah M1 lolos (sesi berikutnya, bukan hari yang sama)

1. Putuskan jendela shrink Varian A (doc 05): backup subset penting sudah
   opsional ke Windows (22 GB) — default tetap tanpa salinan bila user
   memilih sadar-risiko; baseline checksum sudah ada.
2. Jalankan `make-layout.sh --apply` dari sesi yang sudah dipindah ke disk
   internal, AC penuh, lalu verifikasi: mount DATA, `sha256sum -c` subset
   penting, foto `parted print` baru.
3. Copy `efi-phase0/EFI` ke partisi EFI eksternal; install macOS ke partisi
   macOS eksternal dari stick (M2); boot mandiri dari SSD eksternal via F9.

## Yang dilaporkan user setelah tiap fase

Foto BIOS (Fase 1) / hasil boot dan pesan error verbatim (Fase 2) — teks
salinan lebih membantu daripada screenshot untuk log OpenCore; untuk pesan
layar, foto adalah satu-satunya cara.
