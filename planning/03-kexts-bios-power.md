# 03 — Non-GPU kexts, BIOS settings, power/sleep plan (HP Victus 15-fb2xxx)

Target: HP Victus 15-fb2xxx, Ryzen 5 8645HS (Zen4 Phoenix, 6C/12T), Radeon 760M
(`1002:1900`), RTX 3050 (`10de:25ac`), RTL8852BE Wi-Fi (`10ec:b852`) + Realtek USB BT
(`0bda:b85c`, dead on macOS stock), RTL8111/8168 Ethernet (`10ec:8168`), ALC245 audio
(`10ec:0245`, subsystem `103c:8c2f`, AMD HDEF `1022:15e3`), ELAN I2C-HID touchpad
(ELAN07FB), PS/2 keyboard, UVC camera (`30c9:0069`), Samsung PM9A1
(MZVL2512HCJQ-00BH1, fw HPS4NGXH, SMART used 10%). BIOS AMI F.07 (2025-06-27),
Secure Boot OFF, IOMMU active, `AmdSetupPHX`/`AMD_PBS_SETUP`/`AodSetupPhx` efivars
present, UMA 512M. Goal: macOS Tahoe 26 (last x86) via OpenCore.

Status: planning only. No BIOS writes, no installs, nothing outside
`/mnt/dataaaaaa/hackintosh/` was modified. This doc aligns with
`planning/01-efi-installer.md` (base EFI, APFS, kernel patches) and
`planning/04-milestones-risks.md` (gates M0–M8); §references below use those gates.

## Findings

Clones inspected (pre-existing in `repos/`, shallow):

| Repo dir | What was used |
|---|---|
| `repos/RTLAirLink` (xnpty/RTLAirLink) | `README.md`, `docs/INSTALL.md` — load order, BroadTek conflict, BT section |
| `repos/AirportRTW` (souissiak1-maker/AirportRTW) | `README.md`, `docs/NATIVE_WIFI_PORT.md` — Tahoe frontend status, DMA/VT-d review |
| `repos/AirPort_RTW89` (FranciumOS-org/AirPort_RTW89) | `README.md` — BroadTek requirement, manual install order, sleep untested |
| `repos/victus-fa0xxx` (TrDiTu/Hackintosh-victus-15-fa0xxx) | `README.md`, `docs/BUILD-LOG.md`, `docs/POSTINSTALL-RUNBOOK.md`, `docs/DRIVER-MATRIX.md`, `EFI/OC/config.plist` (parsed) — ALC245 audio history, EC/battery, touchpad, camera |
| `repos/wujie15xa-kexts` (QiRanChenk/MECHREVO-WUJIE15XA-8745HS) | `README.md`, `EFI/OC/config.plist` (parsed), `ACPI-src/*.dsl`, `src/WujieSleepPolicy/`, `src/WujieXhciIntx/` — sleep, USB INTx, CPPC, battery SSDT |
| `repos/Smokeless_UMAF` (DavidS95/Smokeless_UMAF) | `README.md` only — HP support/risk status (see BIOS section; no HP-specific entry in that README) |

Key cross-repo facts:

1. **All three Wi-Fi candidates target the same hardware and the same legacy
   stack.** RTLAirLink and AirPort_RTW89 both need the OCLP legacy families
   (`IOSkywalkFamily` blocked, `IO80211FamilyLegacy` + `AMFIPass` injected) and
   `SecureBootModel=Disabled` + `-amfipassbeta` on Tahoe. AirportRTW instead
   uses an experimental native Tahoe frontend (no legacy stack claimed in its
   README load order: Lilu → AMFIPass → AirportRTW).
