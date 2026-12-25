# Kandidat layout audio ALC245 (Victus 15-fb2xxx)

Bukti dari clone AppleALC terbaru (`repos/applealc/Resources/ALC245/`):

- CodecID 581 (`0x245` = `10ec:0245`) — cocok dengan ALC245 mesin ini
  (`inventory/asound-codecs.txt`: Vendor 0x10ec0245, subsystem 0x103c8c2f).
- File layout yang tersedia di AppleALC: `layout11.xml`/`Platforms11.xml`,
  `layout12.xml`/`Platforms12.xml`, `layout13.xml`/`Platforms13.xml`.
  Hanya tiga layout ini yang ada untuk ALC245.

## Urutan coba (M3, dari doc 03)

1. `alcid=11` — terukur bekerja (speaker+mic) pada codec yang sama di rig
   Victus lain; kandidat pertama.
2. `alcid=12` — bila 11 tidak bersuara di jack/mic.
3. `alcid=13` — cadangan terakhir.

Catatan Tahoe: AppleHDA sudah tidak ada di macOS 26, jadi AppleALC saja
tidak cukup. Dua jalur terbukti di repo referensi:
- SimpleHDA + AppleALC (Lecoo N155A: ALC235 `alcid=29`; WUJIE: SN6140 `alcid=21`)
- VoodooHDA 3.6.8 di `/Library/Extensions` (TrDiTu Victus fa0xxx memakai
  ALC245 yang sama dengan VoodooHDA; NMXAudio wajib dinonaktifkan di rig itu)

Jalur utama doc 03 tetap VoodooHDA dulu untuk ALC245, ladder SimpleHDA+
AppleALC sebagai fallback. Panel EDID terkonfirmasi AUO (byte 8-9 `0x06AF`)
dari `inventory/panel-edid.bin`.
