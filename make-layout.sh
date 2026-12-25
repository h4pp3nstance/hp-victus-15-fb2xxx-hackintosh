#!/usr/bin/env bash
# Layout SSD eksternal MidasForce (/dev/sda) Varian A: shrink-preserve.
# Default: DRY RUN (hanya mencetak perintah). Eksekusi: ./make-layout.sh --apply
# Syarat sebelum --apply: backup terverifikasi (planning/04 M0), lihat planning/05-disk-layout.md.
set -u

DEV=/dev/sda
APPLY=0
[ "${1:-}" = "--apply" ] && APPLY=1

run() {
  if [ "$APPLY" = 1 ]; then echo "+ $*"; sudo -n "$@"; else echo "[dry-run] $*"; fi
}

echo "== Target: $DEV =="
lsblk -o NAME,SIZE,TRAN,MODEL,LABEL,MOUNTPOINTS "$DEV" || exit 1
MODEL=$(lsblk -dn -o MODEL "$DEV" | xargs)
case "$MODEL" in
  *MidasForce*) ;;
  *) echo "ABORT: model '$MODEL' bukan MidasForce. Perangkat salah?" >&2; exit 1 ;;
esac

echo
echo "Rencana (Varian A):"
echo "  p1 DATA  NTFS shrink ke 330GiB (data 305GiB tetap)"
echo "  p2 EFI   FAT32 512MiB (337920MiB..338432MiB)"
echo "  p3 macOS sisa +/-146GiB (diformat APFS oleh installer)"
echo

if [ "$APPLY" = 1 ]; then
  echo "PERINGATAN: ini mengubah tabel partisi disk yang sedang memuat workspace."
  echo "Ketik MidasForce untuk melanjutkan, selain itu batal:"
  read -r CONFIRM
  [ "$CONFIRM" = "MidasForce" ] || { echo "Batal."; exit 1; }
  USED=$(df --output=used -B1 /mnt/dataaaaaa | tail -1 | tr -d ' ')
  LIMIT=$((330 * 1024 * 1024 * 1024))
  if [ "$USED" -gt "$LIMIT" ]; then echo "ABORT: terpakai ($USED) melebihi 330GiB."; exit 1; fi
fi

# 1) unmount DATA
run umount /dev/sda1
# 2) kecilkan filesystem NTFS ke 330G
run ntfsresize -s 330G /dev/sda1
# 3) kecilkan partisi mengikuti filesystem
run parted -s "$DEV" resizepart 1 330GiB
# 4) partisi EFI
run parted -s "$DEV" mkpart esp fat32 337920MiB 338432MiB
# 5) partisi macOS (sisa, format APFS nanti oleh installer)
run parted -s "$DEV" mkpart macos 338432MiB 100%
# 6) format EFI
run mkfs.vfat -F 32 -n EFI /dev/sda2

echo
echo "== Verifikasi =="
run parted -s "$DEV" print
run lsblk -f "$DEV"
if [ "$APPLY" = 1 ]; then
  echo "Mount kembali DATA di /mnt/dataaaaaa dan verifikasi isi sebelum lanjut."
else
  echo "Dry-run selesai. Eksekusi setelah backup terverifikasi: ./make-layout.sh --apply"
fi
