# HP Victus 15-fb2xxx Hackintosh — arsip perencanaan

> **STATUS (26 Desember 2026): PROYEK BELUM SELESAI.**
> Pemilik memutuskan untuk tidak melanjutkan implementasi Hackintosh ini
> untuk sekarang. Repository ini adalah arsip dari riset dan persiapan yang
> sudah dikerjakan sejauh milestone M1 (boot test installer berhasil),
> termasuk satu percobaan shrink partisi SSD eksternal yang **dihentikan
> di tengah jalan secara terkontrol** (lihat "Kondisi terakhir" di bawah).
> Tidak ada instalasi macOS yang pernah selesai di perangkat ini.

Dokumen perencanaan berbahasa Indonesia untuk menjalankan macOS 26 Tahoe
(rilis x86 terakhir dari Apple) di HP Victus 15-fb2xxx via OpenCore.
Semua riset dilakukan dari Linux (mesin yang sama, dual-boot) tanpa
mengubah disk internal sampai percobaan shrink dimulai.

## Perangkat target

| Komponen | Nilai |
|---|---|
| Mesin | HP Victus by HP Gaming Laptop 15-fb2xxx (board 8C2F, BIOS AMI F.07) |
| CPU | AMD Ryzen 5 8645HS (Zen 4, Hawk Point) |
| iGPU | Radeon 760M (`1002:1900`, RDNA3) — panel internal + USB-C DP |
| dGPU | NVIDIA RTX 3050 Laptop (`10de:25ac`) — HDMI; driver hanya eksperimental (NullMoth) |
| Wi-Fi/BT | Realtek RTL8852BE (`10ec:b852`) / BT USB Realtek (belum ada driver) |
| Ethernet | Realtek RTL8111/8168 |
| Audio | Realtek ALC245 (`10ec:0245`, subsystem `103c:8c2f`) |
| Input | Touchpad ELAN I2C-HID (`04F3:321A`), kamera UVC HP |
| Storage | Samsung PM9A1 512GB (internal, satu-satunya slot) + SSD USB eksternal 512GB |
| BIOS | Tanpa tab Advanced (UMA/Above 4G tersembunyi); Secure Boot nonaktif terverifikasi |

## Progres (jujur, apa adanya)

- [x] Riset kompatibilitas Dortania + komunitas (GPU/CPU/Wi-Fi/storage/BIOS)
- [x] Inventaris hardware langsung dari Linux (DSDT, codec, EDID, partisi)
- [x] EFI Phase-0 dibangun dari base Lecoo N155A + delta Victus, lolos `ocvalidate` 1.0.8
- [x] Installer USB Tahoe dibuat dari Linux (macrecovery, BaseSystem terverifikasi)
- [x] **M1 lolos**: boot stick → OpenCore → Recovery Tahoe terbuka; Reset NVRAM sukses
- [ ] M1 verifikasi Disk Utility (sesi boot berikutnya, belum sempat tuntas)
- [ ] Shrink SSD eksternal — **dihentikan di 12,6%** karena pemilik harus pergi;
      volume NTFS perlu `chkdsk /f` di Windows sebelum shrink diulang (lihat doc 05)
- [ ] M2 install macOS ke SSD eksternal — belum dimulai (`planning/08-m2-install.md` siap)
- [ ] M3 kext platform, M4 Wi-Fi, M5 nullarc/Metal, M6 display eksternal,
      M7 sleep S4, M8 polish — belum dikerjakan

## Cara melanjutkan nanti (ringkas)

1. Windows: `chkdsk <drive-SSD-eksternal>: /f`, restart Windows dua kali.
2. Dari Linux verifikasi ulang: `ntfsresize --info` harus bersih, lalu
   `sha256sum -c` manifest checksum yang disimpan pemilik secara lokal.
3. Jalankan shrink Varian A (`make-layout.sh --apply`, dry-run adalah default).
4. Salin `efi/OC` (setelah mengisi SMBIOS sendiri) ke partisi EFI eksternal.
5. Boot installer dari stick, erase **hanya** partisi macOS eksternal
   menjadi APFS, install —ikuti `planning/08-m2-install.md`.
   Detail milestone dan rollback ada di `planning/04-milestones-risks.md`.

## Isi repository

- `planning/` — dokumen 00–09: master plan, EFI/installer, GPU, kext/BIOS,
  milestone & risiko, layout disk, runbook, temuan BIOS, panduan install M2,
  riset putaran ketiga.
- `efi/OC/*.plist` — empat config Phase-0 yang **sudah disanitasi**
  (SMBIOS/ROM placeholder). Isi sendiri dengan `macserial` untuk
  `MacBookPro16,1` dan MAC Ethernet Anda sebelum memakai. Binary kext
  tidak disertakan (unduh dari upstream, lihat doc 01/03).
- `build-phase0.py` — script pembangunan EFI Phase-0 (data MAC diganti
  placeholder; sesuaikan sebelum menjalankan).
- `make-layout.sh` — script layout disk Varian A (dry-run default).
- `inventory/` — analisis ACPI (path EC `\_SB.PCI0.SBRG.EC0`, tombol
  brightness `_Q10/_Q11`, `XS3`, `ALIB`), kandidat layout audio ALC245
  (11/12/13), dan topologi USB awal.

## Sengaja tidak disertakan

Demi keamanan dan lisensi, hal berikut **hanya disimpan lokal oleh pemilik**
dan tidak masuk git: serial/MLB/UUID/ROM asli, foto BIOS (memuat serial
mesin), dump ACPI mentah, manifest checksum 375 ribu file, installer macOS
(BaseSystem.dmg), zip driver nullarc, semua binary kext, dan clone repo
referensi (daftar upstream ada di doc 01–04). Lihat `.gitignore`.

## Referensi utama

- Dortania OpenCore Install Guide — https://dortania.github.io/OpenCore-Install-Guide/
- Base EFI: Lecoo N155A (iicto) dan MECHREVO WUJIE15XA (QiRanChenk)
- GPU: fork `nerux-real/nullarc-760M` (8645HS + 760M, sama persis) dan
  upstream `luuumi-dev/nullarc`; NullMoth untuk NVIDIA (M6b, eksperimental)
- Wi-Fi: `xnpty/RTLAirLink`, `FranciumOS-org/AirPort_RTW89`,
  `HungLe17/airportRTL`

Lisensi: dokumentasi dan script di repo ini untuk penggunaan personal.
Komponen pihak ketiga mengikuti lisensi upstream masing-masing
(sebagian driver GPU komunitas berlisensi nonkomersial).
