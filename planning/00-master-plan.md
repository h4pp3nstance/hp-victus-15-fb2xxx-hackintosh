# 00 — Master plan: Hackintosh HP Victus 15-fb2xxx (macOS Tahoe 26)

> **STATUS (26 Des 2026, resume):** Proyek dilanjutkan setelah sempat
> diarsipkan ke GitHub. Jalur target berubah ke INTERNAL (planning/10):
> Windows dihapus, Fedora diperluas 475GB. Shrink NTFS eksternal yang
> terhenti di 12,6% tidak dilanjutkan; volume eksternal perlu
> `chkdsk /f` ulang sebelum dipakai sebagai tujuan backup.

Konsolidasi dari `01-efi-installer.md`, `02-gpu-display.md`, `03-kexts-bios-power.md`,
`04-milestones-risks.md` (ditulis subagent planning, diverifikasi main agent).
Semua pengerjaan di `/mnt/dataaaaaa/hackintosh/`.

## 1. Hardware terverifikasi (dari mesin ini, read-only)

| Komponen | Nilai | Sumber |
|---|---|---|
| Mesin | HP Victus by HP Gaming Laptop 15-fb2xxx, board 8C2F | DMI |
| BIOS | AMI F.07 (2025-06-27) | DMI |
| CPU | AMD Ryzen 5 8645HS, Zen 4, 6C/12T | lscpu |
| iGPU | Radeon 760M `1002:1900` (Hawk Point) | lspci |
| Panel internal | eDP di iGPU AMD (AUO 1920x1080@144Hz per doc 02) | DRM + `inventory/panel-edid.bin` |
| USB-C DP | Di iGPU AMD | DRM connectors |
| dGPU | NVIDIA RTX 3050 Laptop `10de:25ac`; HDMI-A-1 wired ke dGPU | lspci + DRM |
| Wi-Fi | Realtek RTL8852BE `10ec:b852`, subsys `103c:88e3` | lspci |
| Bluetooth | Realtek USB `0bda:b85c` | lsusb |
| Ethernet | Realtek RTL8111/8168 `10ec:8168` | lspci |
| Audio | Realtek ALC245 `10ec:0245`, subsys `103c:8c2f`; HDMI audio ATI | asound dump |
| Touchpad | ELAN I2C-HID `04F3:321A` | input devices |
| Kamera | HP Wide Vision HD UVC `30c9:0069` | lsusb |
| Baterai | BAT0 + ACAD | power_supply |
| SSD | Samsung PM9A1 `MZVL2512HCJQ-00BH1` fw `HPS4NGXH`, SMART bersih, satu-satunya slot M.2 | nvme id/smart |
| VRAM iGPU (UMA) | 512M (amdgpu), GTT 11.6 GB | dmesg |
| Secure Boot | OFF (efivar) | efivars |
| IOMMU | Aktif | dmesg |
| Efivars penting | `AmdSetupPHX`, `AMD_PBS_SETUP` ADA | efivars |

Belum diketahui (perlu menu F10): Above 4G Decoding, visibilitas Advanced/AMD CBS
dan UMA Frame Buffer Size, Fast Boot, VMD/RST, CSM, toggle Graphics/MUX, VT-d/SVM.

## 2. Keputusan arsitektur (ringkas, detail di doc 01–04)

- **Base EFI hybrid bertahap** (doc 01): skeleton installer = iicto Lecoo N155A
  (Phase 0, radio/Ethernet persis), donor Phase-1 = QiRanChenk WUJIE15XA
  (SSDT BAT, sleep S4, nullarc choice, HiDPI notes). mikigal hanya cross-check patch set.
- **GPU** (doc 02): fork `nerux-real/nullarc-760M` sebagai satu-satunya build
  (CPU/iGPU sama). Hari pertama AMD-only, bertahap kernel -> apps-Metal ->
  WindowServer. RTX 3050 mati dulu via SSDT-DGPU-OFF adaptasi Victus
  (jalur AMD `Pci(0x1,0x1)`). HDMI/NullMoth (M6b) eksperimen terpisah.
  USB-C DP (M6a) pola daemon QiRanChenk <=340 MHz.
