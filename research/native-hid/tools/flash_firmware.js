'use strict';

const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const components = {
  controller: { target: 'GS_G7_Pro_CE_DV', version: '2.29', dualBackup: 1 },
  receiver: { target: 'GS_G7_Pro_CE_DG', version: '1.35', dualBackup: 0 },
};
const dllHash = '7e2ac7c2bed6266a391c830699763706d4d5628ce1676cfc31dd763b8d3c7e78';
// Finished owner-supplied images only. These are separate from the No_Key research exports.
const candidates = {
  controller: {
    version: '2.42', size: 2192704,
    source_sha256: 'df349e29366f13a6d2e6d366cd9d6fcf14d80f4b902f31e878564eaf11e07466',
    result_sha256: '26e68401108aab40a32f3c4d50f94906c207a55a24e98b4cfce33db44a2973ce',
  },
  receiver: {
    version: '1.42', size: 1481440,
    source_sha256: '1e9948c8d84e4235f36cb5f6a5c12e337a05b9e4fe523577ae782b7f49887a9f',
    result_sha256: '4056b0e64fce498558564fb0257999f611f5b7a891e1469cccf394003b0caf2e',
  },
};

// Original Key images from GameSir Connect 1.17.7. No patched variant for this route.
const archivedStock = {
  controller: { version:'2.39', size:2185792,
    source_sha256:'aff23b623e02cd02fc510c7432a5fd0f27d071bd1eb991f9a4ae310f3e9c66f4' },
  receiver: { version:'1.39', size:1851584,
    source_sha256:'f446ab4f1c77dd7d264eaa1e4a7ee52e0aacd49928d0354a21922ee13e43796f' },
};

const checkRecovery = String.raw`
$ErrorActionPreference = 'Stop'
$devices = @(Get-PnpDevice -PresentOnly)
$boot = @($devices | Where-Object { $_.InstanceId -like 'USB\VID_4C4A&PID_3442\*' })
$disk = @($devices | Where-Object { $_.InstanceId -like 'USBSTOR\DISK&VEN_BR27&PROD_UBOOT1.00&REV_1.00\*' })
$normal = @($devices | Where-Object { $_.InstanceId -match '^USB\\VID_3537&PID_(0575|10C5|10C6|10B8)\\' })
$connect = @(Get-Process -Name 'GameSir Connect' -ErrorAction SilentlyContinue |
    Where-Object { $_.Id -ne [int]$env:PANDA_FLASH_PROCESS_ID })
if ($connect.Count) { throw 'Close GameSir Connect completely before using this tool.' }
if ($boot.Count -ne 1 -or $disk.Count -ne 1 -or $normal.Count) {
    throw 'Expected one BR27 device in recovery and no other GameSir target connected.'
}
$parent = Get-PnpDeviceProperty -InstanceId $disk[0].InstanceId -KeyName DEVPKEY_Device_Parent
$driveName = $env:PANDA_FLASH_DRIVE + ':\'
$volume = @($devices | Where-Object { $_.FriendlyName -eq $driveName })
$volumeStem = 'SWD\WPDBUSENUM\_??_' + $disk[0].InstanceId.Replace('\', '#') + '#'
if ($parent.Data -ne $boot[0].InstanceId -or $volume.Count -ne 1 -or
    -not $volume[0].InstanceId.StartsWith($volumeStem, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'The selected drive does not map to the BR27 recovery device.'
}
$boot[0].InstanceId
`;

function recoveryIdentity(drive) {
  try {
    return execFileSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', checkRecovery], {
      env: { ...process.env, PANDA_FLASH_DRIVE: drive, PANDA_FLASH_PROCESS_ID: String(process.pid) },
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
      timeout: 20000,
      windowsHide: true,
    }).trim();
  } catch (error) {
    throw new Error(`Windows recovery check failed. ${error.stderr?.trim() || error.message}`);
  }
}

function sha256(data) {
  return crypto.createHash('sha256').update(data).digest('hex');
}

function requireSuccess(result, action) {
  if (result !== 0) throw new Error(`${action} failed with GameSir code ${result}.`);
}

function cString(buffer) {
  return buffer.toString('utf8').split('\0', 1)[0].trim();
}

