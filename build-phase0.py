#!/usr/bin/env python3
"""Build Phase-0 EFI for HP Victus 15-fb2xxx from Lecoo base.

Applies Delta A from planning/01-efi-installer.md:
- fresh SMBIOS for MacBookPro16,1 (from inventory/smbios-generated.txt, macserial output)
- ROM from eno1 MAC (RTL8168)
- cpuid_cores_per_package Replace byte 08 -> 06 (8645HS = 6 cores)
- revcpuname -> Ryzen 5 8645HS / Radeon 760M
- Kernel.Quirks.DisableIoMapper = True (schema OC 1.0.8, ocvalidate-verified)
- prev-lang:kbd = en-US:252 (Recovery/installer berbahasa Inggris)
- UEFI.APFS MinDate=20200306 MinVersion=1412101001000000
- config-install.plist variant B: -phxbringupoff, amfi trio removed
Output: efi-phase0/EFI (workspace copy; copy to USB stick separately)
Serials are never printed.
"""
import plistlib, re, shutil, uuid, pathlib, sys

ROOT = pathlib.Path('/home/ibaysander/hackintosh')
SRC = ROOT / 'repos/iicto-Lecoo-N155A-2025/EFI'
DST = ROOT / 'efi-phase0/EFI'
MAC = 'ENTER_ETHERNET_MAC_12HEX'  # eno1 RTL8168, verified via /sys/class/net/eno1/address
CPU_NAME = 'AMD Ryzen 5 8645HS w/ Radeon 760M Graphics'

# --- parse macserial output: first two long alnum tokens are SN, MLB ---
txt = (ROOT / 'inventory/smbios-generated.txt').read_text()
tokens = re.findall(r'[A-Z0-9]{11,17}', txt)
assert len(tokens) >= 2, f'macserial output unparseable: {len(tokens)} tokens'
SN, MLB = tokens[0], tokens[1]
new_uuid = str(uuid.uuid4()).upper()
print(f'SMBIOS: product=MacBookPro16,1 SN(len={len(SN)}) MLB(len={len(MLB)}) UUID generated, ROM from eno1')

if DST.exists():
    shutil.rmtree(DST.parent)
shutil.copytree(SRC, DST)

def adapt(d, label):
    # SMBIOS identity
    g = d['PlatformInfo']['Generic']
    g['SystemProductName'] = 'MacBookPro16,1'
    g['SystemSerialNumber'] = SN
    g['MLB'] = MLB
    g['SystemUUID'] = new_uuid
    g['ROM'] = bytes.fromhex(MAC)
    # IOMMU quirk (Victus BIOS toggle unknown; QiRanChenk ships True)
    # NOTE: OC 1.0.8 schema puts DisableIoMapper in Kernel->Quirks (ocvalidate-verified)
    d['Kernel']['Quirks']['DisableIoMapper'] = True
    # APFS volume detection fix (PM9A1 / OC 0.7.2+)
    d['UEFI']['APFS']['MinDate'] = 20200306
    d['UEFI']['APFS']['MinVersion'] = 1412101001000000
    # CPU core count patches: 8 -> 6 cores
    n = 0
    for e in d['Kernel']['Patch']:
        if 'cpuid_cores_per_package' in e.get('Comment', '') and e.get('Enabled'):
            r = bytearray(e['Replace'])
            assert r[1] == 0x08, (label, e['Comment'], r.hex())
            r[1] = 0x06
            e['Replace'] = bytes(r)
            n += 1
    # CPU name spoof
    for vals in d['NVRAM']['Add'].values():
        if 'revcpuname' in vals:
            vals['revcpuname'] = CPU_NAME
    # Recovery/installer language: English (base Lecoo ships zh-Hans:252)
    for vals in d['NVRAM']['Add'].values():
        if 'prev-lang:kbd' in vals:
            vals['prev-lang:kbd'] = 'en-US:252'
    d['Misc']['Security']['SecureBootModel'] = 'Disabled'
    print(f'{label}: cores patched={n}, SMBIOS+ROM set, DisableIoMapper=True, APFS min set, revcpuname+prev-lang=en-US set')
    return d

def load(p):
    with open(p, 'rb') as f:
        return plistlib.load(f)

def save(d, p):
    with open(p, 'wb') as f:
        plistlib.dump(d, f)
    # re-load to prove validity
    load(p)
    print(f'  saved+validated: {p.name}')

for name in ('config.plist', 'config.rescue.plist', 'config.vhda.plist'):
    p = DST / 'OC' / name
    save(adapt(load(p), name), p)

# Variant B installer profile derived from main config
d = load(DST / 'OC' / 'config.plist')
for vals in d['NVRAM']['Add'].values():
    if 'boot-args' in vals:
        args = vals['boot-args'].split()
        drop = {'amfi=0x80', 'amfi_get_out_of_my_way=0x1', '-amfipassbeta'}
        args = [a for a in args if a not in drop] + ['-phxbringupoff']
        vals['boot-args'] = ' '.join(args)
save(d, DST / 'OC' / 'config-install.plist')

# Hide duplicate ESP picker entry when sharing ESP
(DST / 'OC' / '.contentVisibility').write_text('Disabled')
print('added OC/.contentVisibility')
print('Phase-0 EFI built at', DST)