- **UMA ladder** (doc 02): coba 512M bawaan dulu. 1 GB -> 2 GB hanya bila ada
  kegagalan alokasi tercatat. Tidak pernah 8G. Dilarang tulis `setup_var_cv`/UMAF
  tanpa dump IFR BIOS F.07 sendiri.
- **Wi-Fi** (doc 03): RTLAirLink ke-1, AirPort_RTW89 ke-2 (perlu BroadTek untuk
  AirDrop iPhone), AirportRTW ke-3. Jangan tumpuk dua driver rtw89; jangan
  BroadTek + RTLAirBridge bersamaan.
- **Bluetooth**: coba RTLAirLink `--with-bluetooth` dulu (ID kita `b85c` beda
  dari terdokumentasi `b86a`, mungkin perlu personality plist + port USB map),
  fallback dongle USB, swap AX210 terakhir (risiko POST whitelist HP).
- **Audio ALC245** (doc 03): VoodooHDA 3.6.8 di `/Library/Extensions` dulu,
  lalu SimpleHDA+AppleALC layout 11->12->13, OCLP root patch terakhir.
- **Input/battery/USB/CPU/storage** (doc 03): VoodooI2C GPIO-first, fallback
  `-vi2c-force-polling`; BrightnessKeys perlu nomor `_Q` DSDT kita; ECEnabler
  dulu untuk baterai; USBToolBox map wajib dibuat (belum ada); WujieXhciIntx
  lebih baik dari polling PhxXhciKick; AMDRyzenCPUPowerManagement `ryzenidle=1`;
  NVMeFix + APFS MinDate `20200306` / MinVersion `1412101001000000` sebelum install.
- **Sleep** (doc 03/04): L0 `disablesleep` hanya untuk bench. Target L2 = stack
  S4 penuh (patch `XS3_-> _S3_` + WujieSleepPolicy + `HibernateMode=Auto` +
  `hibernatemode 25` + branch nullarc `hibernate-resume` + phxwake).
  Terkonfirmasi di DSDT kita: `XS3_` ada, `BAT0`/`EC0_` ada. Bar lulus:
  10x tutup lid + 10x siklus idle.

## 3. Urutan milestone (doc 04)

M0 backup+inventaris -> M1 USB installer boot ke Recovery -> M2 install &
boot tanpa akselerasi GPU -> M3 base kext (audio/USB/touchpad/Ethernet/kamera/
baterai) -> M4 Wi-Fi -> M5 nullarc takeover 760M -> M6 display eksternal
(M6a USB-C, M6b HDMI/NullMoth) -> M7 sleep S4 -> M8 polish/power/update policy.
Tangga fallback grafis dan rollback per gate ada di doc 04.

## 4. Sudah dikerjakan tanpa restart (23 Des 2026)

- `inventory/`: DSDT + 28 SSDT (29 file .aml), asound codecs, EDID panel,
  lspci, lsusb, dmidecode, nvme id-ctrl. DSDT: `BAT0`, `EC0_`, banyak `_Qxx`,
  `XS3_` terkonfirmasi.
- `installer/com.apple.recovery.boot/`: BaseSystem.dmg Tahoe (960.530.321 byte,
  916 MB) + BaseSystem.chunklist, diunduh via macrecovery.py
  (`-b Mac-CFF7D910A743CAAF -m 00000000000000000 -os latest download`),
  verifikasi chunklist: `Image verification complete!`
