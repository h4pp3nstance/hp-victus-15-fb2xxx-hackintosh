# HP Victus 15-fb2xxx — Execution Plan: Milestones, Fallbacks, Risks

**Target:** HP Victus 15-fb2xxx · Ryzen 5 8645HS (Phoenix/Zen4) · Radeon 760M iGPU (gfx1103, PCI 1002:1900, 8 CU) · RTX 3050 dGPU (HDMI port) · RTL8852BE Wi-Fi · Realtek BT (dead) · RTL8111 Ethernet · ALC245 audio · ELAN I2C-HID · UVC camera · Samsung PM9A1 512GB (only internal slot, holds primary Linux) · AMI BIOS F.07, Secure Boot off.
**Goal OS:** macOS Tahoe 26 (last x86) via OpenCore, built/installed from Linux. No S3 sleep on Phoenix (S0ix only); S4 hibernate is the only credible sleep route.

**Reference repos (evidence base, skimmed 2026-12-23):**
`QiRanChenk/MECHREVO-WUJIE15XA-8745HS-Hackintosh` (8745HS/780M, most complete: hibernate, `phxboot-autorestore.patch`, `WujieXhciIntx`, GPU clock gating) · `nerux-real/nullarc-760M` (same 8645HS/760M on IdeaPad Slim 5 83HW, Tahoe 26.7.1) · `iicto/Lecoo-N155A-2025-AMD-Hackintosh` (`config.rescue.plist` + `-phxfboff`, `phxboot-off`/`cppc-off` escape files, RTL8852BE patched AirPort driver, UMA=1GB) · `kevin8717/TongFang-7840HS-Hackintosh` (EFI origin for Wujie) · `pcdgck/gem12-tahoe-hackintosh` (16 panics + SIGKILL loop with GPU takeover; stable = firmware framebuffer) · `xnpty/RTLAirLink` (RTL8852BE route) · TrDiTu Victus-fa0xxx / utsabzz Victus-fa2xxx (NullMoth on Victus chassis).

**Victus-specific divergences from every reference above — do not copy blindly:**
1. **iGPU is 760M (8 CU), not 780M (12 CU).** Same `1002:1900`/gfx1103 family, topology via selector 30 — nullarc supports it natively (nerux fork names the SKU from CPU). Expect ~2/3 the GPU throughput of Wujie/Lecoo benchmarks.
2. **HDMI is wired to the NVIDIA dGPU, not the AMD iGPU.** Wujie's `tools/hdmi` (AMD HDMI pipe 1, DMUB firmware) does **not** apply to the HDMI port. External display options are: USB-C DP-alt on the AMD side (Wujie-style `hdmi-fb2`/`phxfb2=1`, unproven on HP EC/PD), or NullMoth on the RTX 3050 (M6, high risk). BIOS graphics/MUX mode decides whether the dGPU is even powered.
3. **Ethernet is RTL8111** (standard `RealtekRTL8111.kext`), not Wujie's YT6801 DEXT nor Lecoo's RTL8168.
4. **Audio is ALC245.** Tahoe removed `AppleHDA.kext`; `AppleALC` alone gives no sound on Tahoe (nullarc INSTALL §"Not part of nullarc"). Wujie/Lecoo both needed `SimpleHDA` restoration + specific `alcid`. Gem12's AMD-ACP-is-dead warning must be checked against this machine's actual PCI IDs in M0 before assuming ALC245 has a codec path.
5. **Wi-Fi is the same RTL8852BE as Lecoo** — that repo's patched driver (WPA2/WPA3-mixed TKIP GTK patch, 802.11ax) is the primary route; RTLAirLink/AirportRTW are fallbacks. Bluetooth (Realtek USB) has no driver on any route — plan for USB BT dongle or no BT, never a milestone blocker.
6. **One M.2 slot.** All reference machines dual-booted conveniently; this machine cannot add a second internal macOS disk. Disk strategy (§3) is therefore a first-class risk, not an afterthought.

---

## 1. Milestones

### Gate discipline (applies to every milestone)

- **One variable per boot.** Never combine a new kext + new boot-arg + driver install in the same reboot. If it panics, you must know which change did it.
- **EFI snapshot before every change:** copy the whole ESP `EFI/` to a timestamped folder on the *external* disk + keep one untouched last-known-good (LKG) copy on a separate USB stick that is never written to during experiments.
- **Evidence per gate:** save terminal output / photos of panic screens to `evidence/mN/` before moving on. "It booted" without evidence does not pass a gate.
- **LKG rollback takes ≤5 minutes** at every stage (see §4 playbooks). If a rollback path is not rehearsed, the gate is not passed.

### Milestone table

| Gate | Goal | Entry criteria | Exit criteria (verified, not assumed) | If it fails → rollback to |
|---|---|---|---|---|
| **M0** | Backups, BIOS + hardware inventory | User answers §8 questions Q1–Q4 | Linux fully backed up & restore-tested spot-check; BIOS photos archived; `lspci/lsusb/dmidecode` inventory saved; ALC245/ACP + panel + UMA facts known | n/a (read-only; do not proceed without backup) |
| **M1** | Installer USB boots to Tahoe Recovery | M0 passed; external macOS target disk identified (§3a) | Recovery loads, Disk Utility works, target disk visible & erasable-formatable | Remove USB, boot Linux normally; fix offline (EFI rebuild on Linux) |
| **M2** | macOS installs & boots to desktop on **firmware framebuffer, no GPU accel** | M1 passed | Clean install completes; 3 consecutive cold boots to login/desktop; keyboard/trackpad/Ethernet usable; **zero** nullarc components installed | Reinstall from M1 USB onto external disk (external disk is disposable by design); internal disk never touched yet |
| **M3** | Base platform: audio, USB mapping, touchpad, Ethernet, camera, battery/AC | M2 passed | Per §1-M3 checks: sound out+mic in, all needed USB ports stable, gestures work, `en0` RTL8111 at GbE, camera image in Photo Booth, battery % sane | Disable last-added kext in `config.plist` (or swap in `config.rescue.plist`); reboot |
| **M4** | Wi-Fi on RTL8852BE | M3 passed; Ethernet working (update path) | Joins user's WPA2/mixed SSID, ≥100 Mbps measured, survives 3 reboots + 30 min continuous traffic | Disable Wi-Fi kext; continue on Ethernet. **M4 failure never blocks M5** |
| **M5** | nullarc iGPU takeover (760M): apps-Metal first, then `--windowserver` | M3+M4 passed (or M4 waived); autologin configured; backup of M3 LKG EFI + system | `phx-build` present, Metal 3 shown for Radeon 760M, `debug.nvaccel_iop_ok` increments, 10 reboots + 2 h mixed use with no panic/WindowServer loop | `phxboot-off` → firmware FB (L0). Ladder in §2 |
| **M6** | External display: USB-C DP (AMD) and/or HDMI via NullMoth (NVIDIA) | M5 stable **or** user accepts M6 is independent/experimental; HDMI-required answer known (§8 Q6) | Stable extended display (or documented abandonment per stop conditions) | Remove NullMoth kexts / `phxfb2` args; back to M5 state |
| **M7** | Sleep ⇒ S4 hibernate only (never S3/S0ix) | M5 stable on AC power; user accepts hibernate-only (§8 Q7) | 10× lid-close + 10× idle hibernate/wake cycles succeed on AC **and** battery; wake ≤ ~5 s to desktop | `pmset disablesleep 1` (Lecoo-style: sleep disabled, lock screen only) |
| **M8** | Polish: power, thermals, updates policy, final disk placement | M7 passed or waived; §3 decision point D2 (internal vs external forever) | Idle draw measured, update runbook rehearsed once, final disk/boot layout documented, runbooks in §4 tested | Freeze at last stable milestone; M8 is optimisation, not a correctness gate |

