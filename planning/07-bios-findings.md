# 07 — Temuan BIOS F.07 dari foto user (24 Des 2026)

Sumber: `inventory/bios-photos/01..04` (Main, Configuration, Security,
Boot Options). Foto memuat serial number mesin — jangan dibagikan publik.

## Struktur menu

Tab yang ada hanya: Main, Security, Configuration, Boot Options, Exit.
**Tidak ada tab Advanced / AMD CBS / Chipset.** Semua setting tersembunyi
(UMA Frame Buffer Size, Above 4G Decoding, iGPU Configuration, VT-d toggle,
VMD/RST, CSM, Graphics/MUX) tidak dapat diakses dari menu standar.
Konsekuensi:

- UMA tetap 512M bawaan (cukup untuk jalur nullarc Phase-0/M5, lihat doc 02).
- Above 4G tidak diketahui (hanya relevan untuk NullMoth M6b).
- UMAF/`setup_var_cv` tetap dilarang tanpa dump IFR F.07 (doc 02/03);
  variabel `AmdSetupPHX` ada di efivars sehingga jalur teknis mungkin,
  tetapi risiko freeze BIOS pada seri fb-2000 terdokumentasi.

## Nilai terbaca dari foto

| Item | Nilai | Keputusan |
|---|---|---|
| Secure Boot (Boot Options) | **[Enabled]** | **Ubah ke Disabled sekarang** — satu-satunya perubahan yang diizinkan sebelum boot test. Catatan: efivar Linux sebelumnya terbaca 0; foto BIOS adalah acuan tindakan, verifikasi ulang dari Linux setelah diubah. |
| Platform Key | Enrolled | Normal; jangan di-clear. |
| USB Boot | [Enabled] | Bagus, stick bisa diboot. |
| Network Boot | [Disabled] | Biarkan. |
| Virtualization Technology | [Enabled] | SVM on — bagus (fallback VM juga terbuka). |
| High resolution mode on USB-C DP alt mode dock | [Disabled] | Relevan untuk M6a (USB-C DP eksternal); aktifkan nanti bila uji layar USB-C butuh resolusi tinggi. |
| S3/S4/S5 Wake on LAN | [Disabled] | Biarkan (sleep memang tidak pakai S3). |
| Fan Always On | [Disabled] | Biarkan. |
| Action Keys Mode | [Disabled] | F1..F12 = fungsi multimedia langsung; tidak berpengaruh ke Hackintosh. |
| POST Hotkey Delay | [0] | Jendela F9/F10 sangat singkat — tekan berulang sejak tombol power. |
| Boot order | OS Boot Manager > USB Flash Drive | F9 one-time boot tetap jalur utama; urutan permanen diubah belakangan. |

## Langkah user berikutnya (setelah membaca ini)

1. Di Boot Options: sorot Secure Boot -> Enter -> Disabled.
2. Exit -> Save Changes and Exit.
3. Colok SanDisk ke USB-A sisi bodi, nyala + F9 -> SanDisk UEFI.
4. OpenCore picker: Reset NVRAM sekali -> item installer macOS.
5. Hanya sampai Recovery/Disk Utility terbuka; jangan install.
   Gagal di mana pun: foto pesan persis, matikan, cabut stick, nyala normal.
