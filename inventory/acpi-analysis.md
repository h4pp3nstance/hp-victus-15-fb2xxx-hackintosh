# Analisis ACPI Victus 15-fb2xxx (dari DSDT.aml, iasl 2026)

Sumber: `inventory/DSDT.aml` (109 KB) -> `inventory/DSDT.dsl` (762 KB, 133 device).
Semua path di bawah terverifikasi dari dekompilasi, bukan tebakan repo lain.

## Path kunci

| Objek | Path absolut | Catatan |
|---|---|---|
| EC | `\_SB.PCI0.SBRG.EC0` | PNP0C09, _GPE 0x17, IO 0x62/0x66. **Bukan LPC0** — SSDT-EC dari repo lain (Lecoo/WUJIE menarget LPC0/ECAV) tidak bisa dicopy-paste; tulis ulang untuk path SBRG. |
| Baterai | `\_SB.PCI0.SBRG.EC0.BAT0` (device BAT0 baris 19129) | Ada device BAT0 asli; SMCBatteryManager + SSDT-BAT versi Victus tetap perlu ditulis ulang dari method _BIF/_BST DSDT ini. |
| dGPU NVIDIA | `\_SB.PCI0.GPP0.PEGP` (+ EDP1) | Target SSDT-DGPU-OFF (doc 02: jalur PCI AMD `Pci(0x1,0x1)`); referensi _Q10/_Q11 memakai nama ini. |
| iGPU AMD | `GP17.VGA.LCD` (fallback notify di _Q10/_Q11) | Panel internal memang di AMD. |
| USB | `XHC0`..`XHC3` (baris 2930+) | 4 controller, cocok 15b9/15ba + companions; USB map dibuat dari topologi `inventory/usb-topology.txt`. |
| ALIB | `\_SB.ALIB` dipanggil `ALIB(0x0C, DPTI)` (baris 18789) | Inilah pemicu stall USB-C di nullarc KNOWN_ISSUES B-01; SSDT-ALIB (return Zero di Darwin) relevan, versi Lecoo di EFI Phase-0 saat ini **disabled**. |
| Sleep | `XS3` Package (baris 3625), tidak ada `_S3` | Rename `XS3_-> _S3_` wajib untuk jalur S4 (doc 03), sama seperti WUJIE15XA. |

## Tombol Fn penting (EC query methods)

| Method | Isi | Arti |
|---|---|---|
| `_Q09` | Notify BAT0 0x80 + ACAD 0x80 | Event baterai/AC |
| `_Q10` | Notify LCD 0x87, digate `VTOS()` | Brightness **down** (kode Apple 0x87) |
| `_Q11` | Notify LCD 0x86, digate `VTOS()` | Brightness **up** (kode Apple 0x86) |

`VTOS()` adalah cek OSI Windows: di macOS kedua method tidak melakukan apa-apa.
Untuk BrightnessKeys di macOS: petakan Fn+F2/F3 -> notify Apple 0x87/0x86 ke
LCD AMD (`GP17.VGA.LCD`), atau graft _Q10/_Q11 versi Darwin via SSDT.
Tidak ada `_Q14/_Q15` di DSDT ini (cek lengkap daftar _Q10.._Q8C).

## Konsekuensi untuk SSDT Phase-1 (doc 01 Delta C/D)

1. SSDT-EC: target `\_SB.PCI0.SBRG.EC0` (fake EC atau ECAV=1 gaya nullarc-760M
   dengan path yang dikoreksi).
2. SSDT-BAT: tulis ulang dari _BIF/_BST BAT0 asli (field EC 16-bit di HP
   biasanya perlu dipecah per-byte seperti WUJIE).
3. SSDT-PNLF/backlight: notify LCD AMD di atas adalah jalur referensi.
4. SSDT-ALIB: aktifkan versi yang mengembalikan Zero untuk 0x0C di Darwin.
5. Patch rename: `XS3_` -> `_S3_` (config.plist, bukan SSDT).
