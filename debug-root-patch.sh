#!/bin/bash
# Debug: test rilevamento root patch da riga di comando
echo "=== Test Root Patch Detection ==="
echo ""

# 1. Verifica SIP
echo "--- SIP Status ---"
csrutil status 2>&1
echo ""

# 2. Verifica probe hardware
echo "--- Probe Hardware ---"
source .build_venv/bin/activate
python3 -c "
import sys
sys.path.insert(0, '.')
from opencore_legacy_patcher.detections import device_probe
computer = device_probe.Computer.probe()
print(f'Modello: {computer.real_model}')
for gpu in computer.gpus:
    print(f'GPU: arch={gpu.arch}, device_id=0x{gpu.device_id:04x}')
print(f'WiFi: {computer.wifi.__class__.__name__} chipset={computer.wifi.chipset if computer.wifi else \"N/A\"}')
print(f'RAM: {computer.ram}')
" 2>&1
echo ""

# 3. Verifica detection patches
echo "--- Detection Patch ---"
source .build_venv/bin/activate
python3 -c "
import sys, logging
sys.path.insert(0, '.')
logging.disable(logging.CRITICAL)
from opencore_legacy_patcher.detections import device_probe
from opencore_legacy_patcher import constants
from opencore_legacy_patcher.datasets.os_data import os_data
from opencore_legacy_patcher.sys_patch.patchsets.detect import HardwarePatchsetDetection
c = constants.Constants()
c.computer = device_probe.Computer.probe()
c.detected_os = 24
c.detected_os_minor = 0
c.detected_os_build = '24A'
c.detected_os_version = '15.0'
detection = HardwarePatchsetDetection(constants=c)
props = detection.device_properties
print('Risultati:')
for k, v in props.items():
    print(f'  {k}: {v}')
print(f'')
print(f'can_patch: {detection.can_patch}')
print(f'can_unpatch: {detection.can_unpatch}')
" 2>&1
