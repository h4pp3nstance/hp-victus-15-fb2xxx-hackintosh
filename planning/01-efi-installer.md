# 01 — EFI base selection + installer-from-Linux plan (HP Victus 15-fb2xxx)

Target: Ryzen 5 8645HS (Zen 4, 6C/12T, Hawk Point), Radeon 760M `1002:1900`,
RTL8852BE Wi-Fi, RTL8111/8168 Ethernet, ALC245 audio, ELAN I2C-HID touchpad,
RTX 3050 dGPU (`10de:25ac`, HDMI wired to it), Samsung PM9A1 (only internal slot).
Planning only. Nothing in this document was applied to BIOS, disks, or ESPs.

## Findings

### Clones inspected (shallow, `--depth 1`)

| Repo dir | HEAD | EFI root | OC |
|---|---|---|---|
| `repos/QiRanChenk-MECHREVO-WUJIE15XA-8745HS/` | `1ad2513d9c6e876b68393867e61caa4246232c00` | `EFI/OC/` | 1.0.8 per `README.md:30,176`; `OpenCore.efi` 626688 B, sha256 `9ef21f9d…` |
| `repos/iicto-Lecoo-N155A-2025/` | `bb26920ed2fdca3055e27e33a3da80ffeaf5f3a6` | `EFI/OC/` | 1.0.8; same `OpenCore.efi` sha256 `9ef21f9d…`; 3 configs (main/.rescue/.vhda) |
| `repos/mikigal-ryzen-hackintosh/` | `5a1fe91a142497b994b0b9af074135207dc4043b` | repo-root `OC/` + `BOOT/` (no `EFI/` wrapper, `README.MD:158`) | 1.0.7 per `README.MD:32`; `OpenCore.efi` 626688 B, sha256 `8e83a3dd…` (different binary) |

Config sizes: QiRanChenk `config.plist` 56363 B, iicto 58227 B, mikigal 37372 B.
All `config.plist` files were parsed with Python `plistlib` (not eyeballed).
mikigal CI runs `ocvalidate` (`.github/workflows/`), iicto ships `tools/ocvalidate`
and `tools/macserial` binaries and claims zero-error validation (`README.md:59`).

### Victus machine facts verified read-only from Linux

- `lspci`: `06:00.0 [1002:1900] HawkPoint1 [Radeon 760M / 780M Graphics] (rev c6)`,
  Phoenix/Phoenix2 root complex `1022:14e8`; xHCI controllers `1022:15b9`,
  `1022:15ba`, `1022:15c0` (matches the controller IDs QiRanChenk's
  `WujieXhciIntx` targets, `repos/QiRanChenk…/README.md:156`).
- `01:00.0 [10de:25ac] RTX 3050 6GB Laptop`, `02:00.0 [10ec:8168]`,
  `04:00.0 [10ec:b852] RTL8852BE`, audio `1022:15e3` (HDEF) + `1002:1640`.
- `lsusb`: camera `30c9:0069`, BT `0bda:b85c` (Realtek, no macOS driver).
- Internal PM9A1 (`nvme0n1`, 476.9G): p1 100M vfat `/boot/efi`, p2 16M MSR,
  p3 346.1G ntfs Windows, p5 2G ext4 `/boot`, p6 128G btrfs Fedora (root+/home).
  **The only ESP is 100M and already shared by Fedora/Windows.**
- `efibootmgr`: current `BootCurrent 0002` (Fedora), plus stale Ubuntu/Windows
  entries pointing at other ESP GUIDs. Do not touch these entries in Phase 0.
- DSDT is not readable unprivileged: `open("/sys/firmware/acpi/tables/DSDT")`
  → `Permission denied`. A root `acpidump` or Windows SSDTTime dump is required
  (see Artifacts). No dump exists in any cloned repo for the Victus.

### Cross-repo structural findings

- QiRanChenk and iicto kernel patches are **identical**: 27 entries, 24 enabled,
  same algrey/CaseySJ/Visual/laobamac/Shaneee set incl. Tahoe-specific
  `probeBusGated … 26.0+` and `thread_invoke … 26.4+`
  (`EFI/OC/config.plist` → `Kernel.Patch` in both). mikigal has 25 (older set,
  no 26.x split patches).
- All three set the AMD core-count patches to **8 cores**
  (`Replace` bytes `b80800000000` / `ba080000…00`). Victus 8645HS is 6C → must be `06`.
  mikigal ships `00…` placeholders and its README (`README.MD:160-180`) tells users to edit them.
- **No repo contains a USB port map** (`UTBMap.kext`/`USBMap.kext` absent everywhere)
  and all three ship `Kernel.Quirks.XhciPortLimit = False`. iicto ships
  `USBToolBox.kext` but disabled, with comment "Enable with UTBMap.kext if mapped"
  (`EFI/OC/config.plist:643`). mikigal ships `USBToolBox.kext` enabled with no map at all.
