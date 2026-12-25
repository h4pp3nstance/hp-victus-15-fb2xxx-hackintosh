# 02 — GPU / display plan (HP Victus 15-fb2xxx, Tahoe 26)

Scope: iGPU nullarc (Radeon 760M), dGPU NullMoth path (RTX 3050, 10de:25ac), display wiring.
Planning only. No BIOS writes, no installs. Aligns with `planning/01-efi-installer.md` and
`planning/04-milestones-risks.md` (M5/M6/M7, rungs L0/L1/L2) — this file supplies the GPU detail
behind those milestones.

Local clones inspected (shallow, in `repos/`):

| Clone | HEAD | Role in this plan |
|---|---|---|
| `repos/nullarc-760M-nerux-real` | `5cc233b` Merge upstream v0.4.0 | Primary candidate driver set |
| `repos/nullarc-luuumi-dev` | `e1bbe9d` | Upstream reference, newer safety docs |
| `repos/gem12-tahoe-hackintosh` | `a79da14` | Honest failure analysis (HDMI-only 780M mini-PC) |
| `repos/victus-15-fa0xxx-TrDiTu` | `d8dd5d5` build-74 | Victus chassis + NullMoth/HDMI precedent |
| `repos/QiRanChenk-MECHREVO-WUJIE15XA-8745HS` (already present, sibling clone) | `1ad2513` | WUJIE 780M patches/tools (scaled-modes, hdmi-fb2 lineage, hibernate) |

Hardware facts reused from the task brief, plus read-only checks on this machine:
panel EDID present at `/sys/class/drm/card1-eDP-1/edid` (AUO panel, 1920×1080, preferred timing
356.13 MHz over 2080×1189 total = **144.00 Hz**, second timing 60 Hz); `lspci -t` shows the
NVIDIA at `00:01.1 → 01:00.0` and the AMD iGPU at `00:08.1 → 06:00.0`; iGPU subsystem is
HP `103c:8c2f`, revision `c6`.

## Findings

### nullarc: two codebases, one lineage

- Upstream `luuumi-dev/nullarc` v0.4.0-alpha is developed and measured on a Firebat U6C
  (7840HS / 780M, Tahoe 26.6.2): WindowServer compositing at 120 Hz, Metal 3 over Mesa RADV,
  brightness via dual PWM (`PhxAMDFB` + `AppleBacklightDisplay`), Night Shift gamma, display
  sleep fixed (BUGS B-04/B-26 marked fixed on that machine). Internal eDP only; external
  HDMI/USB-C and VCN decode are open items (B-10, B-11).
- Upstream HEAD has since moved past the alpha release. `docs/UPDATE-2026-11-28.md` adds
  safety gating (Firebat EC code now requires explicit `-phxfirebat` and the captured Firebat
  PCI tuple), PSP TOC/TMR derivation from the published framebuffer layout, and accelerator
  identity checks. Two statements there matter for us:
  - "validated, read-only fixed-panel detailed timings… **No OLED AUX brightness or scaled-mode
    support is claimed**" — HiDPI scaled modes are not an upstream feature.
  - "does not implement driver coexistence, multiple devices per process, or automatic graphics
    switching" — upstream nullarc and a second NullMoth-derived NVIDIA plugin coexisting is
    explicitly out of scope upstream (see NullMoth section).
- nerux-real fork is the same upstream merged at v0.4.0 (`5cc233b`) plus work done on the
  **exact CPU/iGPU combo: Ryzen 5 8645HS + Radeon 760M (1002:1900 rev C6, 8 CU)**, Lenovo
  IdeaPad Slim 5 16AHP10, Tahoe 26.7.1 (`README.md:29-32`). Its delta over upstream:
  - GPU named from CPU SKU (760M/740M/780M) instead of always "780M" — cosmetic but removes
    false identity; selection logic in `src/phxbringup/PhxBringup.cpp:449-478`.
  - Tahoe 26.7 display fixes: synthetic EDID published by `PhxFB`, connect interrupt raised,
    `kConnectionSupportsHLDDCSense` answered, `PhxAGDC` answers 26.7 commands
    (`0x925/0x941/0x2001…`). Without this, WindowServer gets display id 0 / crashes in
    CoreDisplay (the GEM12 failure, below).
  - Installer fixes plugin permissions (`chmod -R go-w,a+rX` on `PhxGPU`) — re-running the
    upstream installer used to reset them root-only and acceleration silently vanished.
  - Experimental, **untested on the 83HW**: 120 Hz panel switch (frame counter 119.6 Hz
    measured, smoothness unchecked), eDP backlight probe (DPCD AUX vs PWM), HiDPI mode flags,
    display-sleep backlight handling, OLED AUX brightness, new `PhxPower.kext` CPU power.
  - Explicitly not done on this fork: external displays (HDMI, USB-C), hardware video decode.
