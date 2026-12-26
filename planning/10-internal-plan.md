# 10 — Rencana jalur INTERNAL (revisi 26 Des 2026, proyek dilanjutkan)

Perubahan kondisi yang membuat rencana lama (target SSD eksternal) tidak
dipakai lagi:

- Partisi Windows internal **dihapus sepenuhnya** oleh pemilik; partisi
  root Fedora (btrfs) diperluas ke 475 GB, ±357 GB kosong (terverifikasi
  `lsblk`/`df`, 26 Des 2026).
- Shrink NTFS eksternal terhenti di tengah pada sesi sebelumnya, sehingga
  volume eksternal wajib `chkdsk /f` lagi sebelum dipercaya penuh.
- Workspace proyek dibangun ulang di disk internal
  (`/home/ibaysander/hackintosh`, clone dari repo GitHub publik) karena
  volume NTFS eksternal sedang tidak ter-mount rw.

## Jalur baru (pengganti doc 05 untuk target install)

1. **Backup Fedora dulu**: home terpakai ±115 GB. Tujuan: SSD eksternal
   (kosong ±162 GB, muat) — tetapi hanya setelah `chkdsk /f` ulang di
   Windows + restart dua kali, karena shrink eksternal terhenti paksa.
   Verifikasi backup dengan checksum kedua sisi.
2. **Kecilkan btrfs root**: `btrfs filesystem resize` shrink online
   475G -> ±275G, lalu縮 kecilkan entri partisi `nvme0n1p2` (parted,
   dari media live bila parted menolak partisi mounted), buat partisi
   APFS ±200 GB di ruang bebas. ESP `/boot/efi` yang ada dipakai bersama
   (OpenCore berdampingan dengan rEFInd/GRUB Fedora).
3. **Install macOS internal** mengikuti `planning/08-m2-install.md`,
   tetapi target = partisi APFS internal; boot mandiri via OpenCore di
   ESP internal (F9 -> `UEFI: Samsung` / entri OpenCore).
4. SSD eksternal turun peran menjadi disk data + backup saja.
   Folder `found.000` hasil chkdsk sebelumnya tetap di sana.

## Risiko khusus jalur internal

- Shrink btrfs/partisi root sistem adalah operasi berisiko tinggi kedua
  setelah shrink NTFS kemarin. Backup terverifikasi (langkah 1) adalah
  syarat keras sebelum langkah 2, tanpa pengecualian.
- Layout partisi berubah: nomor partisi lama (p3/p4/p6 Windows) sudah
  hilang; jangan memakai catatan lama dari foto `lsblk` pra-26 Des.
- Semua milestone M2+ di doc 04 tetap berlaku; yang berubah hanya
  lokasi target (internal menggantikan eksternal) dan urutan persiapan
  disk di atas.

## Status persiapan ulang (26 Des 2026)

- [x] Workspace di-clone dari repo publik ke disk internal
- [x] SMBIOS baru digenerate (tersimpan lokal `inventory/smbios-generated.txt`, chmod 600)
- [x] EFI Phase-0 dibangun ulang (`build-phase0.py`, MAC eth asli dipasang lagi)
- [x] Installer BaseSystem + paket nullarc diunduh ulang (terverifikasi)
- [x] Flashdisk diformat ulang (Ventoy -> OPENCORE) + EFI disalin, prev-lang en-US terverifikasi di stick
- [x] Backup Fedora -> eksternal SELESAI (26 Des 2026): rsync main 1.165.623 file
      (105.7GB) + delta; verifikasi dry-run tersisa hanya path berkarakter `:`
      (cache libdnf5 — diregenerasi otomatis) dan churn file live. Folder
      `Downloads/wowclassiciconpack` (2.023 file, subfolder berkolon) diamankan
      sebagai tarball `fedora-home-20261226/Downloads/wowclassiciconpack.tar.gz`.
- [x] Shrink btrfs + partisi APFS internal SELESAI (26 Des 2026): FS online
      resize 475->275GiB, entri partisi via sgdisk (parted menolak mounted),
      partisi macOS 199.8GiB (AF0A) dibuat, kernel reread OK. OpenCore
      Phase-0 juga disalin ke ESP internal (/boot/efi/EFI/OC).
      Backup GPT sebelum perubahan: inventory/gpt-backup-20261226.bin