---

### M0 — Backups & BIOS/hardware inventory (read-only, Linux side)

**Goal:** make every later failure reversible before anything is changed.

**Actions:**
1. Full backup of Linux home + system config to external media (the *other* disk — not the future macOS target if avoidable). Spot-restore one directory and one dotfile set to prove the backup reads. Record backup tool, date, media in the evidence log.
2. Photograph every BIOS page (F10): Main, Security, Advanced — especially any *AMD CBS / CBS / Chipset* submenus, *Above 4G Decoding, ReBAR, UMA Frame Buffer Size, Secure Boot, Fast Boot, USB Boot, Graphics Mode / Hybrid / MUX, SATA/NVMe, VT-x/SVM*. Note which of these are visible vs hidden. **Change nothing yet** except confirming what's already set (Secure Boot off per brief).
3. Linux inventory (save raw output):
   `lspci -nnk; lsusb -v; dmidecode -t system,bios,memory; lsblk -f; efibootmgr -v; inxi -Fxxxz` (or `hwinfo`), `cat /sys/class/drm/card*/edid`→decode panel res/refresh, `ls /sys/kernel/debug/dri/*/amdgpu_vbios` exist-check (for possible later M6 USB-C work), `sudo nvme list; sudo nvme id-ctrl /dev/nvme0` (PM9A1 firmware + TRIM/APST flags).
4. Record: panel native resolution/refresh (likely 1080p/144Hz-class on Victus 15 — verify, it sets HiDPI expectations), UMA size if visible, whether dGPU has a MUX/Hybrid BIOS toggle, ALC245 PCI audio IDs (ACP `1022:15e3` vs HD-audio controller — decides M3 audio route), ELAN touchpad HID ID, webcam USB ID.
5. Prepare (but do not yet flash/boot) the M1 installer USB from Linux and the external-macOS-target media (§3a). Verify the external enclosure speed (`lsusb -t`, `hdparm -t` rough check).

**Exit criteria:** backup exists *and* spot-restore succeeded · BIOS photos archived and each requested toggle (§8 Q1) answered visible/hidden/absent · inventory files saved · panel + audio-controller facts written down.
**Rollback:** none needed — M0 changes nothing. **Hard rule: no M1 until backup verified.**

### M1 — Installer USB boots to Recovery

**Entry:** M0 passed. EFI built starting from the closest references (Wujie OC 1.0.8 structure + Lecoo rescue config), **not** copied verbatim: SMBIOS regenerated (`MacBookPro16,1`, own serials/MLB/UUID/ROM — see Risk R9), Victus-appropriate kext set.

**Actions:**
1. Build EFI offline on Linux: OpenCore, Lilu, VirtualSMC, AMDRyzenCPUPowerManagement (`DummyPowerManagement` only at install stage), NVMeFix, USBToolBox + placeholder map (custom map is M3), `AppleALC`+`SimpleHDA` prepared but audio is not an M1 concern, `config.rescue.plist` alongside `config.plist`.
2. Install-stage config: **no `PhxBringup`, no nullarc anything**; boot-args without `amfi=0x80` set (Wujie install rule: remove `amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta` and add `-phxbringupoff` for install; since PhxBringup is absent entirely, nothing to strip). `SecureBootModel=Disabled`, `csr-active-config=7F080000` only if needed for later AppleHDA restore — decide and document.
3. Boot installer USB from a **native USB-A port** (never USB4/Type-C — Lecoo rule; AMD xHCI on Type-C is the flakiest path). F9 boot menu → USB UEFI entry. First boot: Reset NVRAM from OpenCore picker if picker appears.
4. In Recovery: Disk Utility must show the external target; format APFS (GUID). Quick keyboard/trackpad sanity.

**Exit criteria:** Recovery desktop stable ≥10 min, target disk visible/writable, installer proceeds past language/disk selection. Screenshot evidence saved.
**Rollback:** power off, remove USB, Linux boots untouched (internal disk unmodified — nothing has written to it). Debug offline on Linux: OC log (`Misc>Debug`), config validation with `ocvalidate`, diff against Wujie/Lecoo install-stage configs.

### M2 — Install & boot WITHOUT GPU acceleration (firmware framebuffer)

**Goal:** a known-good, boring, complete macOS install. This is the foundation every later risk stands on. Gem12's lesson (16 panics chasing takeover too early) is why M2 exists as a hard gate.

**Actions:**
1. Install Tahoe to the external target (§3a — §3b/§3c are forbidden until M2 passes on external media).
2. First boots with the *same* install-stage EFI (firmware GOP framebuffer, no accel). Expect: single native resolution, no transparency effects needed, slow window dragging — **this is success, not failure**.
3. Immediately: create user account, disable FileVault for the experiment phase (documented decision; revisit at M8), set automatic login **off** for now (on before M5 `--windowserver`, per nullarc INSTALL), keep machine on AC.
4. Safety baseline: `sudo pmset -a disablesleep 1` (no S3 exists; an unconfigured sleep attempt = hang requiring hard power-off). Record `pmset -g`.
5. Snapshot this EFI as **LKG-M2** (external copy + untouched USB copy).