- Mesa topology profile caution: `hardware/profiles/hp-760m.json` and Mesa patch 0007 match
  the HP profile by strict tuple (vendor/device/**revision 202**/subvendor/**subdevice 35946 =
  0x8c6a**). This Victus is revision `c6` (198) and subdevice `0x8c2f`. The HP profile will
  **not** match here. Expected fallback is the generic captured topology + SKU naming, which
  should still give 8 CU, but this must be verified in logs at M5 (identity line + CU count),
  not assumed. Do not edit the profile tuple blindly to force a match; the captured topology
  constants (418-420 in patch 0007) were taken from a different HP board.

### GEM12: what actually failed, and what does not transfer to us

`repos/gem12-tahoe-hackintosh/docs/01-GPU接管.md` and `docs/07-稳定性与崩溃分析.md`:

- GEM12 is an HDMI-only mini-PC (8845HS/780M, **no internal panel**). Upstream `PhxAMDFB`
  only drives eDP, so they had to patch PhxAccel (EDID on the head, backlight object even
  without PWM, scanout mapping, VRAM pool sizing) before WindowServer would composite at all.
  Layers 5–7 of their fix list (missing EDID → CoreDisplay SIGABRT; missing backlight object;
  plugin `700` permissions → display offline) are exactly what the nerux fork already fixes
  upstream of GEM12's base. **Our machine has an internal eDP panel, the case nerux was
  developed on. GEM12's patch set is not needed day-1; treat it as a diagnostic catalogue.**
- Their stability verdict (`docs/07`): with takeover on, 16 kernel panics (all at
  shutdown, `pmap` corruption class) and mass `SIGKILL (Code Signature Invalid)` of system
  processes (Safari etc.), attributed to nullarc rewriting a `dyld_shared_cache` page.
  Stable mode = firmware framebuffer, no Metal. Root cause is their hypothesis ("nullarc
  rewrites memory pages"), established by correlation (stable mode clean, takeover mode
  broken) on **their patched build with their scanout-mapping patch**. The Firebat reference
  machine runs nullarc compositing as a daily driver with a different bug list (B-32 memory
  pressure, B-30 compute hang) and does not report this SIGKILL pattern. Verdict for us:
  **real risk, unproven generality**. It becomes a monitored exit criterion at M5 Stage C
  (panic count, codesigning SIGKILL count over a timed soak), not a reason to skip the trial.
- Their `scripts/vtdec-guard.sh` point transfers fully: with no VCN decode, Tahoe's animated
  wallpaper (`VTDecoderXPCService`, HEVC software decode) can eat a core and ~4 GB. Disable
  animated wallpaper / kill that service before judging GPU/CPU numbers. Also their
  `SafeEjectGPUService` spinning at 100% CPU is a known nullarc side effect to check for.

### QiRanChenk WUJIE: real features, different machine, branch-stack problem

From `repos/QiRanChenk-MECHREVO-WUJIE15XA-8745HS/README.md` (8745HS / 780M laptop):

- Scaled HiDPI internals: rendered-to-larger-buffer + DCN DSCL downscale, buffer placed in
  the UMA reserve at `0x10000000`, works with a **512 MB UMA** BIOS setting on that machine
  (line 115). Flags: `-phxhidpioff`, `-phxscaleoff`.
- External displays: second framebuffer in a patched PhxAccel (`hdmi-fb2` branch,
  `phxfb2=1`) plus a userspace root daemon (`tools/hdmi`, `hdmid`) that loads Linux DMUB
  firmware, programs pipe 1 from EDID, handles DP link training for USB-C. Caps: 8 bpc,
  ≤340 MHz pixel clock (no 4K60), two monitors validated on that DCN 3.1.4 machine only.
  `phxfb3=1` lights HDMI and USB-C simultaneously on separate pipes.
- Hibernate (S4) works there via their `hibernate-resume` branch + `WujieSleepPolicy` +
  `phxwake` service + EC `_REG(3,1)` replay. CPU/GPU idle fixes (`gfxoff`, `sdma-unhalt`,
  clock gating, ~2600→800 MHz soft cap) also live in their fork branches/PRs.
- Catch: these are **separate branches of QiRanChenk/nullarc** (`hdmi-fb2`, `scaled-modes`
  based on `hdmi-fb2`, `hibernate-resume`, `gfxoff`, `sdma-unhalt`, `test14`), based on
  upstream 0.4.0 / WUJIE hardware. The EFI repo contains the tools and ACPI, but the driver
  changes themselves are in that fork's branches, not in a single released tree here.
  Adopting any of them on Victus means rebasing that branch onto the nerux fork and
  re-validating the 760M (8 CU, HP VBIOS, HP EC/PD Type-C behaviour are all unproven there).

### NullMoth / RTX 3050: proven on a Victus, with three caveats

`repos/victus-15-fa0xxx-TrDiTu/docs/NVIDIA-RUNBOOK.md`, `docs/STATE.md`, `docs/DRIVER-MATRIX.md`:

- That repo (Intel Victus 15-fa0xxx, RTX 3050 **Ti** `10de:25a0`) eventually reached, on a
  spare APFS volume: iGPU panel via WhateverXe + **NullMoth 2.9 on the 3050 Ti reporting
  Metal 4, HDMI output working** (build-70, `STATE.md` 2026-11-10; build-72 2026-11-15
  confirms HDMI normal, 1920×1080@144 Hz panel). The path was not clean: several failing
  builds (AGDP-not-attached panics, scanout allocation hang, boot-guard disabling the dGPU
  after 2 failed starts until NVRAM `nullmoth-nv-starts` was cleared).
- Transferable wiring facts: remove SSDT-DGPU-OFF and `disable-gpu`; boot-args
  `nvfb=1 nvaccel=1 nvfbheads=4 -nvkmsnosmooth amfi=0x80 ipc_control_port_options=0` plus
  `gfxrst=4` when WhateverGreen is present (else `IOFramebuffer::postOpen` panic);
  `csr-active-config` must contain `0x0A43` → they used `0x0A53`; `AMFIPass` + `-amfipassbeta`;
  NullMoth's installer auto-installs `NMXAudio.kext` on Tahoe which fights VoodooHDA —
  delete it and rebuild the AuxKC; ReBAR recommended by NullMoth author, unverified on HP
  BIOS (their BIOS had no visible option); no RTD3/GC6 power-off, so a live dGPU costs idle
  watts/heat permanently.
- Caveat 1 — different card: ours is RTX 3050 (non-Ti, `10de:25ac`, GA107/GN20-LP), not the
  Ti's `25a0`. Prior project research reports NullMoth issue #507: RTX 3050 at ~1 FPS on
  Tahoe. That issue is not in these clones; treat it as an unverified-but-serious prior report
  to test explicitly (frame counter / fps probe on the HDMI head), not as settled fact.
- Caveat 2 — plugin collision: TrDiTu's proven stack pairs WhateverXe (Intel, its own
  plugin) with NullMoth (NVIDIA). Our stack would pair **nullarc's NVMTLDriver.bundle**
  (itself derived from NullMoth's plugin code, PolyForm-licensed) with NullMoth's NVIDIA
  NVMTLDriver. Upstream nullarc explicitly does not implement multi-device/coexistence
  selection (`UPDATE-2026-11-28.md`). Two same-named Metal plugins targeting different
  accelerators is the single most likely M6b failure mode and is untested anywhere in the
  inspected repos. This is why M6b must never be combined with M5 Stage C in the same boot
  until each is proven separately (already the rule in `planning/04` M6).
- Caveat 3 — power: a non-off dGPU with no RTD3 means idle drain and heat for the life of
  the session, on a chassis whose panel/cooling were tuned for the 3050 being off in macOS.

### Display wiring on this Victus (the deciding constraint)

Verified earlier via Linux DRM (task brief) and consistent with `lspci -t` here:

| Output | Wired to | Driver path |
|---|---|---|
| Internal eDP (AUO 1920×1080@144) | AMD 760M | nullarc `PhxAMDFB` (primary) |
| USB-C (DP alt-mode) | AMD 760M | nullarc external-display work (M6a, WIP) |
| HDMI-A | NVIDIA RTX 3050 | NullMoth only (M6b, experimental) |

There is no firmware/OS path that moves HDMI to the AMD side. So "external display" splits
into two independent experiments with different drivers, different risks, and different
revert switches. Neither blocks the internal-panel milestone.

### Known nullarc limits that shape the plan

From `KNOWN_ISSUES.md` / `BUGS.md` (nerux clone, Russian):

- **B-32 (S1) memory**: apps die with SIGBUS pagein errors under memory pressure. Causes:
  BIOS UMA reserve (reference machine had 6.4 GB reserved, driver uses ~first 128 MB) and
  70–80 MB wired per Metal process (≈4 GB at 50 clients; pool growth fix partially applied).
  Upstream recommendation: reduce BIOS UMA to **1 GB**.
- **B-30 (S1) compute hang**: OpenCL/Geekbench-style kernels can hang the shared queue and
  take WindowServer down. Build 34 watchdog kills the hung VMID's waves after 3 s
  (`debug.phx_hang_ms`, `debug.phx_hang_kills`); verified with hangprobe, full Geekbench
  OpenCL retest still pending upstream. Apple's NN kernels (Espresso/MPSNeuralNetwork) are
  refused by the plugin; Photos analysis/Spotlight stay on CPU by design.
- **B-08 sleep**: no S3 (Phoenix firmware is S0ix-only, `_S3` renamed `XS3`, forcing S3
  hangs). S4 hibernate path is the plan (upstream in progress; QiRanChenk implemented it on
  WUJIE). Until M7, `disablesleep 1` is the safe default.
- **B-10 video**: VCN 4.0.2 decode not initialized upstream; all H.264/HEVC/AV1 decode is CPU.
  (A sibling Lecoo clone claims VCN via `vcnboot` works — outside this plan's clones,
  treat as a later optional experiment, not day-1.)
- **B-11 external**: upstream `PhxAMDFB` is eDP-only; DCN 3.1.4/DMUB modules integrated but
  uncalibrated. Upstream `DISPLAY-COMPUTE-2026-11-14.md` shows HDMI/USB-C modeset is
  preflight-gated and not deployed on the reference machine; zero-copy scanout deliberately
  disabled. QiRanChenk's daemon approach is the only inspected working external-AMD-display
  implementation, on their laptop.
- **B-24 OpenGL**: slow (CPU surface copies, sync waits). Improved, still the weak path.
  Metal paths (SceneKit ~118 fps) are the healthy ones.
- **Panel timings** (upstream): firmware lights many panels at 60 Hz by stretching blanking
  at the native line rate; both upstream and nerux have opt-out switches (`-phxfb60`,
  `nvram phxfb-60=1`; nerux experimental 120 Hz switch measures the frame counter and keeps
  the change only if it really runs at 120 Hz). Our panel's EDID preferred timing is
  144 Hz native, so the 60/120-stretch problem may not apply — but firmware GOP may still
  light it at 60 Hz. Measure, don't assume (verification criteria below).

## Recommended GPU stack

**Day-1 (M5): AMD-only.** Internal panel on nerux-real nullarc, dGPU powered off, firmware
framebuffer as the automatic fallback. HDMI/USB-C external outputs are explicitly deferred
to M6a/M6b so a failure there can never strand the machine without a working desktop.

1. **Driver set: nerux-real/nullarc-760M, one consistent commit.** Use its CI-built kexts
   (`build-kexts.yml` uploads a `kexts` artifact: PhxAccel + PhxBringup + PhxPower) or build
   all components on the target Mac from the same commit (`src/phxbringup/build.sh`,
   `src/phxaccel/build.sh`, `src/nmplugin/build.sh`, MacKernelSDK). Do not mix the upstream
   v0.4.0-alpha release `PhxBringup.kext` with nerux `PhxAccel` without checking the
   `phx-build` string and selector compatibility first — `install.sh` only checks presence.
   Record commit + built hashes in the LKG snapshot. (PhxPower: build it, but leave it
   disabled initially; it is untested upstream of the fork owner.)
2. **Fork choice rationale**: nerux is the only inspected codebase developed on this exact
   SKU (8645HS/760M, rev C6) and Tahoe 26.7 (synthetic EDID + AGDC 26.7 commands + plugin
   permission fix). Upstream luuumi is the alignment reference; before M5 Stage C, diff
   nerux HEAD against upstream HEAD for the post-v0.4.0 safety items (TMR derivation,
   accelerator identity, Firebat gating) and note any not yet merged. QiRanChenk branches
   are **not** the base; they are a feature donor pool (see below).
3. **Staging (unchanged from planning/04 M5, restated for GPU clarity)**:
   - Stage A: `PhxBringup.kext` in EFI after Lilu/VirtualSMC + AMFIPass, `SSDT-ALIB.aml`,
     AMFI boot-args, `csr-active-config 7F080000`, `SecureBootModel Disabled`. Desktop is
     still firmware-FB. Verify `phx-build` in ioreg.
   - Stage B: `install.sh` **without** `--windowserver` (apps get Metal, WindowServer stays
     on CPU). Verify Metal device appears, phxboot log ends `done`.
   - Stage C: `install.sh --windowserver` (full compositing) only after Stage B survives
     ≥3 reboots + 1 h mixed use, autologin on, user present, AC power.
4. **Feature donors, in adoption order** (after M5 Stage C soak, one at a time):
   - `phxboot-autorestore` (WUJIE `tools/phxboot` patch): macOS updates delete `PhxGPU`;
     apply immediately after Stage C, re-apply after every reinstall (planning/04 M5.4).
   - Scaled/HiDPI modes (QiRanChenk `scaled-modes` concept rebased on nerux): only if the
     native-only mode proves uncomfortable; nerux already has experimental HiDPI flags
     (`phxfb-x` bit handling) to try first — cheapest option first.
   - Hibernate (QiRanChenk `hibernate-resume` lineage): M7, with the full six-part WUJIE
     stack (policy kext, OC HibernateMode, pmset, phxwake, EC replay). Check nerux
     equivalence before porting (planning/04 M7).
   - `gfxoff`/`sdma-unhalt`/clock-gating/soft-cap (M8 power): measure idle draw first;
     apply only against measured numbers.
5. **dGPU day-1: off, twice over.** SSDT-DGPU-OFF adapted to the AMD ACPI path (confirm GPU
   `_ADR`/root-port path from the dumped DSDT — Linux shows `00:01.1 → 01:00.0`, i.e.
   `PciRoot(0x0)/Pci(0x1,0x1)/Pci(0x0,0x0)` in OC terms, **not** TrDiTu's Intel `Pci(0x1,0x0)`
   path; copying their path verbatim would target the wrong device) **and** DeviceProperties
   `disable-gpu`/boot-arg belt-and-braces only if the SSDT alone doesn't power it down
   (verify: ioreg absence + idle watts). This mirrors TrDiTu's build-48 known-good pattern.
6. **M6a (USB-C DP on AMD) after M5**: QiRanChenk `hdmi-fb2` + `tools/hdmi` daemon rebased
   onto the proven nerux build. Needs this machine's VBIOS captured from Linux
   (`/sys/kernel/debug/dri/<card>/amdgpu_vbios`, M0 evidence) and Linux DMUB firmware
   (`amdgpu/dcn_3_1_4_dmcub.bin`). Expect ≤340 MHz pixel clock, 8 bpc. HP EC/PD Type-C
   alt-mode entry is unproven — that is the experiment, not a config detail.
7. **M6b (HDMI on RTX 3050 via NullMoth) last, separate volume/EFI branch**: only if the
   user actually needs the HDMI port (Open question Q1). Follow TrDiTu's build-49→70
   lessons (csr `0x0A53`, `gfxrst=4` with WhateverGreen, remove `NMXAudio`, clear
   `nullmoth-nv-starts` if boot-guard trips, HDMI monitor attached before first start).
   Success test must include an fps measurement on the NVIDIA head to settle the
   issue-#507 1-FPS report for `10de:25ac`, plus a coexistence test proving the AMD panel
   still composites with Metal 3 while the NVIDIA plugin is loaded. If coexistence fails,
   M6b is abandoned; HDMI is not worth losing M5.

## UMA decision ladder

Current state: **512M** (Linux `mem_info_vram_total` = 512 MiB, GTT ≈ 11.6 GB), RAM 24 GB
class (22 GiB visible). Evidence pulled together:

- Driver's real firmware footprint is ~128 MB (PSP ring, 20 MB TMR, firmware at 64 MB)
  — `KNOWN_ISSUES.md` B-32. Upstream's problem was the opposite of ours: 6 GB UMA reserved
  starved RAM → swap-full SIGBUS deaths. Their fix direction is *down* to 1 GB.
- GEM12 went *up* to 8G because their patched PhxAccel wanted a 2 GB contiguous pool and
  allocation fell back to 512 MB otherwise (`README.md` fix table, `docs/01` layer 2).
  That was an HDMI-only machine with a custom pool patch; the 512 MB pool was not itself
  their blocker (EDID/permissions were).
- Stock nerux/upstream `PhxAccel` tries pool sizes `{512, 256, 128}` MB (phxfb.cpp
  `kPoolTry`) and falls back gracefully with a log line. WUJIE runs with 512 MB UMA
  including scaled-mode buffers in the reserve.
- Our native framebuffer is small: 1920×1080×144 Hz ≈ 8.3 MB/frame; even a 2560×1440
  HiDPI render buffer is ~15 MB. 512 MB UMA is not capacity-tight for the internal panel.

**Ladder — try in order, one rung per boot, stop at the first that passes M5 Stage C:**

| Rung | UMA setting | When | Notes |
|---|---|---|---|
| U0 | **512M (current, unchanged BIOS)** | First attempt, always | Zero BIOS risk. Matches WUJIE-proven size. Watch logs for `VRAM pool:` size and any fallback to per-allocation mode. |
| U1 | 1 GB via BIOS menu (if visible) | Only if U0 shows pool-allocation failure or B-32-style memory deaths with swap pressure | Upstream-recommended size. Still leaves RAM healthy. |
| U2 | 2 GB via BIOS menu (if visible) | Only if U1 still fails to allocate the pool | GEM12's pool target was 2 GB. Do not jump here pre-emptively. |
| — | 8G | **Never on this machine** | Would reserve 1/3 of RAM for a driver using ~128 MB; recreates the Firebat B-32 failure in reverse. GEM12's 8G was their workaround, not a recommendation. |

**If the BIOS hides the UMA option** (likely on stock F.07; user screenshots decide, Q2):

- First resort is to live with U0 — correctly, since U0 is the plan, not a compromise.
- `setup_var_cv`/UEFI variable writes against `AmdSetupPHX` are **not recommended** without a
  dumped IFR for BIOS **F.07** identifying the exact UMA variable, offset, and allowed values.
  The efivar being present only proves the variable store exists (it also carries SecureBoot
  state); it says nothing about which bits control UMA. Win-Raid reports for Victus fb-2000
  UMA editing (UMAF/Smokeless) describe freezes on save on related boards — a bricked-variable
  outcome on the only internal-drive laptop is not an acceptable trade for a problem U0
  probably doesn't have.
- If U0 fails *and* no menu option exists *and* a dumped F.07 IFR confirms the variable:
  that becomes a separate, user-approved, fully-backed-up experiment (SPI backup first,
  known-good EFI on USB, variables photographed before/after). Default answer remains no.

## Boot-args / kext wiring

### EFI (OpenCore `config.plist`) — GPU-relevant entries only

| Entry | Value / placement | Why |
|---|---|---|
| `PhxBringup.kext` | `EFI/OC/Kexts/`, Kernel→Add after Lilu + VirtualSMC, `MinKernel 25.0.0` | PSP/MES/GPUVM bring-up; everything else talks to it |
| `AMFIPass.kext` | Kernel→Add | Keeps AMFI-checking apps alive under `amfi=0x80`, needs `-amfipassbeta` on Tahoe |
| `SSDT-ALIB.aml` | `EFI/OC/ACPI/` (from nerux `hardware/acpi/`) | Stops `_SB.ALIB(0x0C)` ACPICA stalls on USB-C events (B-01) |
| `SSDT-DGPU-OFF.aml` (Victus-adapted) | `EFI/OC/ACPI/`, enabled day-1 | Powers the RTX 3050 down; removed only for M6b branch |
| BrightnessKeys, VoodooI2C/HID, VirtualSMC+SMCBatteryManager, RestrictEvents | per base EFI (planning/01) | Fn brightness keys, trackpad, battery — not GPU drivers but display-adjacent |
| `csr-active-config` | `7F080000` (data), also listed under NVRAM→Delete | SIP fully relaxed as nullarc install requires |
| `SecureBootModel` | `Disabled` | Required for ad-hoc signed plugin |
| DeviceProperties for iGPU `06:00.0` | none initially | Native `1002:1900` is matched by the driver; add spoofs only against a logged failure |
| DeviceProperties for dGPU `01:00.0` | `disable-gpu` only as belt-and-braces if SSDT-OFF insufficient | OC path is `Pci(0x1,0x1)/Pci(0x0,0x0)` here — verify from DSDT dump |

### NVRAM boot-args (phased)

```
# Installer / rescue L0 (no GPU accel yet):
  # (no amfi/phx args; PhxBringup disabled or absent)

# M5 Stage A+ (nullarc present), all under 7C436110-... with matching NVRAM→Delete entries:
  amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta phxdebug=1 keepsyms=1
  # keepsyms=1: symbolized panics. Deliberately NO debug=0x100 for daily use
  # (panic halts all cores spinning and drains the battery — WUJIE warning).

# Optional, only against logged symptoms, one at a time:
  -phxfb60            # stay at firmware refresh if the experimental switch misbehaves (nerux)
  revpatch=cpuname,sbvmm   # via RestrictEvents, if CPU-name spoofing is wanted (base EFI choice)
```

Explicitly **not** in the day-1 set: `phxfb2=1` / `phxfb3=1` (M6a), `nvfb=*/nvaccel=1/
-nvkmsnosmooth/gfxrst=4` (M6b), `phxgfxoff=1` (M8 power experiment), `-phxbringupoff`
(installer-only, WUJIE pattern).

### System-side (installed by `install.sh`, not EFI)

| Component | Location | Notes |
|---|---|---|
| `PhxAccel.kext` | `/Library/Extensions` → AuxKC rebuild | Framebuffer + accelerator + AGDC |
| `NVMTLDriver.bundle` + `nvmtl/` (Mesa RADV) | `/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU`, firmlinked from `/Library/GPUBundles` | Must stay world-readable (`go-w,a+rX`); root-only perms = silent no-accel (GEM12 layer 7) |
| `phxboot` LaunchDaemon | `/Users/Shared/gpu`, `/var/log/phxboot.log` | Bring-up + watchdogs + auto-fallback; patched with autorestore after Stage C |
| `nvrm610.conf` | in `PhxGPU/nvmtl/` | Plugin knobs incl. `NVMTL_WS_WAIT_COMPLETION=1` (GEM12/upstream B-58 workaround for cursor-trail racing) |

### M6b delta (separate EFI branch + spare volume, never day-1)

Remove SSDT-DGPU-OFF (+ `disable-gpu`), `csr-active-config 0x0A53`, add
`nvfb=1 nvaccel=1 nvfbheads=4 -nvkmsnosmooth gfxrst=4 ipc_control_port_options=0`
(keeping the `amfi=0x80 … -amfipassbeta phxdebug=1` core), delete NullMoth's auto-installed
`NMXAudio.kext` and rebuild AuxKC, attach the HDMI monitor before first boot.

## Feature matrix

| Feature | Internal eDP (AUO 1080p) | USB-C DP (AMD) | HDMI (NVIDIA) | Brightness | HiDPI |
|---|---|---|---|---|---|
| **Day-1 (M5)** | nerux nullarc, Stage A→C ladder | nothing (port is data/power only) | nothing (dGPU off) | nerux eDP probe path (DPCD AUX or PWM, whichever the panel uses) + BrightnessKeys; upstream fixed-path is PWM-based, ours is untested — verify slider + Fn keys | Native mode only first; nerux experimental HiDPI flags as first try |
| **If Stage C fails** | L1 apps-only Metal, else L0 firmware FB (single mode, logical brightness only) | — | — | L0: no guaranteed hardware control | L0: non-HiDPI single mode |
| **M6a** | unchanged | extended desktop, hotplug, display sleep, clamshell-out (WUJIE-validated pattern, HP port unproven); ≤340 MHz pclk, 8 bpc | still off | external DDC/CI brightness via daemon (WUJIE powerbar pattern) | external: EDID modes as-is |
| **M6b** | must still composite on AMD (coexistence test) | unchanged | NullMoth head, Metal for dGPU-chosen apps; **fps must be measured** (issue #507 report) | unchanged | unchanged |
| **M7 (sleep)** | display sleep works earlier (backlight-off handling); system sleep = S4 only via donor stack | clamshell-out only after M6a+M7 both proven | — | brightness level restored after wake (donor requirement) | scaled-mode state re-applied after wake (donor requirement) |

Panel specifics: native **1920×1080@144 Hz** (EDID preferred timing, verified above). Two
refresh risks: (1) GOP may light the panel at 60 Hz and nullarc may inherit a stretched
60 Hz timing — the frame-counter check decides; nerux's experimental switch only targets
120 Hz panels, so on a 144 Hz panel the correct tool may be a timing fix, not that switch.
Measure the actual scanout rate at Stage C. (2) At 144 Hz the vblank/frame-copy cost rises;
if WindowServer CPU or tearing is unacceptable at 144, dropping to 60 Hz via the
`-phxfb60`-equivalent path is an acceptable steady state, not a failure.

Display sleep vs system sleep must not be conflated (planning/04 M7): `pmset displaysleepnow`
backlight handling is a Stage-C feature; lid-close/system sleep stays `disablesleep 1`
until the M7 donor stack is installed and AC-tested.

## Risks

| # | Risk | Severity | Mitigation in this plan |
|---|---|---|---|
| R1 | Kernel panics / shutdown `pmap` corruption under GPU takeover (GEM12: 16 panics) | High | Stage A→B→C ladder with soaks; panic count is a Stage-C exit criterion; `phxboot` auto-fallback to firmware FB; rescue EFI (planning/04) |
| R2 | Mass `SIGKILL (Code Signature Invalid)` of system processes (GEM12 hypothesis) | High | Same soak monitors `cs_invalid_page` in logs; if Safari-class breakage appears, drop to L1/L0 and stop — do not patch codesigning |
| R3 | `amfi=0x80` system-wide: FairPlay (Apple TV+/Netflix in Safari) dead, some signature-checking apps refuse, TCC prompts suppressed for third-party apps | Medium, permanent at L1+ | Accepted cost, documented at M5 (planning/04); AMFIPass on; `tcc-grant.sh` pattern for camera/mic apps |
| R4 | GPU compute hang takes WindowServer/session down (B-30; NN kernels, Geekbench OpenCL) | Medium | Build-34+ watchdog verifies (`debug.phx_hang_kills` moves, session survives hangprobe-style test); plugin already refuses Espresso/MPSNN; avoid GPU-compute benchmarks as acceptance tests |
| R5 | Wrong Mesa topology/profile on our tuple (rev c6 / subsys 8c2f vs profile rev 202 / 8c6a) → wrong CU count or silent fallback | Medium | Pre-flight log check at Stage B: recorded profile identity + 8 CU; cosmetic "780M" naming is acceptable, 12-CU topology is not |
| R6 | Refresh stuck at 60 Hz, or tearing/CPU cost at 144 Hz | Low-Med | Measure frame counter at Stage C; 60 Hz steady state acceptable; `-phxfb60` opt-out exists |
| R7 | Brightness dead (panel uses neither probed path, or HP EC/PNLF differences) | Medium | Slider + Fn-key test is a Stage-C criterion; BrightnessKeys wired; fallback is fixed brightness at L0/L1 — log panel probe output (`PhxFB: BL:`) before guessing |
| R8 | M6b plugin collision (nullarc NVMTL vs NullMoth NVMTL) breaks AMD compositing or NVIDIA Metal | High for M6b only | Separate EFI/volume; coexistence test before any reliance; abandon M6b on failure, M5 unaffected |
| R9 | M6b dGPU always-on cost (no RTD3): idle watts, heat, fan noise | Medium for M6b only | Measure idle draw with dGPU live vs off before accepting; TrDiTu saw healthy temps but that's their chassis load |
| R10 | RTX 3050 (`25ac`) specifically broken/slow under NullMoth on Tahoe (issue #507 prior report) | M6b blocker if true | fps probe on the NVIDIA head is the M6b gate; Ti success in TrDiTu does not clear the non-Ti |
| R11 | BIOS variable route to UMA (UMAF/`setup_var_cv`) freezes or bricks F.07 | High if attempted | Not attempted (ladder U0/U1/U2 only). IFR dump + SPI backup + explicit user approval required before this is even discussed |
| R12 | Licenses: nullarc `PhxAccel`/`nmplugin` parts and NullMoth are PolyForm Noncommercial 1.0.0; Mesa patch MIT, bring-up MIT/GPL-2.0 | Legal | Personal noncommercial use only; do not redistribute built bundles; keep THIRD_PARTY_NOTICES with any local build artifacts |
| R13 | macOS update deletes `PhxGPU` → WindowServer Metal asserts → silent L0 | Medium | WUJIE autorestore patch at Stage C; update runbook rehearsed once (planning/04 M8) |
| R14 | `SafeEjectGPUService` / animation-wallpaper CPU burn under takeover | Low | Check `top` during soak; static wallpaper; kill-switch is L1/L0 |

## Open questions

For the user (screenshots/photos, no settings changed until M5 entry is agreed):

- **Q1 (decides M6b priority):** Is the HDMI port required day-1 (external monitor is the
  primary display), or is the internal panel sufficient with HDMI as a later experiment?
  Default assumption in this plan: internal panel suffices; M6b only if HDMI is a real need.
- **Q2 (UMA ladder):** BIOS setup screenshots: is there an "UMA Frame Buffer Size" option
  (Advanced/Chipset menus), what values does it offer, and what is it set to now? Also:
  "Above 4G Decoding" and any "Resizable BAR" / "Hybrid Graphics / MUX" options, and their
  current values (Above 4G/ReBAR state matters for NullMoth feasibility in M6b; Hybrid/MUX
  state determines whether the 3050 is even powered at boot).
- **Q3:** Anything plugged into USB-C during install testing (dock/monitor)? The M6a
  experiment needs a known-simple DP cable/adapter and a monitor that accepts ≤1440p-class
  timings; 4K60 expectation must be dropped (340 MHz ceiling).
- **Q4:** Is a second internal display output ever needed for clamshell/desk use, or is
  lid-closed operation a non-goal? (M6a+M7 clamshell-out is the hardest combination.)

## Verification criteria

**Pre-flight (before Stage A):**
- [ ] Clone commits and build provenance recorded (nerux commit, artifact hashes); nerux vs
      upstream-HEAD safety diff reviewed (TMR derivation, accelerator identity).
- [ ] DSDT dump confirms AMD-side ACPI paths for iGPU (`06:00.0`) and dGPU (`01:00.0`),
      `_S3`/`XS3` state, and PNLF/backlight device presence for the Victus board.
- [ ] BIOS screenshots filed (Q2); UMA left at 512M for U0.

**Stage A:** `ioreg -l | grep phx-build` prints a line; `kmutil showloaded` lists
PhxBringup; desktop unchanged (firmware FB); dGPU absent from ioreg / idle watts at
dGPU-off baseline.

**Stage B:** `install.sh --check` clean; Graphics shows Radeon 760M (name from SKU logic —
"780M" label acceptable only if CU count still reads 8); `/var/log/phxboot.log` ends `done`;
Metal app renders (SceneKit probe); WindowServer still CPU-composited; Mesa profile
identity log line recorded (R5); animated wallpaper off, `VTDecoderXPCService` idle.

**Stage C (M5 exit):** Graphics: **Metal 3**, 1920×1080, measured scanout rate recorded
(frame counter — expect 144, accept 60 with note); `sysctl debug.nvaccel_iop_ok` grows
while the screen changes; brightness slider **and** Fn keys change backlight (log
`PhxFB: BL:` path used); `pmset displaysleepnow` actually darkens the panel and wake
restores the level; 10-reboot soak + 2 h mixed-use soak with **zero panics, zero
WindowServer crash-loops, zero `cs_invalid_page` SIGKILL clusters**; `phxboot` fallback
behaviour demonstrated once (`phxboot-off` → firmware FB → remove → accel returns);
`PhxGPU.tgz` autorestore backup present; LKG-M5 snapshot taken (EFI + `/Users/Shared/gpu`).

**M6a exit (if attempted):** USB-C monitor extends desktop, survives 10 hot-plug cycles and
1 h connected, display sleep/wake clean, no panics; pixel clock/mode logged.

**M6b exit (if attempted):** both GPUs listed with Metal (760M Metal 3 **and** 3050 Metal),
HDMI head online, **measured fps on the NVIDIA head** (settles the #507 question for
`25ac`), panel compositing unaffected, idle watts with dGPU live recorded and accepted,
10 connect/disconnect cycles without panic. Any coexistence failure = abandon M6b, restore
LKG-M5, project still succeeds at M5.

Sources inspected for this plan: `repos/nullarc-760M-nerux-real/{README.md,KNOWN_ISSUES.md,BUGS.md,docs/INSTALL.md,hardware/REQUIRED_KEXTS.md,hardware/profiles/hp-760m.json,install/install.sh,.github/workflows/build-kexts.yml}`,
`repos/nullarc-luuumi-dev/docs/{UPDATE-2026-11-28.md,DISPLAY-COMPUTE-2026-11-14.md,CANDIDATE-2026-11-14.md}`,
`repos/gem12-tahoe-hackintosh/{README.md,docs/01-GPU接管.md,docs/07-稳定性与崩溃分析.md}`,
`repos/victus-15-fa0xxx-TrDiTu/{docs/NVIDIA-RUNBOOK.md,docs/STATE.md,docs/DRIVER-MATRIX.md,docs/GPU-STRATEGY.md,laptop-specs.md}`,
`repos/QiRanChenk-MECHREVO-WUJIE15XA-8745HS/README.md`, plus read-only Linux checks on this
machine (EDID parse, `lspci`, `mem_info_vram_total`). Issue #507 (NullMoth, RTX 3050 1 FPS)
is carried from prior project research and is flagged unverified above.
