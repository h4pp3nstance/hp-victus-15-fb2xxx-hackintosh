# 05 — Layout partisi SSD eksternal (MidasForce 512GB, /dev/sda)

Dibuat 23 Des 2026. Script pendamping: `make-layout.sh` (dry-run default).
**Belum dieksekusi.** Syarat keras sebelum eksekusi apa pun (doc 04, M0):
backup terverifikasi. Workspace proyek ini sendiri tinggal di disk ini
(`/mnt/dataaaaaa`), jadi repartition tanpa backup = menghapus workspace.

## Kondisi sekarang (terverifikasi)

| Item | Nilai |
|---|---|
| Perangkat | `/dev/sda`, MidasForce SSD 512GB, USB UAS 5000M |
| Layout | Satu partisi `sda1` 476.9 GiB, NTFS, label `dataaaaaa`, mount `/mnt/dataaaaaa` |
| Terpakai | 305 GiB (64%), kosong 173 GiB |
| Tools tersedia | parted, ntfsresize, mkfs.vfat, mkfs.exfat (sgdisk/gdisk tidak ada) |
| Ruang internal untuk backup | Hanya ±13 GB (partisi `/` 128 GB) — tidak cukup untuk backup 305 GB |

## Varian A — shrink-preserve (DIPILIH user, 23 Des 2026)

Syarat user yang mengikat: data lain tidak boleh terhapus. Hanya potong
(shrink) partisi data di tempat, lalu buat partisi baru di ruang bebasnya.
Varian B ditolak karena mengharuskan wipe + restore.

Tidak perlu menyalin 305 GB keluar. Filesystem NTFS dikecilkan di tempat,
ruang bebas di ujung disk dipakai untuk ESP + macOS.

| # | Partisi | Ukuran | Isi / format |
|---|---|---|---|
| 1 | DATA (dipertahankan) | 330 GiB | NTFS `dataaaaaa` yang ada, di-shrink dari 477 GiB (terpakai 305 GiB, slack ±25 GiB untuk metadata NTFS) |
| 2 | EFI | 512 MiB | FAT32, GUID EF00 (`esp` di parted), label `EFI` — OpenCore standalone |
| 3 | macOS | ±146 GiB (sisa) | Diformat APFS oleh installer (Disk Utility -> Erase) |

Catatan: partisi macOS sengaja tidak diformat dari Linux; installer macOS
melakukan format APFS + membuat container-nya sendiri. 146 GiB cukup untuk
M1/M2 (install + uji driver); pemakaian jangka panjang direncanakan migrasi
ke disk internal (doc 04 §3), jadi ukuran eksternal bukan batas permanen.

Langkah (persis isi `make-layout.sh --apply`):
1. Unmount `sda1`. Pastikan tidak ada proses membuka file di dalamnya.
2. `ntfsresize -s 330G /dev/sda1` (kecilkan filesystem dulu).
3. `parted -s /dev/sda resizepart 1 330GiB` (kecilkan partisi mengikuti FS).
4. `parted -s /dev/sda mkpart esp fat32 337920MiB 338432MiB` (512 MiB).
5. `parted -s /dev/sda mkpart macos 338432MiB 100%`.
6. `mkfs.vfat -F 32 -n EFI /dev/sda2`.
7. Mount kembali DATA di `/mnt/dataaaaaa`, verifikasi isi utuh (`df -h`,
   spot-check file), periksa fstab/UUID bila mount diatur sistem.

Risiko Varian A: shrink NTFS adalah operasi menulis metadata tabel partisi +
filesystem; kegagalan di tengah bisa merusak DATA. Karena itu backup tetap
wajib sebelum `--apply`, meskipun rencana restore tidak diperlukan pada
jalur sukses. Hentikan bila `ntfsresize` menolak (metadata tidak muat) —
jangan dipaksa; turunkan ukuran macOS (DATA 340 GiB) atau pindah ke Varian B.

## Varian B — clean repartition (perlu media backup ≥305 GB)

| # | Partisi | Ukuran | Isi / format |
|---|---|---|---|
| 1 | EFI | 512 MiB | FAT32 EF00 |
| 2 | macOS | 256 GiB | APFS oleh installer |
| 3 | DATA | ±220 GiB | exFAT baru, isi dipulihkan dari backup |