2. **Only one Wi-Fi driver at a time.** All three drive the same `rtw89`
   firmware. Stacking any two (or leaving a previous driver's kext enabled)
   is the fastest way to a panic/boot loop. Change one variable per boot
   (04 gate discipline).
3. **ALC245 on Tahoe is solved twice over by the Victus fa0xxx project**
   (same codec `10EC:0245`, different subsystem `103C:8A4F` vs ours `103C:8C2F`):
   AppleALC layout 11 + OCLP Modern-Audio root patch worked, then the owner
   replaced it with VoodooHDA 3.6.8 in `/Library/Extensions` ("more stable
   than root patching"), ending with zero root patches
   (`victus-fa0xxx/docs/BUILD-LOG.md` build-30/31/45 entries,
   `POSTINSTALL-RUNBOOK.md` §5/§7). Wujie15XA proves the other route on Tahoe:
   AppleALC + SimpleHDA (`alcid=21` for SN6140).
4. **Phoenix firmware has no usable S3** (DSDT `_S3` renamed `XS3_`).
   Wujie15XA ships a complete, documented S4-hibernate stack
   (`WujieSleepPolicy.kext` + ACPI `XS3_`→`_S3_` + `HibernateMode=Auto` +
   patched-nullarc `hibernate-resume` branch + `tools/phxwake`).
   Victus fa0xxx (Intel, no `_S3` either) documents the failure mode when
   none of that is present: `pmset sleepnow` only turns the display off,
   fans/power LED stay on, Sleep Count stays 0 (`BUILD-LOG.md` 2026-11-15).
5. **AMD xHCI interrupt quirk is real and toys are ready.** Wujie15XA:
   `PhxXhciKick` polls (2 ms ≈ +0.4 W, 8 ms = laggy mouse); repo's own
   `WujieXhciIntx` switches 15b9/15ba/15c0/15c1 controllers from MSI to INTx
   so HID events interrupt properly. Our machine has exactly those
   controllers (01 §Findings, lspci-verified).
6. **Both reference EFIs (Wujie, Lecoo) set `DisableIoMapper=true`** and
   Victus fa0xxx's log shows AppleVTD mode (`false`) breaking PCIe DMA
   (Wi-Fi/Ethernet invisible) on at least one build. Keep conventional
   mode; do not chase AppleVTD. AirportRTW's own DMA review
   (`NATIVE_WIFI_PORT.md`) explicitly says VT-d support is *not* claimed.
7. **No reference repo ships a Victus USB map.** Ours must be built from
   Linux/Windows dumps (Victus fa0xxx's `docs/hw-dump/usb-map-*` method:
   sysfs `_ADR`/peer pairing) and verified on macOS.
8. **Kernel-patch core count:** Wujie/Lecoo force 8 cores; 8645HS is 6C.
   The `06` substitution is mandatory (see 01). Not repeated in detail here.

## Wi-Fi/BT decision

### Decision ladder (try in this order, one at a time)

**1st choice — RTLAirLink (xnpty/RTLAirLink 1.1.1).**
Only candidate with *real-hardware verification on our exact card*:
"RTL8852BE (`10ec:b852`, `10ec:b85b`) — Tested & Verified" incl. AirDrop,
Instant Hotspot, Handoff, S3 sleep/wake claims, measured on Tahoe 26.7.1
(`repos/RTLAirLink/README.md` hardware table, `docs/INSTALL.md:5`).
All-in-one bundle (driver + `RTLAirBridge` + legacy families + tools),
installer enforces config and validates with `ocvalidate`
(`docs/INSTALL.md` "What is bundled"). Risks: vendor claims in README are
self-reported (no independent Victus/AMD report in-repo); license is
AGPL/GPL copyleft (matters only for redistribution, not personal use);
our BT USB ID differs (below).

Load order (Tahoe, from `docs/INSTALL.md` "Exact OpenCore Load Order"):

1. `Lilu.kext`
2. `RTLAirBridge.kext` (MinKernel 25.0.0) — **must pair with matching `RTLAirLinkFront` UUID, same release**
3. `IOSkywalkFamily.kext` (MinKernel 23.0.0)
4. `IO80211FamilyLegacy.kext` (MinKernel 23.0.0; `AirPortBrcmNIC.kext` plugin removed)
5. `AMFIPass.kext`
6. `RTLAirLink.kext` (25.0.0–25.99.99)
7. `RTLAirLink.kext/Contents/PlugIns/RTLAirLinkFront.kext`
8. optional `--with-bluetooth`: `BlueToolFixup.kext`, `RealtekBluetoothFirmware.kext`

Plus: `Kernel→Block` `com.apple.iokit.IOSkywalkFamily` Exclude/x86_64/MinKernel 23.0.0;
`Misc→Security→SecureBootModel=Disabled`; boot-arg `-amfipassbeta`.
On Tahoe 26.7.3 (25G342), if boot hangs at `boot-uuid-media`, also block
`AppleSkywalkAVB` + `AppleEthernetRL` (both RTLAirLink and AirPort_RTW89 docs warn).

**Hard conflict:** do **not** load `BroadTek.kext` (`org.franciumos.BroadTek`)
alongside `RTLAirBridge.kext` — both patch `/usr/sbin/bluetoothd` and corrupt
each other; the RTLAirLink installer actively removes BroadTek
(`docs/INSTALL.md`, README "Important — do not load BroadTek.kext").

**2nd choice — AirPort_RTW89 (FranciumOS-org).**
Same AWDL lineage (credits RTLAirLink in-repo); "works every day on the
RTL8852BE it is developed on", Tahoe 26.7.x AirDrop/Handoff verified there
(`repos/AirPort_RTW89/README.md`). More manual: own Kext Installer, and
**AirDrop-from-iPhone/Handoff additionally needs `BroadTek.kext`** after Lilu
+ `-broadtekp2poff` (without it "the iPhone never lists the Mac").
Sleep/wake explicitly *untested* there (vs RTLAirLink's S3 claims — moot for
us, we have no S3; see Sleep). Manual order: Lilu → IOSkywalkFamily →
IO80211FamilyLegacy → AMFIPass → AirPort_RTW89 → Front plugin (+ OwlyAirLinkBridge
and BroadTek for AirDrop). Pick this if RTLAirLink misbehaves on AMD/HP
specifically; expect to debug BroadTek pairing (bridge/front build mismatch
symptom: `OwlyEB1FrontendVerified=No`).

**3rd choice — AirportRTW (souissiak1-maker).**
Simplest install (Lilu → AMFIPass → AirportRTW, `SecureBootModel=Disabled`),
lists RTL8852BE, and per prior research is used on Victus 15-fa2xxx.
But its Tahoe support is labeled "experimental native Wi-Fi frontend"
(Sequoia 15.2+/Tahoe 26.x) and its `docs/NATIVE_WIFI_PORT.md` states plainly
that AppleVTD/DMA correctness is *not* established (bounce buffers, no
`IODMACommand` mapping). AirDrop/AWDL maturity is not documented at parity
with the two above. Use only as fallback if both AWDL-lineage drivers panic
on this machine. (Note: it is a different codebase from AirPort_RTW89 —
similar names, do not mix kexts.)

Explicitly **not** chosen as primary: Lecoo's patched AirPort driver route
(mentioned in 04 as M4 primary there). Reason: in our clones the only
8852BE-on-Tahoe drivers with in-repo hardware proof are RTLAirLink /
AirPort_RTW89; if the main EFI plan (01) already lands Lecoo's driver, run
*that alone* first and do not stack — the ladder above applies the moment
it fails. One driver, one test, one rollback.

### Bluetooth plan

Facts: BT is a USB function of the combo card (`0bda:b85c`, Realtek). Stock
macOS has no Realtek BT driver.

- **Step 1 (try first, zero cost): RTLAirLink `--with-bluetooth`** installs
  `BlueToolFixup` + `RealtekBluetoothFirmware` + `-btlfxallowanyaddr`.
  Caveat found in `docs/INSTALL.md` "Bluetooth on RTL8852BE": v1.1.1
  explicitly matches `0BDA:B86A` (RTL8852BE-VT); **ours is `B85C`** — a
  different module revision. It may just work (same firmware family) or may
  need an `IOKitPersonalities` entry injected into
  `RealtekBluetoothFirmware.kext/Contents/Info.plist` (the documented B86A
  procedure is the template). Prerequisite either way: the internal BT USB
  port must be present in our USB map (type 255/internal) — otherwise
  "no Bluetooth controller" in System Information proves nothing about the
  driver. RTLAirBridge's built-in BT5 Continuity patch is what makes
  AirDrop/Handoff listing work over this Realtek BT (no Broadcom needed).
- **Step 2 (fallback, reversible): USB BT 5.0 dongle.** RTLAirBridge docs
  claim Continuity works on "third-party BT 5.0 dongles/combo cards without
  Broadcom VSCs" via its bridge patch. Costs one USB port permanently;
  wake-from-USB behaviour needs testing. Buy-returnable class hardware.
- **Step 3 (only if internal BT is a hard requirement): swap M.2 card to
  Intel AX210.** Prior research: Victus 15 (2024) uses M.2 E-key per
  laptoprepairworld, and the 8852BE's two antennas are reusable. Risks:
  (a) HP consumer whitelist history — worst case POST halts with
  "Unsupported wireless device" until the old card goes back (test-boot
  the AX210 in BIOS *before* any driver work; keep the Realtek card +
  screws in a labeled bag); (b) swapping combo card changes Wi-Fi driver
  story entirely (AirportItlwm-Tahoe route, cf. Victus fa0xxx which
  already did exactly this swap and documented it) — i.e. Step 3 forfeits
  the RTLAirLink advantage. **Recommendation: do not swap to chase BT;
  dongle (Step 2) covers BT-only needs without touching Wi-Fi.**

## Audio plan (ALC245 on Tahoe)

Tahoe removed `AppleHDA.kext`; AppleALC alone produces no sound (Victus
BUILD-LOG build-30 note). Three proven restoration routes exist for this
codec family. Layout facts for ALC245 (`10EC0245`) from AppleALC 1.9.8 via
`victus-fa0xxx/docs/BUILD-LOG.md:721`: only three layouts exist —
**11** (Lenovo, soto2080), **12** (Lenovo), **13** (HP Omen 2020, lunjielee).
None is for HP subsystem `8C2F` (or their `8A4F`). Measured on 8A4F:
layout 13 → speakers silent, headphone quiet + left-channel only, no mic;
**layout 11 → speakers + internal mic work**, headphone still left-only
(unresolved: layout vs jack/hardware — untested with a second headset).

Decision ladder (test in order; never run two routes simultaneously —
VoodooHDA and AppleHDA-family fight over the same HDA function, cf.
Victus NMXAudio/VoodooHDA incident `BUILD-LOG.md:1278`):

**Route A (first try) — VoodooHDA 3.6.8 in `/Library/Extensions`.**
Victus fa0xxx final state: installed post-install (`POSTINSTALL-RUNBOOK.md`
§7), owner verdict "more stable than root patching", machine ended with
**zero root patches**. No EFI change, no layout-id, trivially removable
(`rm -rf` + AuxKC rebuild). Downsides: generic mixer (no AppleHDA-style
jack/headphone logic), volume-key and mic quality are whatever VoodooHDA
guesses; HDMI-audio child function needs care (below). This is the
fastest reversible win for gate M3.

**Route B (if A fails mic/jack/stereo) — SimpleHDA 1.0.0 + AppleALC.**
Wujie's proven Tahoe route (SN6140, `alcid=21`: speakers + internal mic).
SimpleHDA restores real `AppleHDA`, so AppleALC layouts apply:
try **11 → 12 → 13** via DeviceProperty `layout-id` on the HDEF PCI path
(find it with `ioreg` once macOS boots; do not copy Wujie's
`Pci(0x8,0x1)/Pci(0x0,0x6)` path — different machine). Use
`layout-id` DeviceProperty rather than `alcid=` boot-arg if boot-args get
long (Victus hit the 228-char Lilu limit; 01's config is already long).
Caveats: SimpleHDA has no license file and embeds Apple binaries (reason
the Victus team rejected it; acceptable for personal use, do not
redistribute); and **do not combine with bootloader-injected
`VoodooHDA_BL`** — Wujie warns its bundled IOAudioFamily breaks SimpleHDA's
internal-audio driver (`wujie15xa-kexts/README.md:132`).

**Route C (last) — OCLP Modern-Audio root patch + AppleALC.**
Victus-proven (build-30/31): OCLP installs `AppleHDA` 26.0b1 from the KDK.
Cleaner audio stack than B in principle, but every macOS update wipes it
and it must be re-applied (with network + KDK download). Prefer B over C
unless B fails on this specific HDEF.

HDMI audio: internal HDEF is `1022:15e3`; the ATI HDMI-audio function
(`1002:aa01`, dGPU side) is expected dead (dGPU off — GPU plan), and the
iGPU HDMI-audio function (`1002:1640` on Wujie) may appear via AMD side.
If Route A grabs everything, fine; if it grabs the wrong function, restrict
its `IOPCIMatch` to the internal HDEF only (Wujie's HDMI trick, README:132)
and treat HDMI audio as a separate later task — not an M3 blocker.

Acceptance per route: internal speakers audible/stereo, internal mic picks
up voice (Sound input meter + a recording), headphone **both** channels
(test with two headsets to separate layout vs jack before blaming layouts).

## Input / camera / battery / USB / CPU / storage plans

### Input (touchpad, keyboard, brightness)

- **Touchpad ELAN I2C-HID (ELAN07FB):** `VoodooI2C` + `VoodooI2CHID`,
  load order per Wujie config: `VoodooInput`, `VoodooI2CServices`,
  `VoodooGPIO` (plugins) → `VoodooI2C` → `VoodooI2CHID`.
  Interrupt mode first (GPIO IRQ via `TPD0._CRS` GpioInt — Victus fa0xxx
  proved GPIO mode works once `OSI(Darwin)` is true via SSDT-XOSI, and
  later removed `force-polling` with no regression, `BUILD-LOG.md`
  build-32/33). Fallback if gestures freeze/jitter: `-vi2c-force-polling`
  boot-arg (Wujie-era documented) or `force-polling` DeviceProperty on the
  AMD I2C controller. Polling costs wakeups/battery — last resort, not default.
  Note: upstream VoodooI2C 2.9.1 lacked some AMD/Intel controller IDs that
  the lzhoang2801 fork added (Victus STATE.md) — verify 15e4/15e5-class AMD
  I2C controller presence in the chosen build's Info.plist before blaming ACPI.
- **Keyboard PS/2:** `VoodooPS2Controller` + `VoodooPS2Keyboard` plugin
  **only** (no PS/2 trackpad plugin — ours is I2C). Both reference EFIs do this.
- **Brightness keys:** `BrightnessKeys.kext`; on Wujie the EC `_Q14/_Q15`
  queries are forwarded in `SSDT-EC-USBX-WUJIE.dsl`. HP EC query numbers will
  differ — extract from DSDT dump before copying that SSDT. Acceptance:
  F2/F3 (or Fn+arrows on Victus layout) change backlight smoothly, no stuck-at-max.

### Camera

HP Wide Vision HD (`30c9:0069`) is plain UVC — **no kext needed** (Victus
fa0xxx: worked on build-31 with zero EFI changes; `DRIVER-MATRIX.md` #18).
Only requirement: camera's USB port must be in the USB map as internal (255).
Known cosmetic risk: image upside-down in Photo Booth (Wujie documents this
on its UVC cam) — accept or flip later; not a blocker. If third-party apps
can't get picture, that's the AMFI/TCC grant path (Wujie `tools/tcc/`),
separate from drivers.

### Battery / EC

Two working patterns for HP 16-bit EC fields, pick after DSDT dump:

- **(Preferred first try) ECEnabler + SMCBatteryManager.** Victus fa0xxx
  uses `ECEnabler 1.0.6` (EC 16-bit fields `BADC/BFCC/MBCV/MBRM/MCUR` in their
  DSDT) + `SMCBatteryManager`, verified working build-05 (`DRIVER-MATRIX.md`
  #22). HP EC firmware is shared across Victus lines → likely identical
  16-bit fields here. ECEnabler has no license file (personal use OK).
- **(Fallback) Wujie-style SSDT-BAT.** Splits 16-bit EC fields into bytes,
  renames `BAT0._BIF→XBIF`, adds `SSDT-AC0` (`_PSR→XPSR` to bypass ALIB) and
  `SSDT-EC-USBX` (fake EC for Darwin) (`ACPI-src/SSDT-BAT-WUJIE.dsl` etc.).
  Path/offset differences on HP (`\_SB.PC00.LPCB.EC0_` class vs Wujie's
  `PCI0.SBRG.EC0`) mean this SSDT must be authored from *our* DSDT, not copied.

Also required on AMD: `SSDT-EC-USBX` (fake EC device) + `SSDT-PLUG-ALT`
(from reference EFIs, verify against our DSDT). Acceptance: battery % in
menu bar tracks reality, `pmset -g batt` sane, unplug→% drops and AC icon
flips, 5-min idle drain plausible. AC-adapter detection is part of the
test (SSDT-AC0), not an afterthought.

(Ethernet, for completeness: `RealtekRTL8111.kext` (Mieze) + `DisableIoMapper=true`
conventional mode — Victus fa0xxx verified; enables the OCLP/KDK download
path if ever needed and is our wired fallback if Wi-Fi fails.)

### USB / xHCI

- Controllers `1022:15b9/15ba/15c0/15c1` (01, lspci-verified) — exactly the
  set WujieXhciIntx targets.
- **Map first, inject second:** build `UTBMap.kext` with USBToolBox from
  real port dumps (Linux sysfs HS/SS peer pairing method, Victus BUILD-LOG
  build-33; or macOS USBToolBox once installer boots). Internal devices
  (camera, BT) = type 255. Respect the 15-port-per-controller limit;
  `XhciPortLimit=true` only while mapping/discovering, **false** in final
  config (both reference EFIs ship it false). No map exists in any clone —
  do not copy a foreign UTBMap.
- **Interrupts:** prefer repo's **`WujieXhciIntx`** (source MIT in
  `wujie15xa-kexts/src/WujieXhciIntx/`): switches MSI→INTx, HID interrupt
  filter on work loop, storm protection, auto-restore after wake.
  Boot-args (Wujie): `phxkick=0 wujiexhci=1` (switch happens ~45 s after
  load; built-in 2 ms polling covers the gap). Fallback if INTx storms or
  devices vanish: remove `wujiexhci=1`, set `PhxXhciKick` `phxkick=2000`
  (accept ~0.4 W idle cost / slightly laggy mouse at 8 ms).
- Acceptance: mouse/keyboard with no polling lag, USB-A thumb drive at
  USB3 speeds (`SPUSBHostDataType` — Tahoe renamed the profiler class),
  camera + BT enumerate, devices survive replug and (later) S4 wake.

### CPU power / TSC

From Wujie config (parsed): 24 enabled AMD kernel patches (algrey core set,
CaseySJ `probeBusGated` incl. Tahoe 26.0+ variant, Visual/laobamac
non-monotonic-time patches incl. 26.4+ split, PAT fixes) + `ProvideCurrentCpuInfo=true`.
Apply 01's mandatory change: core-count replace bytes **8 → 6** for 8645HS.

- **Power management:** patched `AMDRyzenCPUPowerManagement` (Wujie fork of
  SMCAMDProcessor `029ef3a`, `patches/smcamd-idle-mode.patch`) with
  **`ryzenidle=1`** (hlt idle; upstream default 0, CC6 mode 2 caused stale
  display + higher draw on Wujie). Plus `SMCAMDProcessor`, `AppleMCEReporterDisabler`.
- **CPPC (stage 2, optional):** `PhxCPPC.kext` (nullarc PR #21) + Wujie's
  `tools/cppcd` keeper service for energy-performance preference. Coupling
  warning: PhxCPPC comes from the GPU stack (nullarc) — version-match it
  with whatever nullarc build the GPU plan lands; do not cherry-pick alone.
- **TSC:** no `ForgedInvariant` in either inspected AMD EFI; the
  Visual/laobamac `thread_invoke` patches already remove the
  non-monotonic-time panic class. Add ForgedInvariant **only** if a
  TSC/non-monotonic panic appears despite patches — unnecessary moving parts
  on Zen4/Tahoe otherwise.
- Acceptance: no `non-monotonic time` panic in 24 h mixed use, idle draw
  sane (compare after sleep stack lands; Wujie's whole-machine idle target
  was ~14.5 W with screen off, CPU package ~7 W).

### Storage

- `NVMeFix.kext` (both reference EFIs carry 1.1.3) — PM9A1 power states/APST.
- **APFS MinDate/MinVersion must be set before first install to the PM9A1:**
  `UEFI→APFS MinDate=20200306`, `MinVersion=1412101001000000` (01 §Findings:
  PM9A1 + OC APFS-driver bug #1753; Wujie's `-1/-1` works on *their* SSDs —
  do not copy that here). Firmware HPS4NGXH is recent and SMART is clean
  (10% used), but the setting is free insurance against an installer/crash
  corrupting the only internal disk.
- Optional, after PCI paths confirmed on *our* machine: Wujie's
  `pci-aspm-default=2` (ASPM L1) DeviceProperties on NVMe root ports.
  Paths differ per board — derive from `lspci`/ioreg, don't copy strings.
- Note division of labour: disk *placement* (single M.2 slot vs external
  macOS target) is decided in 01/04; this doc only requires the above
  settings wherever macOS lands.

## Sleep decision ladder (S4 hibernate vs disablesleep)

Hardware constraint: no `_S3` in firmware (Phoenix `XS3_` rename — verify on
our DSDT dump; both Wujie and Victus-acpi-dump evidence say Phoenix/HP
firmware omits it). macOS without the rename *refuses* to sleep
(`kPMPCIUnsupported`, Wujie README:100). Default `hibernatemode 3` with no
real S3 = fake sleep: display off, fans on, battery drains (Victus fa0xxx
measured exactly this). So the ladder is:

| Level | Config | When |
|---|---|---|
| **L0 — disablesleep (bench only)** | `sudo pmset -a disablesleep 1`, nothing else. Lid-close = display off only; system stays on. | Installer bring-up, graphics debugging, any day work is supervised on AC. **Never transport closed on battery** (heat/drain). |
| **L1 — reject fake sleep** | Do nothing special. `pmset sleepnow` will *appear* to sleep but Sleep Count stays 0. | Never accept this as "sleep works". Useful only as diagnostic evidence of missing `_S3`. |
| **L2 — S4 hibernate (target)** | Full stack below. | After GPU accel stable (04 gate M7), on AC, supervised, with LKG EFI + backup in hand. |

**L2 stack (all pieces required, from `wujie15xa-kexts/README.md` "Sleep" §):**

1. ACPI patch `XS3_` → `_S3_` (DSDT only) — lets macOS *start* sleep; S3 itself is never entered.
2. `WujieSleepPolicy.kext` right after Lilu — registers sleep policy before
   X86PlatformPlugin (hibernate if `hibernatemode=25`, else cancel sleep;
   never selects S3) and copies the hibernate key `IOHibernateRTCVariables`
   into NVRAM at power-down (PCs lack Mac RTC storage; without this,
   `boot.efi` fails `EB|H:FAIL` and resets). On wake it re-runs
   `EC0._REG(3,1)` — **verify our EC device path from DSDT** (Wujie's is
   PCI0.SBRG.EC0; HP's is likely different — patch source is in
   `src/WujieSleepPolicy/`, MIT).
3. OpenCore `Misc→Boot HibernateMode=Auto`, `HibernateSkipsPicker=true`.
4. `sudo pmset -a hibernatemode 25 standby 0 autopoweroff 0 powernap 0 disablesleep 0`.
5. **Patched nullarc** — QiRanChenk/nullarc `hibernate-resume` branch
   (PhxBringup + PhxAccel: GPU submission suspend, VMID rebind, framebuffer
   gate release on wake). *Dependency:* this couples sleep entirely to the
   GPU plan landing that fork — upstream nullarc 0.4.0 alone does **not**
   give working hibernate resume. Coordinate branch choice with GPU plan.
6. `tools/phxwake` service — re-runs GPU init ~3 s after each wake + triggers EC fix.

Operational warnings (Wujie, verbatim substance): wake is by **power button**
only; **never test hibernate with `-v`/`debug=0x100`** (hangs on entry —
keep `keepsyms=1` for daily use, it is not the same thing); one failed sleep
can wedge the combo Wi-Fi card until full power-off (unplug, hold power
20 s). Resume-to-desktop measured ~2 s after kernel restore on Wujie.

**Decision rule:** attempt L2 once GPU is stable (M7). Pass bar: 10×
lid-close + 10× idle-triggered hibernate/wake cycles, AC and battery,
≤~5 s to desktop, Wi-Fi/BT/USB/audio all back without replug.
Fail twice → fall back to L0 + documented "shut down for transport"
habit, and record sleep as *waived* (04 M7 exit allows this). Do not
half-enable L2 (e.g. XS3 patch without SleepPolicy) — that re-creates
either refused sleep or unresumable S3 attempts.

## BIOS settings table

How to verify in F10 (HP AMI F.07): power on → tap `Esc` → `F10` Setup.
Tabs are typically **Main / Security / Advanced / Boot** (exact tab names
to confirm from user photos — several items below live only under
Advanced submenus or not at all). Photograph *every* page before changing
anything (04 M0). ⚑ = needs a user screenshot to resolve current state.

| Item | Required value | Why | Current known state (this machine) | Verify in F10 |
|---|---|---|---|---|
| Secure Boot | **Off** | Unsigned OpenCore/kexts (RTLAirLink legacy families, nullarc) can't load under SB; OC `SecureBootModel=Disabled` is the plist-side twin | **OFF** (verified: efivars/brief; keep off) | Security tab → Secure Boot Configuration ⚑ photo to confirm still off after any BIOS update |
| Fast Boot | **Disabled** during install/debug | Fast Boot skips USB init delays — installer USB/BT keyboard can be missed; also hides the Esc/F9 boot-menu window | Unknown ⚑ | Advanced or Boot tab → Fast Boot. Re-enable only after everything is final |
| CSM (Compatibility Support) | **Disabled** (pure UEFI) | OpenCore `UEFI` drivers need CSM off; CSM-on breaks GOP/OC boot paths on modern AMI | Unknown ⚑ (likely absent/off on F.07 — many HP consumer BIOSes hide it) | Advanced → CSM / "Legacy Support". If no such item exists, record "absent" and move on |
| Above 4G Decoding | **Enabled** if present | iGPU BAR + NVMe + PCIe devices above 4G; OpenCore `IncreasePciBarSize` quirk is the workaround if hidden | Unknown ⚑; efivar `AmdSetupPHX` exists → setting exists in Setup database, probably **hidden** menu | Advanced → Chipset/PCIe submenu. If absent: leave default, consider `IncreasePciBarSize` quirk *only if* a device-probe failure demands it (off by default in both ref EFIs) |
| VT-d / IOMMU | Leave **Enabled** in BIOS; do not chase AppleVTD | We run `DisableIoMapper=true` (conventional DMA) everywhere — Wi-Fi/Ethernet/USB kexts are built/tested for it; AppleVTD mode broke DMA on Victus fa0xxx build-07 | **IOMMU active** (Linux DMAR/IVRS present per brief); BIOS toggle visibility unknown ⚑ | Advanced → CPU Configuration → SVM/IOMMU (AMD says "IOMMU"). Record state; change nothing for install |
| SVM (Virtualization) | **Enabled** if present | Needed later for VMs (Fusion/UTM/Parallels-class) and some AMD power features; harmless to macOS when on | Unknown ⚑ (default usually enabled on Ryzen mobile) | Advanced → CPU Configuration → SVM Mode |
| VMD / RST / SATA mode | N/A on AMD Phoenix (no Intel VMD/RST); **AHCI** if a SATA-mode item exists | macOS has no RST driver; NVMe boot must stay enabled. If a "RAID" toggle ever appears, it must be off/AHCI | Unknown ⚑ but expected absent (AMD platform) | Advanced → SATA Configuration. Absence = expected, note it |
| UMA / iGPU frame buffer | **512M initially**; raise to 1G/2G only if GPU plan needs it (HiDPI scaled modes eat VRAM; Wujie's scaled-mode math assumed a 512M UMA) | 760M shares system RAM; too-small UMA = firmware-FB glitches, too-large = less RAM for macOS. 512M is also the current Linux-reported value | **512M** (amdgpu sysfs per brief; BIOS item visibility unknown ⚑) | Advanced → AMD CBS/PBS → UMA Frame Buffer Size, *if exposed*. If hidden → UMAF question (below), last resort only |
| Wake on LAN / Wake on USB | **Disabled** initially | Dark-wakes kill S4 hibernate reliability and drain battery; S4 wakes by power button anyway. USB wake (keyboard) revisit after sleep works | Unknown ⚑ | Advanced → Wake Up Events / Power Management |
| USB4 / Thunderbolt | Leave **default** (do not toggle blind) | No Thunderbolt support on AMD macOS regardless; USB-C DP-alt/PD is EC-driven, not this toggle. Changing it blind on HP firmware is a common no-POST story | Unknown ⚑ (Victus fb2 USB-C is USB4-capable on some SKUs) | Advanced → USB Configuration. Record only |
| Graphics / Hybrid (MUX) | **Hybrid / iGPU-primary** if a choice exists; never Discrete-only | Internal panel must be driven by the AMD iGPU for nullarc; Discrete-only = black internal panel under macOS. dGPU-off for macOS is done by SSDT (GPU plan), not by breaking the panel path | Unknown ⚑ — panel-on-iGPU is the hardware wiring per brief, BIOS toggle may not exist on fb2xxx | Advanced/Chipset → Graphics Mode / Hybrid Graphics. Photo required |

Adjacent items worth photographing while in F10 (no change recommended now):
USB Boot (must be Enabled), PXE/network boot (off is fine), TPM/fTPM
(leave default; SecureBoot-off already verified), BIOS "Advanced" tab
presence at all (some F.07 builds expose a trimmed Advanced with USB Boot
but hide all AMD PBS/CBS — that determines whether UMAF is even needed).

### UMAF-on-HP risk and safe order

Evidence: `repos/Smokeless_UMAF/README.md` (DavidS95 fork of the original
Smokeless_UMAF) contains **no HP/Victus-specific entry**. Its warnings are
generic but severe: "Changing setting could lead to bricking your device…
for some of the more dangerous settings, you might need a proper reflash";
known-brick list includes `P0State Vid`, Curve Optimizer on locked APUs;
and a Dell-specific bug where UMAF creates a bogus BootManager "Misc Option"
that stops the normal BIOS loading (fix: Boot Manager → delete that entry).
Prior research in the assignment brief reports Win-Raid threads of
Victus fb-2000 **freezing** inside UMAF — I could not re-verify that thread
from local clones (no HP mention in the UMAF repo; web search was
unavailable in this session), so treat the freeze report as *credible but
unverified*: consistent with AMI HP firmware hanging while enumerating the
exported AMD PBS/CBS HII forms. The presence of `AmdSetupPHX`,
`AMD_PBS_SETUP`, `AodSetupPhx` efivars proves those Setup forms exist in
this BIOS image — it does not prove UMAF's loader survives them on HP.

Safe order (do not skip steps):

1. **F10 photography first** (above). Many F.07 Advanced tabs expose more
   than expected; Above 4G/UMA may already be reachable without any tool.
2. **Visible-BIOS changes only, one per boot**, photograph before/after.
   Above 4G alternative if hidden: `IncreasePciBarSize` OC quirk — try
   software before firmware surgery.
3. **UMAF only if a hidden setting demonstrably blocks a gate** (e.g. UMA
   stuck at 512M causes GPU-plan failures that 512M tests prove).
   First session: boot UMAF from FAT32 USB, *browse AMD PBS/CBS, change
   nothing, exit without saving* — this tests the freeze risk with zero
   state change. Frozen → power-cycle, abandon UMAF on this machine.
4. If browsing survives and a change is truly needed: change **exactly one**
   item (UMA size), save, cold-boot to F10, photograph. Never touch
   P0State Vid / Curve Optimizer / PBO / memory timings on this locked
   mobile APU. Keep the old Wi-Fi card/PSU/time budgeted — recovery from a
   bad NVRAM variable on HP consumer boards can exceed a CMOS reset
   (battery pull does not clear all Setup variables); worst case is
   programmer-flash territory. That asymmetry is why UMAF is step 3, not 1.

## Risks

- **Dual rtw89 drivers / BroadTek+RTLAirBridge** → panic or dead AirDrop.
  Mitigation: one driver at a time, installer-managed, LKG EFI on separate USB.
- **RTLAirLink BT ≠ our module (`b85c` vs documented `b86a`)** → BT step-1
  may silently fail. Mitigation: USB-map check first, plist-injection
  template documented, dongle fallback ready. Never diagnose BT before
  USB map exists.
- **IOSkywalkFamily 25G342 hang** (`boot-uuid-media`) on newer Tahoe point
  releases → appears as "Wi-Fi driver broke boot". Mitigation: documented
  extra Block entries; keep Tahoe point release pinned once Wi-Fi works.
- **AX210 swap whitelist** → POST halt, machine down until card restored.
  Mitigation: reversible test-boot, dongle preferred, swap only with
  service-manual evidence (04 Q-list).
- **UMAF freeze/brick on HP AMI** → possible no-POST. Mitigation: safe
  order above; browse-only first session; one-change rule.
- **S4 hibernate half-configured** → refused sleep, unresumable S3 attempt,
  or battery-draining fake sleep in a bag. Mitigation: full L2 stack or
  L0 only; EC-path verification; no `-v` during sleep tests; 20 s power-hold
  recovery known in advance.
- **nullarc coupling** → sleep (hibernate-resume branch) and CPPC both
  depend on specific nullarc forks/branches. Mitigation: GPU plan owns
  branch selection; sleep gate M7 blocked until that lands.
- **VoodooHDA + SimpleHDA/AppleHDA double-grab** (or VoodooHDA_BL) → no
  audio or kernel panic on HDA probe. Mitigation: one route at a time,
  `kmutil showloaded` check each boot.
- **Wrong ALC245 layout** → silent speakers / left-only headphone / dead mic
  (all measured failure modes). Mitigation: 11→12→13 ladder, two-headset test.
- **USB map errors** (camera/BT port missing, >15 ports, XhciPortLimit left
  on) → phantom "driver" failures and panics. Mitigation: dump-derived map,
  final `XhciPortLimit=false`, port-by-port physical test.
- **ECEnabler vs SSDT-BAT choice made blind** → battery % garbage.
  Mitigation: DSDT dump decides; ECEnabler first (proven on Victus chassis).
- **APFS MinDate skipped** → installer sees nothing or crashes on PM9A1,
  risking the only internal disk. Mitigation: set before first install (01).

## Open questions (for the user)

1. BIOS photos: every F10 page (Main/Security/Advanced/Boot + any AMD
   CBS/PBS submenu) — resolves all ⚑ rows above, esp. Above 4G, UMA,
   Fast Boot, CSM, Hybrid toggle, Advanced-tab contents.
2. Willing/equipped for a DSDT dump (root Linux `acpidump` or Windows
   SSDTTime)? Gates: battery SSDT path, EC `_REG` path for SleepPolicy,
   `_Q14/_Q15` brightness queries, `_S3/XS3` confirmation, I2C `TPD0._CRS`.
3. Physical USB inventory: how many USB-A ports + USB-C ports does your
   SKU have, and is the USB-C port USB4/DP-alt marked? (Map building input.)
4. iPhone available for AirDrop/Handoff verification? Without one, Wi-Fi
   acceptance caps at "joins AP + traffic" and BT Continuity stays unproven.
5. Headphones ×2 (wired 3.5 mm) available for the stereo-jack test?
6. BT priority: is internal BT a hard requirement (→ AX210 swap acceptable,
   screwdriver time?), or is a USB dongle fine?
7. Sleep acceptance: if L2 fails twice, is "shut down to transport, L0 on
   desk" acceptable, or is lid-close hibernate a hard requirement to keep
   pushing on?
8. Is a spare USB stick available as the permanent untouched LKG boot
   stick (rollback in ≤5 min per 04)?

## Verification criteria

Per-subsystem pass bars (evidence saved under `evidence/` per 04 gates;
"works" claims without output do not pass):

- **Wi-Fi (M4):** `kmutil showloaded` shows exactly one rtw89 driver stack;
  joins WPA2/WPA3-mixed SSID from System Settings; ≥100 Mbps measured
  (iperf to LAN host); survives 3 cold boots + 30 min continuous traffic;
  if iPhone present: AirDrop both directions + Handoff (note rare
  publisher) — record `rtlairlinkctl status` (RTLAirLink) or
  `rtw89ctl status` (AirPort_RTW89) output either way.
- **Bluetooth:** controller appears in System Information → Bluetooth
  (not just USB tree); pairs with a keyboard/headset; if iPhone present,
  Mac appears in its AirDrop list (proves Continuity advertising path).
- **Audio (M3):** speakers play stereo test tone both channels; internal
  mic records intelligible voice; wired headphone stereo on two different
  headsets; route in use identified by `kmutil showloaded | grep -i hda`.
- **Input:** touchpad tap + 2/3-finger gestures smooth (no polling stutter),
  keyboard all rows incl. Fn layer, brightness keys sweep smoothly.
- **Camera:** Photo Booth shows live image (upside-down acceptable, noted).
- **Battery:** menu-bar % sane; `pmset -g batt` matches; unplug→discharging
  shows within a minute; charge state flips on replug; no wild % jumps.
- **USB:** each physical port tested with a device; USB-A stick negotiates
  >480 Mbps (`SPUSBHostDataType`); camera+BT enumerate from cold boot;
  replug ×3 stable; final plist `XhciPortLimit=false`.
- **CPU:** 24 h mixed use with zero non-monotonic-time/TSC panics;
  `sysctl debug.ryzenidle` = 1 (or hlt confirmed via Wujie patch sysctls);
  idle package draw recorded for M8 comparison.
- **Storage:** PM9A1 visible in Disk Utility throughout; NVMeFix loaded;
  APFS MinDate/MinVersion values recorded in config snapshot before install.
- **Sleep (M7):** `pmset -g stats` Sleep Count increments per cycle;
  10× lid + 10× idle hibernate/wake on AC+battery, wake ≤~5 s to desktop,
  Wi-Fi/BT/audio/USB functional post-wake without replug; failures logged
  with `pmset -g log` excerpts before any rollback to L0.
- **BIOS:** photo set archived (M0); every change logged with
  before/after photos; UMAF, if ever used, has a browse-only session log
  preceding any save.
