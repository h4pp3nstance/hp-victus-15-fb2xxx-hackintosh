# Panduan nullarc (M5) — HP Victus 15-fb2xxx

Status saat panduan ditulis: macOS Tahoe 26.7.5 sudah terinstall di
partisi APFS internal dan berhasil masuk desktop (M2 selesai).
Graphics masih framebuffer firmware (Unknown Display 1920x1080),
mouse lag — normal sebelum tahap ini.

## Peringatan sebelum mulai

- Pakai AC penuh. Jangan cabut flashdisk OPENCORE selama proses.
- Jangan jalankan macOS Software Update.
- `amfi=0x80` (syarat nullarc) mematikan FairPlay: Apple TV+/Netflix
  di Safari tidak akan jalan selama nullarc aktif.
- Driver masih alpha: bisa panic/hang. Rollback selalu tersedia
  (paling bawah).

## Tahap 1 — cek kesiapan di Terminal (macOS)

Buka Terminal (Cmd+Space -> Terminal), jalankan:

    nvram boot-args
    nvram csr-active-config
    kextstat | grep -i phx
    system_profiler SPDisplaysDataType | head -20

Harapan: boot-args berisi `amfi=0x80 amfi_get_out_of_my_way=0x1
-amfipassbeta phxdebug=1`; csr-active-config `7f 08 00 00`;
PhxBringup ter-load. EFI bawaan Lecoo sudah memenuhi ketiganya.

## Tahap 2 — unduh dan periksa installer

Di Safari unduh:
https://github.com/luuumi-dev/nullarc/releases/download/v0.4.0-alpha/nullarc-0.4.0-alpha.zip

Di Terminal:

    cd ~/Downloads
    unzip nullarc-0.4.0-alpha.zip
    cd nullarc-0.4.0-alpha
    sudo ./install.sh --check

Lanjutkan hanya jika --check bersih.

## Tahap 3 — pasang mode aman (aplikasi saja)

    sudo ./install.sh

Mode ini memberi Metal ke aplikasi, desktop tetap framebuffer.
Lalu restart: boot F9 -> flashdisk -> OpenCore -> Macintosh HD.
Periksa di About/Graphics apakah sudah tertulis Metal Supported.

## Tahap 4 — mode WindowServer penuh

1. Aktifkan autologin: System Settings -> Users & Groups ->
   Automatically log in (layar login pertama bisa hitam sesaat).
2. Jalankan:

       sudo ./install.sh --windowserver

3. Reboot DUA kali lewat flashdisk/OpenCore -> Macintosh HD.
4. Verifikasi:
   - `/var/log/phxboot.log` berakhir `done`
   - System Information -> Graphics menunjukkan Metal 3
   - mouse seharusnya jauh lebih halus

Catatan khusus Victus: profil Mesa HP bawaan fork nullarc-760M memakai
rev/subdevice lain; jika setelah install nama GPU tetap tidak terbaca
atau hanya sebagian Unit, cek log Tahap 3 sebelum menyalahkan instalasi
(doc 02, bagian Stage B).

## Rollback

- Nonaktif sementara: `sudo touch /Users/Shared/gpu/phxboot-off`, reboot.
- Uninstall penuh: `sudo ./uninstall.sh` di folder installer, reboot.
- Gagal boot total: boot flashdisk dengan config-install.plist
  (argumen -phxbringupoff) dari menu OpenCore.