- EFI Phase-0 dibangun (`build-phase0.py`, salinan di `efi-phase0/EFI`, 41 MB):
  base Lecoo + SMBIOS MacBookPro16,1 asli baru (macserial lokal; serial hanya
  di file config + `inventory/smbios-generated.txt`, tidak di chat/dokumen),
  ROM dari MAC eno1, core patches 08->06 (4 entri), `DisableIoMapper=True`,
  APFS MinDate/MinVersion, revcpuname 8645HS/760M, plus `config-install.plist`
  varian B. Sudah tersalin ke stick `/dev/sdb` (total 972 MB) dan di-unmount.
  Boot test M1 LOLOS 24 Des 2026: BIOS difoto (Secure Boot [Enabled] di foto,
user diminta ubah ke Disabled), stick boot via rEFInd -> OpenCore 1.0.8,
Reset NVRAM sukses (restart otomatis normal), entri `(dmg)` membuka
Recovery Tahoe utuh dan Safari ber-network. Sisa verifikasi M1: Disk
Utility terbuka + disk terlihat (tanpa erase apa pun). Keempat config lolos ocvalidate
  resmi 1.0.8 (setelah fix DisableIoMapper ke Kernel→Quirks); stick dan
  backup internal sudah versi final ini.
- `planning/06-restart-runbook.md`: checklist hari-restart (foto BIOS F10,
  boot test M1 dari stick, larangan shrink di hari yang sama).
- `packages/nullarc-0.4.0-alpha.zip` (55.8 MB): paket driver GPU upstream
  untuk M5. `inventory/acpi-analysis.md`: path EC `SBRG.EC0`, _Q10/_Q11
  brightness, XS3, ALIB — SSDT Phase-1 harus ditulis untuk path ini.
  `inventory/audio-layout-candidates.md`: AppleALC ALC245 hanya layout
  11/12/13; `inventory/usb-topology.txt`: bahan awal USB map.
- `repos/`: clone referensi (WUJIE15XA, Lecoo, mikigal, nullarc upstream+fork
  760M, GEM12, TrDiTu Victus, RTLAirLink, AirPort_RTW89, AirportRTW, UMAF).
  Duplikat `victus-fa0xxx`, `wujie15xa-kexts`, `plan-risk` sudah dihapus
  23 Des 2026 setelah `diff -qr` membuktikan identik / subset lebih lama.

## 5. Terblokir menunggu user

1. Restart + foto semua halaman BIOS F10 (Main/Security/Advanced, AMD CBS,
   Above 4G, Secure Boot, Fast Boot, VMD/RST, CSM, Graphics, UMA).
2. Backup Linux terverifikasi (spot-restore) sebelum M1 — aturan keras doc 04.
3. Media target macOS: layout SSD eksternal sudah dibuat di
   `planning/05-disk-layout.md` + `make-layout.sh` (dry-run terverifikasi).
   Varian A dipilih user (23 Des 2026) dengan syarat keras: data lain tidak
   boleh terhapus — hanya shrink partisi data dan buat partisi baru
   (DATA 330 GiB tetap, EFI 512 MiB, macOS ±146 GiB). Workspace proyek sudah
   dibackup ke disk internal `/home/ibaysander/hackintosh-backup/`.
   Eksekusi shrink tetap menunggu keputusan backup data user di disk itu.
4. Keputusan: apakah HDMI wajib hidup di hari pertama (doc 02 M6b),
   toleransi tanpa sleep, preferensi Bluetooth.

## 6. Langkah berikutnya saat user bisa restart

USB installer sudah dibuat lengkap (recovery Tahoe + EFI Phase-0 di stick
`/dev/sdb`). Tersisa: M0 selesai (foto BIOS + backup terverifikasi) -> M1
boot test dari stick (USB-A native, Reset NVRAM sekali dari picker).

## 7. Risiko utama (register lengkap di doc 04)

Driver GPU alpha bisa panic/SIGKILL proses bertanda tangan; `amfi=0x80`
mematikan FairPlay; update macOS menghapus plugin nullarc (perlu autorestore);
sleep hanya hibernate S4; UMAF di HP berisiko freeze BIOS; lisensi sebagian
komponen nonkomersial (PolyForm) — hanya untuk pemakaian personal.
