# 08 — Langkah install macOS (M2) setelah layout selesai

Semua label UI di bawah dalam bahasa Inggris (config sudah `en-US:252`).
Prasyarat: shrink Varian A selesai + verifikasi checksum lulus + EFI disalin
ke partisi EFI eksternal (`sda2`). **Disk internal PM9A1 tidak pernah
dipilih sebagai target install.**

## 0. Verifikasi setelah shrink (dikerjakan agent)

1. `parted -s /dev/sda print` -> tiga partisi: 330GiB NTFS, 512MiB EFI,
   sisa macOS.
2. Mount DATA (`sda1`) di `/mnt/dataaaaaa`; `df -h` menunjukkan ±25 GiB kosong.
3. `cd /mnt/dataaaaaa && sha256sum -c hackintosh/inventory/pre-shrink-hashes.txt`
   -> semua OK (375.529 file). Masih ada folder `found.000` dari chkdsk;
   tidak apa-apa, berisi 147 file orphan yang dipulihkan Windows.
4. Copy `efi-phase0/EFI` ke `sda2` (partisi EFI), verifikasi isi.

## 1. Boot installer dari stick

1. Colok stick SanDisk ke **USB-A** native.
2. Nyala + **F9** → SanDisk UEFI → rEFInd (bila muncul) →
   `Boot EFI\OC\OpenCore.efi from OPENCORE`.
3. OpenCore picker → **OPENCORE (external) (dmg)** (jangan Reset NVRAM lagi).
4. Tunggu **macOS Recovery** (English). Jika koneksi jaringan tidak otomatis:
   colok kabel Ethernet (RTL8111), atau Wi-Fi belum didukung di Recovery
   sebelum driver kext dipasang — Ethernet jalur paling aman.

## 2. Erase partisi macOS eksternal (hati-hati memilih disk)

1. Buka **Disk Utility** → menu **View** → **Show All Devices**.
2. Di sidebar klik **paling atas (nama merek/perangkat)** untuk MidasForce
   512GB (bukan Samsung internal, bukan SanDisk).
3. Klik partisi ketiga (yang paling kecil/terakhir di bawah EFI, ±146 GB,
   belum terformat) → tombol **Erase**.
4. Isi:
   - **Name**: `Macintosh HD` (atau `MacHD`)
   - **Format**: **APFS**
   - **Scheme**: **GUID Partition Map**
   JANGAN klik Erase pada partisi `dataaaaaa` (NTFS) atau partisi `EFI`.
5. Setelah selesai, **Quit Disk Utility**.

## 3. Install

1. Di Recovery utama pilih **Install macOS Tahoe** → **Continue** →
   persetujuan lisensi → pilih **Macintosh HD** (partisi APFS yang baru
   dibuat) → **Continue**.
2. Installer akan mengunduh komponen sistem dari internet (butuh ±30–90 menit
   tergantung koneksi; layar bisa tampak diam lama — tunggu, jangan matikan).
3. Setelah reboot otomatis pertama, **boot lagi lewat stick** (F9 → SanDisk →
   OpenCore). Bila OpenCore picker menampilkan entri macOS internal hasil
   install, pilih entri itu untuk melanjutkan; kalau tidak ada, pilih
   `OPENCORE (external) (dmg)` lagi dan lanjut ke disk APFS yang sama.
4. Ulangi boot lewat stick setiap kali installer me-restart sampai masuk
   **Setup Assistant**.

## 4. Setup Assistant

- Pilih bahasa/negara, Wi-Fi: **lewatkan dulu** jika belum bekerja
  (driver Wi-Fi masuk di M4, after install).
- Saat diminta Apple ID: pilih **Set Up Later in Settings** → **Skip** (jangan
  login; iCloud/iMessage butuh SMBIOS terverifikasi nanti).
- Setelah masuk desktop: **sangat pelan / tanpa Metal** itu NORMAL
  (framebuffer firmware, M5 belum dipasang).

## 5. Lulus M2 (doc 04)

- 3 kali cold boot berturut-turut ke login/desktop tanpa error.
- Keyboard/touchpad/Ethernet bisa dipakai (touchpad gestures & audio masuk M3).
- Belum ada satu pun komponen nullarc terpasang.

## 6. Setelah boot mandiri dari SSD eksternal

Salin `efi-phase0/EFI` ke `sda2` agar SSD eksternal bisa boot sendiri lewat
F9 → `UEFI: MidasForce` / `EFI` tanpa stick. Stick tetap disimpan sebagai
rescue. Jangan mengubah urutan boot permanen sampai M3 stabil.