Perintah inti: `parted -s /dev/sda mklabel gpt`, lalu mkpart berturut-turut
(esp 1MiB-513MiB, macos 513MiB-262657MiB, data sisanya), `mkfs.vfat` untuk
EFI, `mkfs.exfat -n dataaaaaa` untuk DATA setelah restore terverifikasi.
Varian ini memberi macOS lega, tapi menuntut backup+restore penuh 305 GB.

## Setelah layout dibuat (keduanya)

1. Salin `efi-phase0/EFI` ke partisi EFI eksternal (setelah installer terbukti
   boot dari stick pada M1; sebelum itu stick tetap media boot utama).
2. Boot installer dari stick (USB-A native), Disk Utility -> tampilkan semua
   perangkat -> Erase partisi macOS sebagai APFS GUID -> Install.
3. Linux: mount DATA di `/mnt/dataaaaaa` seperti semula; bila mount diatur
   `/etc/fstab` dengan UUID lama, perbarui UUID partisi DATA yang baru.

## Verifikasi tiap tahap

- `parted -s /dev/sda print` dan `lsblk -f /dev/sda` sesuai tabel di atas.
- DATA: `df -h` menunjukkan ±25 GiB kosong (Varian A), file sampel terbaca.
- EFI: `ls` partisi EFI berisi folder `EFI/OC`.
- Installer: partisi macOS terlihat di Disk Utility dan bisa di-erase APFS.

## Keputusan yang masih dibutuhkan dari user

- Media backup ≥305 GB (atau konfirmasi sadar-risiko untuk Varian A tanpa
  restore-ready backup — tidak direkomendasikan).
- Pilihan varian sudah diputuskan: A (shrink-preserve, macOS ±146 GB).
  Varian B hanya dicatat sebagai alternatif terdokumentasi.
- Keputusan backup data user (±305 GB di DATA): media tujuan atau
  penerimaan risiko sadar untuk shrink tanpa restore-ready backup.
  Rincian isi teratas (du, 23 Des 2026): `games` 155G, `world of warcraft
  3.3.5a hd-v2` 38G, `backup` 21G, `$RECYCLE.BIN` 19G, `SteamLibrary` 12G,
  `apicentrum-v2` 12G, `iso` 7.9G, `.Trash-1000` 4.3G, `restorebackup` 1.9G,
  `hackintosh` 1.5G (sudah dibackup ke internal), sisanya kecil-kecil.
  Kategori: bisa unduh ulang ±213G (games/WoW/Steam/iso), sampah ±23G
  (recycle/trash), kemungkinan penting ±24G (backup/restorebackup/ware/
  offsite/fedora-rca). Tidak ada item yang dihapus atas inisiatif agent.
  User menyatakan tidak punya media backup lain ("storage terakhir"):
  pilihan yang diambil adalah berdampingan di disk yang sama (Varian A).
  Pengaman tanpa media baru: partisi Windows internal masih 22G kosong
  (cukup untuk salinan sementara subset penting kecil ±3.2G, atau folder
  `backup` 21G mepet), baseline checksum SHA-256 subset penting di
  `inventory/pre-shrink-hashes.txt` untuk verifikasi sesudah shrink, dan
  `ntfsfix` check wajib saat jendela unmount (sekarang ditolak karena
  partisi mounted read-write — perilaku normal). Baseline selesai:
  375.529 file, sha256 manifest `1e98c31a467171015f410d7d9e315d6fb7b2dbb5272a92a306f9db3c9ab118d7`;
  verifikasi sesudah shrink: `cd /mnt/dataaaaaa && sha256sum -c hackintosh/inventory/pre-shrink-hashes.txt`.
  Temuan 23 Des 2026: satu direktori di `backup/splp/.../Report [HTML Format]/11_15Users_5MB/content/css`
  gagal dibaca (`du` I/O error) — wajib diperiksa `ntfsfix` saat unmount;
  baseline hash kemungkinan melewatkannya karena stderr dibuang.
  Hitungan byte persis: subset penting ±24G blok (30.07G apparent) vs
  Windows kosong 22.77G — TIDAK cukup untuk semua; subset kecil selain
  folder `backup` (±3.3G) muat lega, folder `backup` saja mepet/tidak muat aman.