**Exit criteria:** 3 consecutive cold boots to desktop · `system_profiler SPHardwareDataType` shows 8645HS cores/mem correctly · Display shows panel at native res (firmware FB) · `kmutil showloaded | grep -i -E "phx|nullarc|nvmtl"` returns **nothing** (proof no accel snuck in) · Ethernet or USB-tethered network up for later steps.
**Rollback:** external disk is disposable — reformat and reinstall from M1 USB. Internal Linux disk has not been touched; if it somehow has, restore from M0 backup.

### M3 — Base platform kexts

Order matters (lowest risk first, one per reboot): (a) USB map → (b) touchpad/keyboard → (c) Ethernet → (d) audio → (e) camera/BT-absence → (f) battery/AC.

**Actions & verification per item:**

| Item | Route (Victus-specific) | Verify |
|---|---|---|
| USB mapping | `USBToolBox` + custom `UTBMap.kext` generated from this machine's DSDT/ports (SSDTTime dump on Linux). Watch AMD xHCI quirks: `PhxXhciKick` polling (extra ~0.4 W) vs Wujie `WujieXhciIntx` (INTx, unproven on HP xHCI — try kick first, INTx only as later experiment). Catalina+ 15-port limit respected. | All daily ports enumerated in System Information→USB; sleep/wake of USB devices OK; no port goes dead after 1 h |
| Touchpad/keyboard | `VoodooI2C` + `VoodooI2CHID` + `VoodooGPIO/VoodooInput`, `VoodooPS2Controller` (keyboard only, disable its mouse/TP plugins to avoid Lecoo's dual-`VoodooInput` conflict), `BrightnessKeys` | Two-finger scroll, pinch, tap-to-click, three-finger drag; **no cursor jump on click** (Lecoo fixed this with source patches — if stock jumps, port their patch rather than accepting it); F5/F6 brightness works |
| Ethernet RTL8111 | `RealtekRTL8111.kext` (Lucy8111) | `system_profiler SPNetworkDataType` + `ifconfig`: `en0` 1000baseT full-duplex; iperf/large file copy stable 15 min |
| Audio ALC245 | Depends on M0 finding. If HD-audio codec path exists: `AppleALC` with correct layout-id for ALC245 + restored `AppleHDA` (via OCLP method — Tahoe dropped it) or `SimpleHDA` (Wujie route, `alcid` per-machine). If only AMD ACP (`1022:15e3`): **stop** — macOS has no ACP driver (Gem12); route is USB audio dongle. Try layout-ids by evidence (codec dump via Linux `pactl`/proc), not random guessing. | Sound → builtin speakers *and* headphone jack switch; mic input level moves in Sound settings; no codec-init panic |
| Camera UVC | Native UVC; may work already at M2. After M5's AMFI-off, third-party apps may silently lose camera/mic permission prompts (`Policy disallows prompt` in tccd log) → Wujie `tools/tcc/tcc-grant.sh <App>` workaround. | Image in Photo Booth + one third-party app (after M5, retest) |
| Battery/AC | `SMCBatteryManager` + `SSDT-BAT`/`ECAV`-style fixes adapted to HP DSDT (Lecoo *disabled* theirs due to `H_EC.BAT0` ACPI spam — expect to debug, not copy). | Battery % moves plausibly, AC plug/unplug events register, no ACPI log flood |

**Exit criteria:** every row above verified or explicitly waived with fallback in place (e.g. USB audio dongle accepted) · EFI snapshotted as **LKG-M3**.
**Rollback:** disable the offending kext entry in `config.plist` (keep file, set `Enabled=false`), reboot back to LKG-M2 behaviour. `config.rescue.plist` covers "won't boot at all" (see §2/§4).

### M4 — Wi-Fi (RTL8852BE)

**Entry:** M3 passed, Ethernet working (this is the update/driver-download path — never debug Wi-Fi with no network).

**Actions:**
1. Try in order, one per reboot cycle: (i) Lecoo's patched `AirPort_RTW89`-line driver (proven on identical RTL8852BE incl. WPA2/WPA3-mixed home routers, 802.11ax) → (ii) `xnpty/RTLAirLink` → (iii) stock `AirportRTW` 2.3.3 (Lecoo kept it as disabled fallback).
2. Router caveat: WPA3-only / forced-PMF SSIDs fail on several of these drivers. Test against the user's actual SSID security mode first (recorded in M0/§8); test SSID at WPA2 or mixed if needed, document limitation.
3. Bluetooth: **out of scope** (Realtek USB BT, no driver). Do not let `bluetoothd` XPC-reconnect spam (Lecoo observed `0xE00002C7` loops) destabilise the system — if it spams, that's accepted noise or the BT device gets disabled via USB map.

**Exit criteria:** associated at 5 GHz 802.11ax, throughput measured (speedtest or LAN copy), stable across 3 reboots + 30 min continuous transfer, AWDL absence accepted (no AirDrop/Handoff — use LocalSend).
**Rollback:** disable Wi-Fi kext (`Enabled=false`), stay on Ethernet indefinitely. M4 failure is a known-acceptable end state; it must not consume M5's timebox (§6).

### M5 — nullarc iGPU takeover (Radeon 760M)

**The highest-risk milestone. Entry is strict:** M3 LKG snapshotted both on external disk and untouched USB; autologin ON (login window can come up black on the GPU path — nullarc INSTALL); `reduceTransparency`/`reduceMotion` available as a manual fallback; user present, AC power connected, no `debug=0x100` in daily boot-args (panic then spins all cores and drains battery — Wujie warning; `keepsyms=1` is the acceptable daily compromise).

**Staged actions (ladder §2 — do not skip rungs):**
1. **Stage A (kernel only):** add `PhxBringup.kext` (nerux 760M fork preferred — SKU-named, Tahoe 26.7 display fixes) after Lilu/VirtualSMC; boot-args `phxdebug=1 amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta` + `AMFIPass.kext`; `SSDT-ALIB.aml` (USB-C power-event stall fix); `csr-active-config=7F080000` if not already; both boot-args keys also under NVRAM→Delete so changes apply.
   **Verify:** `ioreg -l | grep phx-build` prints a line; `kmutil showloaded | grep -i phx` lists PhxBringup; desktop still firmware-FB (expected — accel not yet installed).
2. **Stage B (apps-Metal only):** on macOS, `sudo ./install.sh --check`, then `sudo ./install.sh` **without** `--windowserver`. Reboot twice as prompted.
   **Verify:** System Information→Graphics shows Radeon 760M with some Metal capability for apps; `/var/log/phxboot.log` ends `done`; `sysctl debug.nvaccel_iop_ok` increments when an app renders 3D; WindowServer still CPU-composited (expected at this stage).
3. **Stage C (`--windowserver`):** only after Stage B survives ≥3 reboots + 1 h mixed use. `sudo ./install.sh --windowserver`, reboot twice (GPU compositing starts on 2nd boot).
   **Verify:** Graphics shows **Metal 3** · `sysctl debug.nvaccel_iop_ok` grows while screen changes · window dragging smooth · 10 reboot soak + 2 h soak (browser video, Photos, one game/benchmark if available) with **zero** panics and **zero** WindowServer crash-loops · `phxboot.log` clean.
4. Apply Wujie update-hardening immediately: patch `phxboot.sh` with `phxboot-autorestore.patch` so the next macOS update's deletion of `PhxGPU` self-heals (backup at `/Users/Shared/gpu/backup/PhxGPU.tgz`). Note: reinstalling nullarc overwrites `phxboot.sh` — re-apply patch after every reinstall/update.
5. Accept & document AMFI consequences: FairPlay (Apple TV+/Netflix in Safari) broken, some signature-checking apps may refuse to run, camera/mic TCC prompts suppressed for third-party apps (use `tcc-grant.sh`). This is a permanent M5+ cost, not a bug to chase (Risk R3).

**Baked-in watchdogs (trust but verify they exist):** incomplete bringup → next boot GPU-off + creates `/Users/Shared/gpu/phxboot-off`; WindowServer crash/hang ×3 in 90 s → firmware FB + reboot; bringup stall → 3–4 min reboot timer; later-session hangs → 2 reports/5 min = reboot, 3 such reboots/hour = forced firmware FB. Lecoo notes a 65 s zero-frame fuse in the same script family.

**Exit criteria:** Stage C soak passed · EFI + `/Users/Shared/gpu` config snapshotted as **LKG-M5** · `nvrm610.conf` app-isolation entries (à la Lecoo's `[Preview,qlmanage,QuickLookUIService,...]` Wave32/NN allowances) applied *only if* a specific app is observed crashing — one app per change.
**Rollback:** any stage fails → §2 ladder down one rung; manual escape `sudo touch /Users/Shared/gpu/phxboot-off` + reboot (remove file to re-enable). Full failure → §4 playbook P2/P3.

### M6 — External display (independent, experimental)

**Split into two independent sub-tracks; neither blocks M5 sign-off.**

- **M6a — USB-C DP on AMD iGPU** (the port carries eDP/DP from the 760M): Wujie `hdmi-fb2`-branch approach (`phxfb2=1`, second framebuffer, DMUB firmware from Linux `amdgpu/dcn` + this machine's VBIOS dump). Requires M0 evidence (`amdgpu_vbios` captured). HP EC/PD DP-alt behaviour is unproven — budget accordingly. Pixel-clock ceiling ~340 MHz class: 1440p-class OK, 4K60 not expected.
- **M6b — HDMI on RTX 3050 via NullMoth:** TrDiTu Victus-fa0xxx is the chassis reference. Destructive-risk track: Gem12's NullMoth/nullarc takeover produced 16 panics + SIGKILL loops; only the firmware-FB config was stable there. Rules: separate EFI branch (never combined with M5 Stage C in the same boot until each is proven separately), dGPU must be powered (check M0 BIOS Graphics/MUX setting — if Hybrid mode powers the 3050 off at boot, HDMI is dead regardless of drivers), one display, one variable.

**Exit criteria (per track):** hot-plug + extended desktop stable 1 h, display sleep/wake OK, no panic on connect/disconnect ×10. **Or** documented abandonment under §7 stop conditions — an abandoned M6 with a stable M5 is a successful project outcome if §8 Q6 allowed it.
**Rollback:** remove NullMoth kexts / `phxfb2=1` arg, restore LKG-M5 EFI. Internal panel unaffected by design.

### M7 — Sleep = S4 hibernate only

**Default safe state (from M2 onward):** `sudo pmset -a disablesleep 1`. M7 deliberately replaces this with hibernate, Wujie-style, only on AC first:

**Components (all six required, per Wujie):** ACPI patch `XS3_→_S3_` (without `_S3`, macOS refuses sleep: `kPMPCIUnsupported` — note S3 itself is still never entered) · sleep-policy kext of the `WujieSleepPolicy` type (registers before X86PlatformPlugin: hibernate-or-cancel, never S3; copies hibernate key `IOHibernateRTCVariables` to NVRAM — HP RTC surely lacks Mac-style storage, else `EB|H:FAIL` reset) · OC `HibernateMode=Auto`, `HibernateSkipsPicker=true` · `pmset -a hibernatemode 25 standby 0 autopoweroff 0 powernap 0 disablesleep 0` · hibernate-resume-capable nullarc build (QiRanChenk `hibernate-resume` branch lineage — check nerux fork equivalence) · wake service (`phxwake` type: re-init GPU ~3 s + re-run EC `_REG(3,1)` so lid/brightness keys live again after EC power-cut).

**Lecoo alternative (explicitly acceptable endpoint):** `SleepDisabled=1 / hibernatemode 0 / sleep 0` — lock screen or shut down, no sleep at all. Choose this if M7 stop conditions trip.

**Test protocol:** AC power only for first 10 cycles (lid close + `pmset sleepnow` idle-trigger mixes) → then battery cycles → then lid-close-on-battery. Never test with `-v`/`debug=0x100` (hangs entry). One failed hibernate can wedge the RTL8852BE Wi-Fi until full power-off (unplug, hold power 20 s) — Wujie-observed; if seen, log it as known cost.

**Exit criteria:** 10/10 hibernate→power-button wake to the original desktop on AC, then 5/5 on battery, no EB|H:FAIL, no lost desktop state.
**Rollback:** `pmset disablesleep 1`, remove policy kext + HibernateMode revert. Instant, safe, no reinstall.

### M8 — Polish, power, updates policy, final placement

1. **Power/thermals:** CPU power management with `ryzenidle=1` (patched AMDRyzenCPUPowerManagement, hlt idle — avoid CC6 mode: screen-refresh stalls + higher draw) and/or `PhxCPPC` (nerux fork's `PhxPower` is untested — treat as experiment); GPU idle: clock-gating (`gpucg`-type enablement, ~2 W) + GFXOFF-class idle + soft clock cap at idle (~800 MHz cap saved ~25 W on Wujie before gating fixes; re-measure on 760M). Measure wall/idle draw vs Linux baseline; accept a stated watt ceiling rather than chasing Wujie's exact numbers.
2. **Update runbook (rehearsed once on a minor update if available):** backup EFI + `/Users/Shared/gpu` (`PhxGPU.tgz` present) → apply `phxboot-autorestore.patch` state check → `softwareupdate` → verify Metal 3 back (§4 P5 if not).
3. **Final disk decision (§3, decision point D2):** internal repartition only now, only if user chooses it, only with M0 backup re-verified.
4. **Document:** final EFI tree, boot-args meanings, LKG locations, known-broken list (BT dead, FairPlay broken, AirDrop absent) signed off by user.

**Exit criteria:** idle draw measured & accepted · one rehearsed update (or tabletop rehearsal + watchdog verified) · runbooks printed/filed. Project can be declared "daily-usable" or honestly frozen at M5.

---

## 2. Graphics fallback ladder

Descend one rung per failure; never jump rungs upward without a soak at the current rung.

| Rung | State | How to enter | Visual result | Stability expectation |
|---|---|---|---|---|
| **L0 — Firmware framebuffer** | No `PhxBringup`, no nullarc installed (M2 state) | Remove/disable PhxBringup in OC; boot-args without `amfi=0x80` set; or `config.rescue.plist` | GOP framebuffer, single native res, CPU compositing, slow but *certain* | Highest — this is the install/fallback bedrock |
| **L1 — nullarc, apps-only Metal** | `PhxBringup` + `PhxAccel` (AuxKC) + plugin installed **without** `--windowserver` | `sudo ./install.sh` (no flag), after Stage A verify | Desktop still CPU-drawn; apps get Metal on 760M | Medium-high; WindowServer never touches GPU |
| **L2 — Full GPU compositing** | `sudo ./install.sh --windowserver` | Stage C of M5, autologin on | Metal 3 desktop, 120/144 Hz-class smoothness target | Alpha — subject to watchdog auto-fallback (below) |

**Escape hatches (fastest first):**
1. **In-session kill switch:** `sudo touch /Users/Shared/gpu/phxboot-off` && reboot → next boot is L0-equivalent GPU-off (file removed to re-enable). Companion switches in the Lecoo pattern: `/Users/Shared/gpu/cppc-off`, `/Users/Shared/gpu/vcnup/off`.
2. **Watchdog auto-fallback (built into `phxboot`):** crashed bringup → GPU off next boot; WindowServer ×3 crashes/90 s → firmware FB + reboot; bringup stall → timed reboot; repeated session hangs → escalating reboots then forced L0 for that boot-count window. *Verify these strings exist in your installed `phxboot.sh` — do not assume the fork you installed matches upstream docs.*
3. **Rescue EFI:** `config.rescue.plist` (Lecoo pattern) on the ESP: `PhxBringup` disabled/absent, `-phxfboff`-equivalent args, `VoodooHDA_BL` fallback audio enabled, no AMFI-off args. Boot it from the OC picker (rename dance: OC loads `config.plist` by default — document the exact rename/boot-entry steps on a card taped to the laptop, tested once at M3).
4. **Kernel-level amputation:** if macOS won't boot at all with PhxBringup enabled, disable it in OC (or physically remove `PhxBringup.kext` + its Kernel→Add entry on Linux), boot to L0, then `sudo ./uninstall.sh` to strip `PhxAccel`/plugin cleanly.
5. **Update self-heal (preventive):** Wujie `phxboot-autorestore.patch` — restores `PhxGPU` from `/Users/Shared/gpu/backup/PhxGPU.tgz` before WindowServer starts, after macOS updates delete it. Manual equivalent: `sudo tools/phxboot/phxgpu-restore.sh` && reboot.

**AMFI note at every rung ≥L1:** `amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta` disables library validation system-wide. Consequences (FairPlay dead, some signed apps refuse, TCC prompts suppressed) are *inherent to L1/L2*, not misconfigurations. Removing these args while L1/L2 components remain installed = unsigned plugin won't load = silent L0. Keep args and components consistent; snapshot both together.

---

## 3. Disk / boot strategy (one internal M.2 slot)

**Safety rules (non-negotiable):**
- **S1.** The internal PM9A1 is never partitioned, shrunk, or formatted until M2 has passed **on external media** and the M0 backup has been re-verified.
- **S2.** Linux ESP content is backed up (file copy) before any ESP-shared experiment, even though ESP sharing itself doesn't write Linux data volumes.
- **S3.** At every phase, at least one bootable USB (installer or LKG EFI) exists that can boot macOS recovery without the internal disk.
- **S4.** Never run partition tools (`parted`, `gdisk`, Disk Utility) against a disk whose identity (internal PM9A1 vs external target) hasn't been confirmed by size/serial in that same session.

| Option | What | Pros | Cons / caveats | Verdict |
|---|---|---|---|---|
| **(a) External USB SSD/NVMe enclosure** | macOS on USB-attached NVMe (USB3.2 10 Gbps enclosure) or SATA SSD-via-USB; OC on that disk's ESP; boot via F9 each time (or set USB as preferred boot order) | Zero risk to Linux; disposable/reinstallable per milestone; LKG copies live here naturally | Speed: 10 Gbps NVMe enclosure ≈ 800–1000 MB/s real — fine for install/desktop, hiccups on huge compiles; USB HDD (5400 rpm) is *painful* (minutes-long app launches, installer timeouts) — HDD only as scratch, never as install target; USB-C port quirks (use USB-A enclosure/cable for install per Lecoo rule where possible); cable knock = "disk removed" panic risk | **Phase A (M1–M5 minimum). Required starting point.** |
| **(b) Shrink/repartition internal PM9A1** | Shrink Linux (e.g. `resize2fs`/`parted` offline or GParted Live), add macOS APFS partition(s) on same NVMe | Native NVMe speed; "real" dual-boot; enclosure freed | **Highest data risk**: resize mistakes, LUKS/LVM complications if present (check M0), PM9A1 TRIM/firmware caveats (R6), APFS+Linux cohabitation tooling friction, every macOS experiment now endangers the primary Linux install. macOS needs APFS container + Preboot/Recovery layout — Disk Utility on a multi-boot GPT is unforgiving | **Phase B, decision point D2 at M8 only**, after M0 backup re-verified *and* user explicitly chooses this over (a). Never an early move |
| **(c) Shared ESP + OpenCore picker** | Single FAT32 ESP (on whichever disk hosts macOS finally) containing `EFI/Microsoft`, `EFI/ubuntu` (or distro), `EFI/OC` (+ `BOOT`); OC picker becomes the boot menu (chainload others as scan entries) | One picker, familiar dual-boot; OC drivers scan all GPT entries | ESP free-space pressure (macOS updates + OC debug files fill FAT32 silently — keep ≥200 MB free, prune `OpenCore` logs); Windows/Linux updates can stomp `bootmgfw`/NVRAM order (keep ESP backup + `efibootmgr` recovery runbook); `HideSelf`/`.contentVisibility=Disabled` needed so OC's own ESP (`NO NAME` entry) doesn't confuse; HP F9 menu remains the ultimate fallback | **Phase C, only combined with (b)** — pointless on external-only setups. If (b) is chosen, (c) is its boot mechanism |

**Recommended order:** (a) through M5 sign-off → decide at D2/M8: stay external forever (safest, perfectly usable) **or** (b)+(c) internal with full re-verification. There is no milestone that requires (b). Any plan pressure to repartition early is a stop-condition trigger (§7).

**PM9A1 note:** Samsung PM9A1 firmware has a public history of APST/TRIM misbehaviour on some platforms. Mitigations: `NVMeFix.kext` always; check `TRIM Support` in System Information after M2; if TRIM hangs the controller, try NVMeFix APST toggles before blaming macOS. On external Phase-A targets the PM9A1 is idle/boot-only, which also sidesteps this during experiments.

---

## 4. Rollback playbooks

| # | Symptom | Immediate action | Permanent fix / return path |
|---|---|---|---|
| **P1** | Installer USB won't boot / OC picker loops / instant panic at M1 | Boot Linux, validate config (`ocvalidate`), diff vs Wujie/Lecoo install configs; check USB port (move to native USB-A), Reset NVRAM | Rebuild EFI offline; internal disk untouched by construction |
| **P2** | Panic loop after adding PhxBringup (M5 Stage A) | Boot `config.rescue.plist` (or LKG-M3 USB); disable PhxBringup entry; boot L0 | Reconcile config (kext order after Lilu/VirtualSMC, MinKernel 25.0.0, NVRAM→Delete keys present); retry Stage A once — second identical panic = stop condition S-C1 |
| **P3** | Black screen / WindowServer crash-loop after `--windowserver` (M5 Stage C) | Wait for watchdog (it reboots to firmware FB by design); if loop persists across 2 boots: rescue-boot, `sudo touch /Users/Shared/gpu/phxboot-off`, remove any stray `phxfb-boot` NVRAM (`sudo nvram -d phxfb-boot` per Lecoo) | Drop to L1 (reinstall without `--windowserver`) and soak; only re-attempt L2 with autologin confirmed + `reduceTransparency` set |
| **P4** | Kernel panic attributed to a new M3/M4 kext (audio/Wi-Fi/USB) | Rescue/LKG boot; set that kext `Enabled=false` in `config.plist`; reboot | Fix or abandon that component per §6 timeboxes; LKG-M3 remains the reference |
| **P5** | macOS update → Metal devices = 0, WindowServer asserts `Failed to create MetalDevice`, falls back to firmware FB | If autorestore patch applied: just reboot (self-heals). Else: `sudo tools/phxboot/phxgpu-restore.sh`, reboot; or re-run `install.sh` for current nullarc build, re-apply autorestore patch | Pre-update runbook (M8): EFI backup + `PhxGPU.tgz` presence check *before* every `softwareupdate` |
| **P6** | Hibernate hang / `EB|H:FAIL` reset / wake to black screen (M7) | Hard power-off (hold 10 s); boot with `disablesleep=1` equivalent (pmset from rescue/LKG boot or OC args); full power-off 20 s if Wi-Fi wedged | Revert M7 in full (§1-M7 rollback); accept Lecoo disabled-sleep endpoint |
| **P7** | BIOS change freezes machine / won't POST | Do **not** force repeated power cycles blindly. AC disconnect + hold power 20–30 s (EC reset); try HP BIOS recovery (USB key-combo per HP docs for F.07) | UMAF-class hidden-menu edits are gated off until M8+ with programmer/recovery media prepared (§8 Q2, Risk R5). Default: leave BIOS at F.07 defaults + Secure Boot off |
| **P8** | Partition accident on internal disk (Phase B only) | Stop writing immediately; boot Linux Live USB; restore partition table from M0 backup (`sgdisk` backup taken at M0 — add to M0 evidence) | This playbook existing is why Phase B is last and gated on re-verified backup |

**Universal first move for any "won't boot" (any milestone):** LKG USB EFI → rescue config → firmware FB. Diagnose from a bootable system, never from a black screen.

---

## 5. Risk register

Likelihood/Impact: H/M/L ( judged for *this* machine + alpha-driver reality, not generic Hackintosh).

| ID | Risk | L | I | Mitigation (milestone) | Residual / accepted cost |
|---|---|---|---|---|---|
| **R1** | Kernel panic / data corruption from alpha kexts (PhxBringup, PhxAccel, NullMoth, Wi-Fi DEXT-class drivers) running in ring 0 | **H** | H | M2-before-M5 gating; one-change-per-boot; LKG snapshots; external-disk Phase A (corruptible disk is disposable); `keepsyms=1` for readable panics; never `debug=0x100` daily (battery drain on panic-hang) | Panics will likely occur during M5/M6 tuning; budget for them (§6), treat data as safe *because* macOS disk is external until D2 |
| **R2** | WindowServer/GPU hang loops, SIGKILL spirals (Gem12 precedent: 16 panics + SIGKILL with takeover) | H | M | L1→L2 ladder with soaks; phxboot watchdogs verified present; autologin before L2; `nvrm610.conf` per-app isolation only on observed crashes | Possible permanent L1 (apps-only Metal) endpoint — acceptable degraded success |
| **R3** | AMFI-off side effects: FairPlay (Apple TV+/Netflix-Safari) broken, signature-checking apps refuse, TCC prompts suppressed system-wide | **Certain at L≥1** | M | Documented at M5 entry; user informed pre-commitment (§8 Q8); `tcc-grant.sh` workaround for camera/mic; avoid DRM-dependent workflows on this install | Permanent while ≥L1. If user requires FairPlay, project caps at L0 (firmware FB) — decide *before* M5 |
| **R4** | macOS minor update deletes `PhxGPU` plugin → Metal 0 devices, WindowServer assert-crash → watchdog L0 fallback | **H per update** | M | Wujie autorestore patch applied at M5; pre-update checklist (P5); updates deferred/manual, never auto | Self-healing after patch; unpatched surprise = one manual restore + reboot |
| **R5** | BIOS hidden-menu editing (UMAF/AMIBIOS editors) freezes HP AMI F.07 or bricks POST; HP warranty/recovery friction | M (if attempted) | **H** | **Not attempted** in M0–M7. UMA size accepted as-is unless M0 photos show a *stock-visible* UMA toggle. Any later attempt: full BIOS dump backup, HP USB recovery media prepared, AC on UPS-class power, never as a rushed step | Default UMA (likely 512 MB–1 GB) may cap 760M VRAM budgeting — accept or stop, don't gamble the machine |
| **R6** | Samsung PM9A1 firmware/TRIM/APST caveat: TRIM hangs, controller resets under macOS NVMe stack | M | M | `NVMeFix.kext` from M1; M0 firmware capture; TRIM check at M2; APST-toggle experiments only on external phase | External Phase A sidesteps it; Phase B (internal) re-opens it — factor into D2 |
| **R7** | No usable sleep (Phoenix has no S3; S0ix unusable; S4 hibernate is a 6-component custom stack) → lid-close = hang or forced shutdown; battery drains if left "sleeping" | **H** (without M7 work) | M | `disablesleep 1` from M2 by default; M7 only as deliberate, AC-first experiment with instant revert | Worst accepted case: lock-screen-only workflow (Lecoo endpoint). User tolerance confirmed §8 Q7 |
| **R8** | License constraints: `PhxAccel`/`nmplugin` parts are **PolyForm Noncommercial 1.0.0** (NullMoth-derived); PhxBringup parts MIT/GPL-2.0; Mesa MIT. No redistribution/commercial use of the PolyForm parts | Certain (constraint) | M | Personal, noncommercial use only; do not redistribute modified binaries/EFI bundles containing them; keep upstream attribution (§9) | Project is personal-use only. Any commercial redeployment requires relicensing/upstream permission |
| **R9** | SMBIOS/EULA: must generate own `MacBookPro16,1` serials/MLB/UUID/ROM (GenSMBIOS/macserial); repo placeholder or shared serials = iMessage/Apple-services breakage + collisions. Hackintosh itself contravenes Apple EULA — personal-risk acceptance | H if copied | M | Regen at M1 (Lecoo `regen_smbios.py` pattern), ROM = own MAC; archive generated values securely, never commit shared | Apple services (iMessage/FaceTime/App Store signing quirks) may still misbehave post-AMFI-off; not a milestone gate |
| **R10** | Single-slot disk accident: repartition/format hits internal PM9A1 (primary Linux) | L (with S1–S4) | **H** | Phase A external-first; S4 identity checks; M0 backup + GPT backup; Phase B gated to M8/D2 | Near-zero if rules held; catastrophic if rules waived under time pressure — hence stop condition S-D1 |
| **R11** | RTL8852BE Wi-Fi route instability (firmware races, WPA3-only incompatibility, post-hibernate wedge) | M–H | M | Ethernet-first ordering (M4 after M3); Lecoo patched driver first; WPA-mode documented; post-hibernate full-power-off recovery known | Permanent Ethernet-only or USB-Wi-Fi dongle endpoint is acceptable (§7) |
| **R12** | ALC245 audio dead-end on Tahoe (AppleHDA removed; ACP without HDA codec path) | M | M | M0 PCI-ID determination before promising audio; SimpleHDA/OCLP restore route; USB audio dongle fallback pre-approved at M3 | Possible endpoint: USB DAC/dongle audio. Not a project failure |
| **R13** | USB-C/HDMI external display never stabilises (M6a EC/PD unknowns; M6b NullMoth alpha + Gem12 panic precedent) | H | L–M | Independent tracks, separate EFI branches, abandonment criteria preset (§7); M5 internal-panel success is the project core | Internal display only. Only a failure if user marks HDMI mandatory (§8 Q6) — then re-scope before M6 spend |
| **R14** | Thermal/power disappointment: 760M at fixed high clocks + polling USB kicks idle draw (Wujie measured +25–45 W pre-fixes) | H (pre-tuning) | L | M8 tuning (`gpucg`-class gating, GFXOFF, idle clock cap, `ryzenidle`, CPPC) with measurements vs Linux baseline | Accept a measured ceiling; laptop-as-desktop on AC is the honest use shape without M7 |

---

## 6. Effort estimates

Assumes one operator, Linux host, parts at hand. "Focused" = uninterrupted; elapsed calendar time is typically 2–3× focused time with part-time evenings.

| Gate | Focused effort | Elapsed (part-time) | Dominant cost driver |
|---|---|---|---|
| M0 | 2–3 h | 1–2 days | Backup size/verify, BIOS photo triage |
| M1 | 3–5 h | 2–4 days | EFI assembly from 2–3 references, installer-USB creation on Linux (dd/Core::Crypto tooling), first-boot debug |
| M2 | 1–2 h (+install wall-clock) | 1–2 days | macOS install duration on USB media |
| M3 | 4–8 h | 3–7 days | USB map generation; ALC245 layout hunt; touchpad jitter patching if stock misbehaves |
| M4 | 2–6 h | 2–5 days | Driver bake-off (3 candidates), router WPA-mode dependency |
| M5 | 6–12 h | 1–2 weeks | Stage soaks (mandatory idle wall-clock), panic triage, `nvrm610.conf` tuning per crashing app |
| M6a | 6–15 h | 1–3 weeks | DMUB/VBIOS/EDID bring-up from scratch on unproven EC — highest variance item |
| M6b | 6–15 h | 1–3 weeks | NullMoth-on-Victus adaptation; panic-loop debugging |
| M7 | 4–10 h | 3–7 days | Porting Wujie hibernate stack to HP ACPI/EC; cycle testing |
| M8 | 3–6 h | 2–4 days | Power measurement/tuning; rehearsed update; documentation |

**Totals:** to M2 (safe install): ~1 focused day / ~1 week part-time. To M5 (usable accel): ~3–5 focused days / **2–4 weeks part-time**. Full M6+M7+M8: add 2–5 weeks part-time, with M6a/M6b the most likely place for effort to evaporate (§7 caps this).

---

## 7. Stop conditions

Triggering a stop condition means: halt that route, revert to the stated rung/state, document, and re-decide with the user. Stops are successes of the gating system, not failures of nerve.

- **S-C1 (panic loop):** same panic signature on 2 consecutive boots after one targeted fix attempt → abandon that change/route; revert to LKG. (Gem12's 16 panics is the anti-pattern this prevents.)
- **S-C2 (WindowServer loop):** watchdog-forced L0 fallback on ≥3 boots within a day at L2 → settle permanently at L1; do not re-attempt L2 without a *new* nullarc build/fork change.
- **S-D1 (disk safety):** any indication a tool session targeted the internal PM9A1 unintentionally, or M0 backup found unverifiable → full stop until backup re-verified. Phase B (§3b) additionally requires explicit user re-authorisation at D2.
- **S-B1 (BIOS):** hidden-menu/UMAF route is stopped by default; any freeze/black-POST event ends all BIOS experimentation for this project (Risk R5) — stock-visible settings only, forever after.
- **S-W1 (Wi-Fi):** 3 driver candidates tried or >5 focused hours without stable association → Ethernet-only endpoint; revisit only if a new driver release appears.
- **S-A1 (audio):** M0 shows ACP-only path, or 3 layout/kext combos tried without output → USB audio dongle endpoint.
- **S-G1 (graphics ceiling):** if FairPlay/signed-app breakage (R3) is unacceptable to the user *and* L0 performance is unacceptable → no viable rung exists with current drivers; project stops at M3/M4 and waits for upstream. Do not hack around AMFI further.
- **S-X1 (external display):** M6a or M6b exceeds its timebox (§6) or trips S-C1 → that track abandoned; internal-panel-only declared.
- **S-S1 (sleep):** any hibernate cycle corrupts desktop state or wedges EC/Wi-Fi twice → disabled-sleep endpoint (Lecoo posture), permanently.
- **S-T1 (time):** no M2 by end of 2nd weekend of actual attempts, or no M5 by end of 3rd weekend → formal re-scope review with user (continue / freeze at current LKG / abandon). Sunk cost is not a reason to bypass gates.

---

## 8. User-decision questions (only the user can answer)

Blocking M0/M1 unless noted. Record answers + evidence files in `evidence/m0/`.

1. **BIOS photographs (F10):** every page incl. Advanced→AMD CBS/CBS/Chipset submenus if present. Specifically: is *Above 4G Decoding* visible/set? *ReBAR*? *UMA Frame Buffer Size* (value?)? *Secure Boot* (confirm off), *Fast Boot*, *USB Boot*, *Network Boot*? Any *Graphics Mode / Hybrid / MUX / dGPU* toggle (decides M6b viability)? *SVM/VT-x* state owned by defaults — leave as-is.
2. **BIOS risk appetite:** confirm stock-F.07-only (recommended, Risk R5) vs willingness to ever consider UMAF-class hidden menus at M8+. Default if unanswered: stock only.
3. **Backup media:** where does the M0 full Linux backup live (device, capacity headroom ≥ internal used space), and is a second copy-offsite/NAS copy wanted? Linux disk layout facts: LUKS/LVM present? (changes Phase-B feasibility)
4. **External macOS target (§3a):** is a spare USB NVMe enclosure + SSD (preferred) or USB SSD available ≥128 GB (256 GB+ comfortable)? Cable: USB-A-to-USB-C or C-to-C? If none: purchase or defer project? Is a permanently-attached external macOS disk acceptable long-term (Phase A forever)?
5. **Internal repartition appetite (Phase B):** in principle willing to shrink Linux at M8/D2 *after* external proof, or internal disk untouchable regardless? (Determines whether §3b/c planning continues past M5.)
6. **HDMI requirement:** is the NVIDIA-wired HDMI port *required* (which resolution/refresh, single external monitor?), or is USB-C DP / internal-panel-only acceptable? (Sets M6 scope and whether R13 is a project failure.)
7. **Sleep tolerance:** hibernate-only (M7, with its failure modes) vs lock-screen/shutdown-only (Lecoo endpoint) vs "must just work like a Mac" (→ project likely cannot satisfy; say so now)?
8. **AMFI/FairPlay:** accept permanently broken Apple TV+/Netflix-in-Safari and possible signed-app refusals at L≥1 (R3), or is DRM video a hard requirement (→ cap at L0, M5 cancelled)?
9. **Wi-Fi reality:** home SSID security mode (WPA2 / WPA2+WPA3 mixed / WPA3-only)? Router accessible to set mixed mode temporarily for M4? Ethernet location acceptable for install-phase updates?
10. **Audio priority:** builtin speakers/mic required, or is a USB audio dongle (R12 fallback) acceptable from the start? Headphone-jack switching needed?
11. **Use shape:** plugged-in desk machine primarily, or genuine battery-mobile use? (Drives M7/M8 priority vs M6; sets accepted idle-watt ceiling.)
12. **BT need:** confirm Realtek BT dead-acceptance, or is a USB BT dongle / future AX210 swap (single M.2 Wi-Fi slot surgery, out of scope here) wanted as a later separate project?
13. **Update policy:** agree to manual-only macOS updates with pre-update checklist (P5), never auto-update? FileVault stays off during experiments — agree, with M8 revisit?
14. **Licence/EULA acknowledgement:** personal noncommercial use only (R8); own generated SMBIOS (R9); Apple EULA risk accepted personally. Confirm.

---

## 9. Sources & attribution note

Plan grounded in shallow clones examined during planning (in `repos/plan-risk/`): Wujie15XA EFI README (install-stage `-phxbringupoff`/AMFI strip, `phxboot-autorestore.patch`, XS3→S3 + `WujieSleepPolicy` hibernate stack, `WujieXhciIntx`, TCC grant workaround, `debug=0x100` battery warning) · nullarc INSTALL (Stage A/B/C sequence, `ioreg -l | grep phx-build`, `sysctl debug.nvaccel_iop_ok`, watchdog behaviours, `phxboot-off` escape, AMFI/FairPlay warning, Tahoe AppleHDA removal) · Lecoo N155A ( `config.rescue.plist`/`-phxfboff`, `phxboot-off`/`cppc-off` switches, RTL8852BE patched-driver results, UMA=1 GB, sleep-disabled endpoint, native-USB-A installer rule) · Gem12 known-issues (ACP audio dead-end, takeover panic/SIGKILL precedent, firmware-FB stability). Component licences: Acidaskar... — see each repo's `LICENSE`/`THIRD_PARTY_NOTICES.md`; nullarc's PolyForm-Noncommercial parts (PhxAccel/nmplugin lineage) restrict this project to personal noncommercial use (R8). No binaries from any reference repo are redistributed by this plan.