- **Neither Phoenix EFI sets `UEFI.APM/APFS` MinDate/MinVersion** — both `-1/-1`.
  Per prior research (OC bugtracker #1753, PM9A1) the Victus values must be
  `MinDate=20200306`, `MinVersion=1412101001000000` before any install onto the PM9A1.
- QiRanChenk `config.plist` references 3 kexts **not on disk** (licensing,
  `README.md:46-54`): `PhxBringup.kext` (nullarc 0.4.0), `AMFIPass.kext` 1.4.1,
  `SimpleHDA.kext` 1.0.0 must be sourced separately. iicto ships all three
  (custom `PhxBringup` "Build 48", `AMFIPass` 1.4.1, `SimpleHDA` 1.0.2).
- QiRanChenk `DeviceProperties.Add` does set `layout-id=7` at
  `PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x6)` plus `pci-aspm-default` on NVMe bridges.
  iicto sets **no** DeviceProperties (audio via `alcid=29` boot-arg only).
- SMBIOS: both Phoenix bases use `MacBookPro16,1`. QiRanChenk serials are blank
  (`README.md:58`); iicto uses placeholders `C02XXXXXXXXX`/`C02XXXXXXXXXXXXXX`
  plus `tools/regen_smbios.py` (`README.md:15`). mikigal uses desktop
  `iMacPro1,1` with a real-looking serial `C02ZD5ZQHX87` — never reuse anyone's serial.

## Base EFI comparison table

| Aspect | QiRanChenk WUJIE15XA (`repos/QiRanChenk-MECHREVO-WUJIE15XA-8745HS/`) | iicto Lecoo N155A (`repos/iicto-Lecoo-N155A-2025/`) | mikigal (`repos/mikigal-ryzen-hackintosh/`) |
|---|---|---|---|
| Machine / CPU | MECHREVO Wujie 15XA, 8745HS 8C/16T (`README.md:12`) | Lecoo Pro 14 2025, Ryzen 7 H 255 8C/16T (`README.md:40`) | Generic desktop Ryzen/Athlon; README: "All laptops with AMD CPUs are not supported" (`README.MD:64`) |
| iGPU | Radeon 780M `1002:1900`, Metal via nullarc (`README.md:13,52`) | Radeon 780M `1002:1900`, Metal via nullarc post-install (`README.md:42,16`) | Integrated GPU: **No** (`README.MD:47`); WhateverGreen only, no Phoenix/RDNA3 path |
| Kernel patches | 27 entries / 24 enabled, Tahoe 26.x splits present | 27 / 24, identical set to QiRanChenk | 25, pre-26.x split; `npci=0x2000` boot-arg |
| Kernel quirks (key) | `DisableIoMapper=True`, `ProvideCurrentCpuInfo=True`, `CustomSMBIOSGuid=True`, `XhciPortLimit=False` | Same except `DisableIoMapper=False` | `DisableIoMapper=False`, `CustomSMBIOSGuid=False`, `ProvideMaxSlide=0` |
| Booter quirks | `DevirtualiseMmio=True`, `ProvideMaxSlide=100`, `RebuildAppleMemoryMap=True` | `DevirtualiseMmio=True`, `ProvideMaxSlide=0`, rest same | `DevirtualiseMmio=False`, `ProvideMaxSlide=0` |
| UEFI quirks | `ReleaseUsbOwnership=True`, `ResizeGpuBars=-1`, APFS `-1/-1` | Same | `ReleaseUsbOwnership=False`, APFS `-1/-1`, `JumpstartHotPlug=True` |
| ACPI SSDTs on disk | 4, all enabled: `SSDT-EC-USBX-WUJIE`, `SSDT-PLUG-ALT`, `SSDT-BAT-WUJIE`, `SSDT-AC0-WUJIE` (`EFI/OC/ACPI/`); sources in `ACPI-src/*.dsl` | 5: `SSDT-EC`, `SSDT-USBX`, `SSDT-CPUR` enabled; `SSDT-ALIB`, `SSDT-USB-Reset` disabled (`README.md:100-106`) | 1: `SSDT-EC-USBX-DESKTOP` (`OC/ACPI/`) |
| ACPI patches | 3: `_BIF→XBIF`, `_PSR→XPSR`, `XS3→_S3` (config + `ACPI-src/*.dsl` headers) | 0 | 0 |
| Kexts on disk | 20 top-level (27 config entries incl. plugins); **missing** `PhxBringup`, `AMFIPass`, `SimpleHDA` | 26 top-level (34 entries); all referenced kexts present | 8 only: Lilu, VirtualSMC, WhateverGreen, AppleALC, RealtekRTL8111, RestrictEvents, USBToolBox, AppleMCEReporterDisabler |
| Sleep | S4 hibernate: `WujieSleepPolicy.kext` + `XS3→_S3` + `Misc.Boot.HibernateMode=Auto`, `HibernateSkipsPicker=True` (`README.md:94-108`) | **Disabled** by design: `SleepDisabled=1`, `hibernatemode=0` (`README.md:187`) | Desktop-oriented; sleep section generic (`README.MD:264-271`) |
| Wi-Fi | MediaTek MT7922: `AirportMtkWlan` (patched) + `SimpleMtkBt*` + `BlueToolFixup` — **wrong radio for Victus** | **Exact match**: RTL8852BE via patched `AirPort_RTW89` + `IOSkywalkFamily`/`IO80211FamilyLegacy` + `OwlyAirLinkBridge` plugin (`README.md:144`) | None (no kext) |
| Ethernet | Motorcomm YT6801 DEXT (system-side, `dk=0x8001`) — wrong NIC | **Exact match**: `RealtekRTL8111` 3.0.0 for RTL8168 (`README.md:145`) | `RealtekRTL8111` (matches, but that's nearly all it matches) |
| Audio | Conexant SN6140, `alcid=21` + `SimpleHDA` (`README.md:16`) | Realtek ALC235, `alcid=29` + `SimpleHDA`; obstacles documented, `config.vhda.plist` fallback to `VoodooHDA_BL` (`README.md:47,65,182`) | `alcid=11` generic (`README.MD:102-116`); no SimpleHDA |
| Touchpad | Generic I2C-HID: stock `VoodooI2C` 2.9.1 + `VoodooI2CHID` (`README.md:17`) | Precision pad, heavily patched `VoodooI2C` + `-vi2c-force-polling` (`README.md:48,84,151`) | None (desktop) |
| Battery | `SMCBatteryManager` enabled + custom `SSDT-BAT-WUJIE` (16-bit EC fields split to bytes, `ACPI-src/SSDT-BAT-WUJIE.dsl`) | `SMCBatteryManager` present but **disabled** (BAT0 ACPI errors, `README.md:160,185`) | None |
| USB | No map; `PhxXhciKick` (polling, disabled via `phxkick=0`) + own `WujieXhciIntx` | No map; `WujieXhciIntx` enabled, `XhciNudge`/`USBToolBox` disabled | `USBToolBox` enabled, no map — will not survive macOS 12+ USB limits cleanly |
| NVMe | `NVMeFix` 1.1.3 ✅ | `NVMeFix` 1.1.3 ✅ | **No NVMeFix** |
| Power mgmt | `AMDRyzenCPUPowerManagement` (patched, `ryzenidle=1`) + `SMCAMDProcessor`; `patches/smcamd-idle-mode.patch` | `AMDRyzenCPUPowerManagement` stock 0.7.2 + `PhxCPPC` 1.0.2 + `ForgedInvariant` | Neither (README:226 notes SMCAMDProcessor optional) |
| External display | HDMI + USB-C DP via forked nullarc (`hdmi-fb2`) + `tools/hdmi` daemon; 340 MHz cap (`README.md:120-138`) | Explicitly not fully verified (`README.md:184`) | WhateverGreen/DP-audio oriented, irrelevant here |
| Boot args (main) | `keepsyms=1 ipc_control_port_options=0 -nohe -amfipassbeta amfi=0x80 amfi_get_out_of_my_way=0x1 phxdebug=1 alcid=21 ryzenidle=1 dk=0x8001 phxkick=0 wujiexhci=1 phxgfxoff=1 phxfb2=1 phxfb3=1` | `-v keepsyms=1 debug=0x100 msgbuf=1048576 revpatch=cpuname,sbvmm ipc_control_port_options=0 amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta -no_compat_check -vi2c-force-polling agdpmod=vit9696 phxdebug=1 wujiexhci=1 ryzenidle=1 -owlyeb1off alcid=29` | `npci=0x2000 unfairgva=1 alcid=11 -v debug=0x100 keepsyms=1` |
| SMBIOS | `MacBookPro16,1`, blanked; MUST generate (`README.md:58`) | `MacBookPro16,1`, placeholders; `tools/regen_smbios.py` provided | `iMacPro1,1`, `UpdateSMBIOSMode=Create`, serial present in repo — do not reuse |
| Rescue configs | None; installer profile described in `README.md:62` (`-phxbringupoff`, strip amfi args) | `config.rescue.plist` (`-phxfboff`, VoodooHDA fallback) + `config.vhda.plist` (`README.md:61-65`) | None |
| Drivers | `apfs_aligned`, `HfsPlus`, `OpenRuntime`, `OpenCanopy`, `ResetNvramEntry` | `HfsPlus`, `OpenRuntime`, `ResetNvramEntry`, `OpenCanopy` (Builtin picker default) | `OpenRuntime`, `OpenCanopy`, `HfsPlus` |
| Completeness risks | 3 essential kexts absent by license; MTK/YT6801 stack must be removed; sleep/HDMI/HiDPI depend on forked nullarc branches (`QiRanChenk/nullarc`) | Battery off, sleep off, BT dead, audio headphone-jack caveats; Wi-Fi/VoodooI2C are locally patched forks (provenance to review); `agdpmod=vit9696` present without WhateverGreen | No Phoenix GPU support at all — cannot produce a Metal desktop on 760M; desktop SSDT/intel assumptions throughout |

## Recommended base + delta list

**Recommendation: hybrid, staged.** Use **iicto as the Phase-0 installer skeleton**
(complete on-disk kext set, exact-match RTL8852BE + RTL8168 stacks, three-config
pattern with rescue profile) and **QiRanChenk as the Phase-1 donor** for everything
iicto lacks (battery SSDT method, S4-hibernate framework, upstream-or-fork nullarc
choice, HiDPI scaling notes). Reject mikigal as a bootable base — keep it only as a
cross-check that the shared algrey patch set is sane. Its own README excludes
laptops and integrated GPUs outright.

Rationale in one line each: installer success needs the exact radio/Ethernet kexts
(iicto only) and a self-contained EFI (iicto only); a usable laptop needs battery
and sleep method (QiRanChenk only); mikigal cannot drive the 760M at all.

### Delta A — must change before first installer boot

1. **SMBIOS**: generate fresh `MacBookPro16,1` identity (GenSMBIOS or build
   `macserial`; iicto's `tools/macserial` is a Mach-O binary, unusable on Linux).
   Set ROM from the Victus RTL8168 MAC (`ip link` on Linux). Never copy iicto
   placeholders or mikigal's serial. Keep `SecureBootModel=Disabled`.
2. **CPU core patches**: in the 4 enabled `cpuid_cores_per_package` entries change
   `08` → `06` (all `Replace` byte strings: `b806…`, `ba06…`). Both Phoenix bases ship 8.
3. **CPU-name spoof**: change iicto NVRAM `revcpuname`/`revpatch` strings
   (`4D1FDA02-…:revcpuname`) to `AMD Ryzen 5 8645HS …` (cosmetic, RestrictEvents).
4. **`DisableIoMapper`**: iicto ships `False`; Victus IOMMU is on and the HP BIOS
   toggle is unknown. Start from QiRanChenk's `True`; only flip to `False` if a BIOS
   screenshot proves IOMMU can be disabled and boot then fails otherwise.
5. **Installer boot profile** (two A/B variants, test A first):
   - A: iicto main config as-is (`-v keepsyms=1` kept for the first attempts).
   - B (QiRanChenk `README.md:62` recipe): add `-phxbringupoff`, remove
     `amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta`. Installer then runs on
     firmware framebuffer with no acceleration — expected and acceptable for install.
6. **APFS MinDate/MinVersion**: set `20200306` / `1412101001000000` in `UEFI.APM→APFS`
   (both bases ship `-1/-1`). Not exercised while installing to external USB, but set
   now so the proven EFI is also correct for a later internal install.
7. **Keep disabled in Phase 0**: `SMCBatteryManager` (iicto default; enable only with
   a Victus BAT SSDT), sleep (`pmset disablesleep 1` after install, iicto pattern),
   `XhciPortLimit` (stays `False`; on macOS 11.3+ the quirk is broken — Dortania
   linux-install page caution — mapping is the fix, not the quirk).
8. **USB port discipline**: installer stick in a native USB-A port, never USB-C/USB4
   (iicto `README.md:244`). Reset NVRAM once from the picker before first install attempt.
9. Add `EFI/OC/.contentVisibility` = `Disabled` if the EFI ever shares an ESP
   (QiRanChenk `README.md:68`) to hide the duplicate `NO NAME` picker entry.

### Delta B — remove / do not graft from QiRanChenk

- `AirportMtkWlan.kext`, `SimpleMtkBtFw.kext`, `SimpleMtkBtPatcher.kext`,
  `BlueToolFixup.kext` (MediaTek stack — wrong radio/BT for Victus).
- YT6801 DEXT instructions and `dk=0x8001` boot-arg (wrong NIC).
- `alcid=21` (Conexant SN6140 layout — wrong codec; see ALC245 below).
- `phxfb2=1 phxfb3=1`, `tools/hdmi/`, HDMI-audio `VoodooHDA` recipe — Wujie15XA
  DCN/GPIO wiring; **not portable verbatim** to Victus (Phase-2 research only).
- `WujieSleepPolicy.kext` + `tools/phxwake` — keep as Phase-1 graft candidates only
  after the Victus DSDT confirms the assumed EC paths (see Artifacts).

### Delta C — graft from QiRanChenk in Phase 1 (after desktop works)

- Battery: `SSDT-BAT` method from `repos/QiRanChenk…/ACPI-src/SSDT-BAT-WUJIE.dsl`
  (byte-split 16-bit EC fields via `B1B2` helper, `_BIF→XBIF` ACPI patch), rewritten
  for HP EC field offsets from the Victus DSDT; then enable `SMCBatteryManager`.
- AC adapter: `SSDT-AC0` method (`ACPI-src/SSDT-AC0-WUJIE.dsl`, `_PSR→XPSR`) only if
  the Victus DSDT shows the same ALIB-under-Darwin `_PSR` failure.
- Sleep: `XS3→_S3` ACPI patch **only if** the Victus DSDT actually renames `_S3` to
  `XS3`; `Misc.Boot.HibernateMode=Auto` + `HibernateSkipsPicker=True`;
  `WujieSleepPolicy` source in `repos/QiRanChenk…/src/WujieSleepPolicy/` adapted to
  HP paths; `pmset hibernatemode 25`. Requires forked nullarc `hibernate-resume`
  branch for GPU resume (`README.md:104`). Until then: sleep disabled.
- nullarc fork branches as needed, one at a time: `scaled-modes` (HiDPI panel modes,
  `README.md:112-118`), `gfxoff` (`phxgfxoff=1`). Start from upstream
  `luuumi-dev/nullarc` 0.4.0; iicto's Build-48 `PhxBringup` (1GB vis pool) is A/B
  candidate #1, upstream 0.4.0 `PhxBringup` is candidate #2 if UMA=512M breaks it.
- `tools/phxboot/phxboot-autorestore.patch`: apply **before the first macOS update**
  (updates wipe the `PhxGPU` Metal plugin — QiRanChenk `README.md:70-80`).

### Delta D — post-install system-side layer (not in any EFI, required for Metal)

Both Phoenix repos agree: EFI `PhxBringup.kext` alone ≠ acceleration. After first
desktop (firmware framebuffer is success for this stage):

1. Install nullarc system-side per its INSTALL: `PhxAccel.kext` → `/Library/Extensions`
   (AuxKC rebuild), `NVMTLDriver.bundle` → CoreTypes `PhxGPU`, `phxboot`/`vcnboot`
   LaunchDaemons (iicto `post_install/README_POSTINSTALL.md` describes the layout).
2. Enable **auto-login before** enabling WindowServer takeover (iicto post-install notes).
3. Restore amfi boot-args (`amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta` +
   `AMFIPass.kext`) once nullarc user-space components are in place.
4. Architecture warning: prefer whichever `PhxBringup` build actually enumerates the
   Hawk Point 760M; iicto Build 48 assumes a 1GB UMA pool (`README.md:136`) while
   Victus UMA is currently 512M and QiRanChenk's machine documented 512M UMA
   (`README.md:115`). This is the single most likely Phase-0/1 failure point — A/B it.

## Installer-from-Linux steps

Per Dortania "Making the installer in Linux"
(https://dortania.github.io/OpenCore-Install-Guide/installer-guide/linux-install.html),
adapted to this machine. All commands run on the current Fedora system; build
artifacts live under `/mnt/dataaaaaa/hackintosh/` (e.g. `build/`, `logs/`).

1. **Hardware (user-supplied, see Open questions)**: ≥32GB USB stick for the
   installer (Dortania minimum is 4GB, Tahoe wants more), a USB SSD enclosure +
   spare SSD as install target (16GB+ USB stick is a slow-painful fallback),
   plus the stick/disk will be **wiped** — identify by serial before every `dd`/`gdisk`.
   Safety: never target `nvme0n1` (PM9A1) or `sda` (`/mnt/dataaaaaa`, the workspace
   data disk). Confirm with `lsblk -o NAME,SIZE,MODEL,SERIAL,TRAN`.
2. **Download macOS**: get OpenCorePkg release (pin 1.0.8 to match the bases; do not
   upgrade OC mid-experiment), then from `Utilities/macrecovery/`:
   `python3 ./macrecovery.py -b Mac-CFF7D910A743CAAF -m 00000000000000000 -os latest download`
   → `BaseSystem.dmg` + `BaseSystem.chunklist`. Verify chunklist (`macrecovery`
   prints the result; keep both files together, they are a pair).
3. **Build installer USB — Dortania Method 1**: GPT table, one partition type `0700`,
   `mkfs.vfat -F 32 -n OPENCORE`, mount, `mkdir com.apple.recovery.boot`,
   copy `BaseSystem.dmg` + `BaseSystem.chunklist` into it.
   Fallback **Method 2** (200MB FAT32 `OPENCORE` ESP + `af00` HFS+ partition written
   via `dmg2img -p <n>`) only if Method 1 does not boot on this firmware.
4. **Build the Victus EFI in the workspace first** (`build/victus-efi/EFI/{BOOT,OC}`):
   copy iicto `EFI/OC`, apply Delta A, run `ocvalidate` (from OpenCorePkg, on Linux),
   diff `config.plist` against the iicto original (plistlib-based diff, saved to
   `logs/`), record sha256 manifest of every kext/driver. Prod SMBIOS serials go in
   the built EFI only — keep them out of any committed/plaintext notes file.
5. **Deploy**: copy built `EFI/` to the installer USB root, delete any `._*`
   AppleDouble files, verify structure `EFI/BOOT/BOOTx64.efi` + `EFI/OC/OpenCore.efi`.
6. **First boot**: F9 boot menu → USB-A stick → picker → `Reset NVRAM` →
   macOS Tahoe installer (profile A; profile B on black-screen/panic).
   Target = the **external USB SSD**, GUID/APFS as the installer proposes.
7. **Reboot stages**: boot every stage from the USB EFI until macOS first reaches
   desktop; do not pull the stick mid-install. Expected first desktop = firmware
   framebuffer, possibly no acceleration — that is the Phase-0 exit criterion.
8. **Post-install** (Delta D): nullarc system-side install, auto-login, amfi args
   restore, `pmset disablesleep 1`, camera/mic TCC grants via
   QiRanChenk `tools/tcc/tcc-grant.sh` equivalents (AMFI-off breaks permission prompts).

## Disk/boot strategy

Verified internal layout (do not disturb in Phase 0/1):

```
nvme0n1 PM9A1 476.9G
  p1  100M  vfat  /boot/efi     ← sole ESP, shared Fedora+Windows, nearly full by design (100M)
  p2   16M  MSR
  p3 346.1G ntfs  Windows
  p5    2G  ext4  /boot (Fedora)
  p6  128G  btrfs Fedora root/home
```

A 100M ESP cannot safely absorb OpenCore (~EFI tree of these bases is tens of MB
plus future growth) next to Windows Boot Manager + Fedora shim. Growing it means
moving p2/p3 — a partitioned-disk operation, out of scope until macOS is proven.

- **Phase 0/1 (recommended)**: macOS lives entirely on the external USB SSD
  (its own GPT: ~300M ESP holding OpenCore + APFS container). Boot choice via
  firmware F9 menu or BIOS boot order. Linux/Windows boot entries untouched.
  Rollback = remove the USB disk; the laptop boots exactly as today.
- **Phase 2 option B** (after proof + explicit approval): copy `/EFI/OC` (backup
  first) onto the internal 100M ESP and add a `Boot####` for `\EFI\OC\OpenCore.efi`
  with `efibootmgr` from Linux; OpenCore picker (`ScanPolicy=0`) then chainloads
  Fedora/Windows. Risks: ESP-full, Windows updates rewriting BootOrder — mitigations
  are the ESP tar backup below and keeping the USB EFI as the known-good fallback.
- **Phase 2 option C** (only with approval + full image): shrink Windows p3 and
  carve APFS onto the PM9A1 itself. Requires Delta A.6 (APFS MinDate/MinVersion)
  and a verified disk image first. Not planned now.
- Picker hygiene when sharing an ESP later: `.contentVisibility=Disabled`,
  `OCBtOrder` NVRAM ordering (QiRanChenk `README.md:68`), `LauncherOption` stays
  `Disabled` on USB (Bootstrap only after copying to a fixed ESP).

Backup/rollback points (create in this order, all inside the workspace):

1. `logs/esp-100m-backup-<date>.tar` — tar of the internal ESP contents (read via
   existing `/boot/efi` mount; no writes).
2. `git` init in workspace `build/` with SMBIOS excluded via `.gitignore`;
   every config change = one commit (`ocvalidate` clean before commit).
3. Two physical copies of the known-good USB EFI (installer stick + spare stick).
4. After macOS desktop works: APFS snapshot / clone of the external macOS disk
   before any nullarc-fork-branch experiments.

## Artifacts to generate from scratch

Nothing Victus-specific exists yet. Each item: what, why, how.

| Artifact | Why | How |
|---|---|---|
| DSDT dump (`dumps/DSDT.aml` + decompiled `.dsl`) | Source of truth for EC/BAT/AC/_S3/touchpad paths; every SSDT below derives from it | User-run `sudo acpidump` on Linux (unprivileged read is denied — verified) or SSDTTime on Windows; decompile with `iasl` in workspace |
| `SSDT-EC-VICTUS.aml` + `SSDT-USBX-VICTUS.aml` | Fake EC for Darwin (`ACID0001`, `_STA` gated on `_OSI("Darwin")`) + USB power props; templates: QiRan `ACPI-src/SSDT-EC-USBX-WUJIE.dsl`, iicto `SSDT-EC.aml`/`SSDT-USBX.aml` | Rewrite `External` paths to HP EC location from DSDT (Phoenix SBRG path is a hypothesis to verify, not a fact) |
| `SSDT-BAT-VICTUS.aml` (+ ACPI patch `_BIF→XBIF`) | Battery % needs correct EC field reads; iicto gave up here (SMCBatteryManager disabled) | Follow QiRan `ACPI-src/SSDT-BAT-WUJIE.dsl` byte-split method with HP offsets; enable `SMCBatteryManager.kext` only after kernel-log-clean test |
| `SSDT-AC0-VICTUS.aml` (conditional) + patch `_PSR→XPSR` | Only if HP `_PSR` calls ALIB and fails on Darwin like Wujie | Template `ACPI-src/SSDT-AC0-WUJIE.dsl`; gate on DSDT evidence |
| ACPI patch `XS3→_S3` (conditional) | QiRan sleep depends on it; HP F.07 may leave `_S3` intact or use Modern Standby only | String evidence in DSDT; do not copy blindly |
| `SSDT-PLUG-ALT` **or** `SSDT-CPUR` (pick one) | Processor-object fix for Zen 4 laptops; both bases ship one variant | QiRan `SSDT-PLUG-ALT.aml` vs iicto `SSDT-CPUR.aml`; choose by DSDT processor objects, never both |
| `UTBMap.kext` (+ enable `USBToolBox.kext`, keep `XhciPortLimit=False`) | macOS 12+ 15-port-per-controller limit; Victus has 3 xHCI controllers (`15b9/15ba/15c0`) plus internal camera/BT devices | USBToolBox tool (Windows/macOS) or manual mapping in macOS post-install with IORegistryExplorer; Linux-side pre-inventory: plug each physical port one-by-one and record `lsusb -t` topology (external ports need a user-supplied port map/photo) |
| Audio layout for ALC245 | Neither base matches: QiRan `alcid=21` (Conexant), iicto `alcid=29` (ALC235) | Codec dump first: user-run `sudo cat /proc/asound/card*/codec#0` (pin configs) saved to `logs/`; check AppleALC supported-codec list for ALC245 layouts; A/B `alcid=NN` boot-args (and/or `layout-id` DeviceProperty at the `1022:15e3` HDEF path); method = iicto's AppleALC+SimpleHDA combo, fallback profile = its `config.vhda.plist` (VoodooHDA_BL). Layout IDs for ALC245 are **unverified guesses until tested** — do not pre-commit |
| Touchpad enablement (ELAN `04F3:321A`) | May need GPIO/interrupt handling beyond stock VoodooI2C | DSDT: I2C device `_HID`, `_CRS` interrupt, GPIO `_DSM`; test order: (1) stock VoodooI2C 2.9.1 + VoodooI2CHID (QiRan combo), (2) add `-vi2c-force-polling` (iicto TPDD trick), (3) custom GPIO SSDT if both fail. iicto's patched VoodooI2C is a last resort (binary provenance) |
| SMBIOS + ROM | Unique identity; ROM = RTL8168 MAC | GenSMBIOS/`macserial` built locally; MAC from Linux `ip link` |
| (later) `SSDT-DGPU-OFF` | RTX 3050 in a Phoenix laptop is untested by both bases; may need power-off for sleep/battery | Only if boot/sleep evidence demands it; macOS has no driver for `10de:25ac` regardless |
| (later) HDMI/USB-C external display | Victus HDMI is wired to the dead dGPU; USB-C DP is on the AMD iGPU | QiRan `tools/hdmi` is Wujie-wiring-specific; treat as research project, not a graft |

## Risks

- **760M (Hawk Point, rev c6) vs 780M (Phoenix)**: same PCI ID `1002:1900`/GFX1103,
  different CU count and likely different DCN/SMU firmware tables. nullarc may
  enumerate it, partially work, or panic. Fallback = firmware-framebuffer installer
  only (no usable desktop). This is the project's #1 technical risk.
- **UMA size**: Victus currently 512M; iicto's PhxBringup assumes 1GB vis pool and
  warns against enlarging UMA. If HP BIOS exposes no UMA setting, Build 48 may fail
  where upstream nullarc 0.4.0 (QiRan's documented 512M machine) works — hence the A/B.
- **Locked HP BIOS**: Above 4G, Fast Boot, VMD/RST, Graphics mode all unknown.
  Both bases use `ResizeGpuBars=-1` and no `npci=` (mikigal's `npci=0x2000` is a
  desktop-Above4G workaround — do not import it). If Above-4G-style BAR limits bite,
  PhxBringup allocation is the symptom to watch.
- **External display expectations**: HDMI-out will almost certainly never work
  (dGPU-wired, unsupported). Internal eDP + iGPU is the display story; USB-C DP is
  a maybe. Set this expectation before install, not after.
- **Sleep graft risk**: QiRanChenk warns a failed sleep can wedge the Wi-Fi card
  until full power drain (`README.md:108`). On Victus the same class of failure
  could hit EC/RTL8852BE. Sleep stays disabled until Phase 1 testing with the
  machine on AC power and a recovery plan.
- **Patched-fork trust**: iicto's `AirPort_RTW89` and `VoodooI2C` are locally
  modified binaries (`README.md:144,151`); QiRan's `AirportMtkWlan`/CPU kexts have
  public source patches (`repos/QiRanChenk…/patches/`). Prefer source-reviewed
  builds; at minimum record sha256 of every kext used.
- **macOS updates wipe the Metal plugin** (documented by both Phoenix repos).
  No `softwareupdate` until the phxboot autorestore patch (Delta C) is in place.
- **BT**: Realtek USB BT has no macOS driver in any base. Phase 0/1 = no BT.
  Options later: supported USB dongle or M.2 card swap (only slot is taken by SSD
  + Wi-Fi card is combined RTL8852BE — a swap means losing Wi-Fi or BT choice).
- **PM9A1 internal install** (only if Phase-2 option C): APFS MinDate bug (#1753)
  without the Delta A.6 values; plus 100M ESP problem above.

## Open questions (for the user)

BIOS (screenshots of every F10 tab please — planning only, **no changes yet**):

1. Does F10 show an `Advanced` / `AMD CBS` / `GFX Configuration` page? Options for
   Above 4G Decoding, UMA Frame Buffer Size (current value? it reads 512M now),
   Fast Boot, Secure Boot (exact toggle wording), Wake-on-LAN/USB, PXE boot?
2. Is there any `Graphics`/`Switchable Graphics`/`Hybrid Graphics` setting
   (dGPU enable/disable)?

Hardware/logistics:

3. Spare USB SSD enclosure (+ spare SSD) available? Size? If not, largest USB
   stick you can dedicate (installer needs one wiped; target ideally another)?
4. Physical port inventory: how many USB-A, USB-C/DP, HDMI ports, and where
   (photo of both sides helps the USB map later).
5. Internal panel native resolution/refresh (for HiDPI targets)?
6. RAM size? (Not recorded yet; affects nothing structural, useful for notes.)

Permissions/confirmations for later phases (not now):

7. OK to run `sudo acpidump` and `sudo cat /proc/asound/card*/codec#0` on Linux
   and save dumps into this workspace?
8. External-USB-only macOS for Phase 0/1 acceptable? Any deadline by which macOS
   must live on the internal PM9A1 (which would trigger the Option-C discussion)?
9. Is the Windows install on p3 still needed daily, or is Fedora the daily driver
   to protect above all?
10. BT needed in Phase 1 (dongle acceptable), or fine to defer?

## Verification criteria

Phase 0 (installer) is done when **all** hold:

- `ocvalidate` reports zero errors for the built `config.plist`; plistlib diff vs
  iicto original is reviewed and Delta A items 1–9 are visibly present.
- Installer USB (Method 1) boots via F9 from a USB-A port to the Tahoe installer
  (profile A or B, recorded in `logs/`), sees the external target disk, and
  completes installation + reboot stages.
- First macOS desktop reached (firmware framebuffer acceptable at this stage);
  Fedora still boots identically with the macOS disk removed.

Phase 1 (usable desktop) adds:

- Metal acceleration active: `system_profiler SPDisplaysDataType` shows the 760M
  Metal-supported (not software renderer); no WindowServer crash loop in logs.
- Network: RTL8852BE associates to a WPA/WPA2-personal mixed AP; RTL8168 Ethernet
  links at gigabit (`en0` up).
- Input/audio basics: keyboard, brightness keys, touchpad cursor movement
  (gestures may lag), speaker playback and mic input audible (layout per Artifacts).
- Battery percentage correct **only after** the Victus BAT SSDT stage; sleep test
  is Phase-1-exit optional and only via the QiRanChenk S4 recipe on AC power.
- macOS update survival: one minor OTA update applied with phxboot autorestore in
  place, Metal still present after reboot.

Explicit non-goals for Phase 0/1: HDMI-out, Bluetooth, AirDrop/Handoff,
USB4 devices, internal-PM9A1 install, any BIOS setting change, any change to
the internal ESP or `efibootmgr` entries.