function main() {
  const [component, drive, patchedPath, stockPath, ...options] = process.argv.slice(2);
  const stock = options[0] === '--stock';
  if (stock) options.shift();
  const archived = stock && options[0] === '--archived';
  if (archived) options.shift();
  const candidate = options[0] === '--candidate';
  if (archived && candidate) throw new Error('Invalid archived original selection.');
  const queue3 = candidate && options[1] === '--queue3';
  if (stock && queue3) throw new Error('Stock and Queue3 are separate images.');
  let source;
  let allowUntested = false;
  if (candidate || stock) {
    if (candidate) options.shift();
    if (queue3) {
      if (component !== 'receiver') throw new Error('Queue3 is receiver-only.');
      options.shift();
    }
    if (options[0] === '--from-version') {
      options.shift();
      source = options.shift();
      if (!/^\d\.\d\.\d$/.test(source || '')) throw new Error('Missing checked source version.');
      if (options[0] === '--allow-untested') {
        options.shift();
        allowUntested = true;
      }
    }
  }
  const rollback = options[0] === '--rollback-from';
  const remaining = options.slice(rollback ? 2 : 0);
  const expected = remaining[0] === '--expect-device' ? remaining[1] : undefined;
  if (remaining[0] === '--expect-device' && !/^[0-9a-f]{64}$/.test(expected || '')) {
    throw new Error('Missing recovery identity. Run the check again.');
  }
  const [action, ...extra] = remaining.slice(expected ? 2 : 0);
  const inspect = action === '--inspect' && !rollback && !expected;
  if (queue3 && !inspect && source !== '1.4.2') throw new Error('Queue3 requires receiver 1.4.2.');
  if ((candidate || stock) && (rollback || (inspect ? source !== undefined : !(expected && source && action === '--write')))) {
    throw new Error('Experimental installs require an exact version and a fresh Studio check.');
  }
  if (!Object.prototype.hasOwnProperty.call(components, component) || !/^[D-Z]$/.test(drive || '') ||
      !patchedPath || !stockPath || (action !== undefined && action !== '--write' && !inspect) || extra.length) {
    throw new Error('Usage: flash_firmware.js <controller|receiver> <drive letter> <patched.ufw> <stock.ufw> [--rollback-from X.Y.Z] [--write]');
  }
  if (process.platform !== 'win32' || process.arch !== 'ia32' ||
      path.basename(process.execPath).toLowerCase() !== 'gamesir connect.exe') {
    throw new Error('Run this script with the 32-bit GameSir Connect executable in Node mode. See the flashing guide.');
  }

  const { target, version: baseline, dualBackup } = components[component];
  const version = archived ? archivedStock[component].version : candidate ? candidates[component].version : baseline;
  let installed = source ? source.slice(0, 3) + source[4] : version;
  const known = [baseline, candidates[component].version];
  // Fixed-width vendor versions sort in firmware order. Zero is not a usable reading.
  const untestedUpgrade = current => candidate && !stock && !queue3 && !known.includes(current) &&
    /^\d\.\d\d$/.test(current) && current > '0.00' && current < version;
  if (!inspect && (candidate || stock) && !known.includes(installed) && !untestedUpgrade(installed)) {
    throw new Error('Unsupported source version.');
  }
  if (allowUntested !== untestedUpgrade(installed)) {
    throw new Error('Untested upgrade confirmation does not match the checked version.');
  }
  if (rollback) {
    const match = /^([12])\.(\d)\.(\d)$/.exec(options[1] || '');
    if (!match || match[1] !== version[0] || Number(match[2] + match[3]) <= Number(version.slice(2))) {
      throw new Error('Rollback requires an exact newer X.Y.Z version in the same firmware family.');
    }
    installed = match[1] + '.' + match[2] + match[3];
  }
  const manifest = archived ? archivedStock[component] : candidate ? candidates[component] :
    JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'patches', `${component}.json`), 'utf8'));
  const firmware = fs.readFileSync(patchedPath);
  const stockHash = archived ? archivedStock[component].source_sha256 : candidate ? candidates[component].source_sha256 : {
    controller: '4d2982df76d92f0ef7564a98005c8b01c25e0c9d1f995becbe1afe72e55882c4',
    receiver: '439e185b5e4dc3cf62e359aca82775a878bae9af7a05ce0c904588561c6d262a',
  }[component];
  if (stock && (stockPath !== patchedPath || manifest.source_sha256 !== stockHash)) {
    throw new Error('Restore requires the exact original GameSir Key package.');
  }
  const resultHash = stock ? stockHash : queue3 ? '952bcd8c01976f17f67a0ed92cdd236b547f020a5391601b18b4626b17f67d30' : manifest.result_sha256;
  if (firmware.length !== manifest.size || sha256(firmware) !== resultHash) {
    throw new Error('The package does not match the selected image for this component.');
  }
  if (sha256(fs.readFileSync(stockPath)) !== manifest.source_sha256) {
    throw new Error('The saved stock package does not match the source image for this component.');
  }

  const resources = path.join(path.dirname(process.execPath), 'resources');
  const dllPath = path.join(resources, 'dfu', 'jl_firmware_upgrade_x86.dll');
  if (sha256(fs.readFileSync(dllPath)) !== dllHash) {
    throw new Error('This GameSir updater DLL differs from the one used in the hardware test.');
  }
  const modules = path.join(resources, 'app.asar.unpacked', 'node_modules');
  const ffi = require(path.join(modules, 'ffi-napi'));
  const ref = require(path.join(modules, 'ref-napi'));
  const dll = ffi.Library(dllPath, {
    JL_loadUfwData: ['int', ['pointer', 'int']],
    JL_getUfwCrc: ['int', ['pointer', 'pointer']],
    JL_getUfwPidVid: ['int', ['pointer', 'int', 'pointer', 'int']],
    JL_queryDevicePidVid: ['int', ['char', 'pointer', 'int', 'pointer', 'int']],
    JL_queryDeviceDesc: ['int', ['char', 'pointer', 'int']],
    JL_setDualBackupBurning: ['int', ['int']],
    JL_upgradeDevice: ['int', ['char', 'bool', 'bool', 'pointer']],
  });

  requireSuccess(dll.JL_loadUfwData(firmware, firmware.length), 'Loading the selected package');
  const fileTarget = Buffer.alloc(16);
  const fileVendor = Buffer.alloc(4);
  requireSuccess(dll.JL_getUfwPidVid(fileTarget, fileTarget.length, fileVendor, fileVendor.length), 'Checking the package target');
  requireSuccess(dll.JL_getUfwCrc(ref.alloc('short'), ref.alloc('int')), 'Checking the package CRC');
  if (cString(fileTarget) !== target || cString(fileVendor) !== version) {
    throw new Error(`Expected package target ${target} version ${version}.`);
  }

  const recovery = recoveryIdentity(drive);
  if (!recovery || (expected && expected !== sha256(recovery))) {
    throw new Error('Recovery device changed. Run the check again.');
  }
  const driveCode = drive.charCodeAt(0);
  function checkDevice() {
    const deviceTarget = Buffer.alloc(16);
    const deviceVersion = Buffer.alloc(4);
    const description = Buffer.alloc(64);
    requireSuccess(dll.JL_queryDevicePidVid(driveCode, deviceTarget, deviceTarget.length, deviceVersion, deviceVersion.length), 'Reading the recovery target');
    requireSuccess(dll.JL_queryDeviceDesc(driveCode, description, description.length), 'Reading the recovery description');
    if (inspect) {
      const current = cString(deviceVersion);
      if (queue3 && current !== '1.42') throw new Error('Queue3 requires receiver 1.4.2. For older versions, install Standard first.');
      if (candidate || stock ? !known.includes(current) && !untestedUpgrade(current) :
          (!/^[12]\.\d\d$/.test(current) || current[0] !== version[0] || current < version)) {
        throw new Error(`Unsupported starting version ${current || '(missing)'} for this image. Installation stopped.`);
      }
      installed = current;
    }
    if (cString(deviceTarget) !== target || cString(deviceVersion) !== installed ||
        cString(description).toLowerCase() !== 'br27uboot1.00') {
      throw new Error(`Expected ${target} version ${installed} in BR27 recovery. Found ${cString(deviceTarget)}, ${cString(deviceVersion)}, ${cString(description)}.`);
    }
  }
  checkDevice();
  if (inspect) {
    console.log('PANDA_CHECK ' + JSON.stringify({target, installed, version, identity: sha256(recovery),
      image: resultHash, stock}));
  }
  console.log(`Verified ${target} on ${drive}: installed ${installed}, destination ${version}, ${stock ? 'GameSir original' : 'native HID'}, SHA-256 ${resultHash}.`);
  if (action !== '--write') {
    console.log('Preflight complete. No firmware was written.');
    return;
  }

  if (recoveryIdentity(drive) !== recovery) throw new Error('The recovery device changed during preflight.');
  checkDevice();
  requireSuccess(dll.JL_setDualBackupBurning(dualBackup), 'Setting the GameSir update mode');
  fs.writeSync(1, 'EXPERIMENTAL FLASH STARTING. Leave the target connected until the updater returns.\n');
  const result = dll.JL_upgradeDevice(driveCode, false, true, null);
  if (result !== 0) throw new Error(`The write was attempted and GameSir returned code ${result}. Check recovery before another attempt.`);
  console.log('GameSir reported success. Verify normal operation as described in the flashing guide.');
}

try {
  main();
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
