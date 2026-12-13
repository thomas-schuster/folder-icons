#!/usr/bin/env python3
"""Build and install Finder sidebar icons from folders.json.

For every entry in folders.json a tiny host app with one Finder Sync
extension is built (both carrying the entry's icon). The extension "watches"
the listed folders, so Finder shows that icon for them in the sidebar.
Finder starts the extensions itself; the host apps never need to run.

Usage:  ./build.py               build + install to ~/Applications/FolderIcons + restart Finder
        ./build.py --no-restart  same, without restarting Finder
        ./build.py --uninstall   remove everything again
"""
import argparse
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE_ID = "local.foldericons"
INSTALL_DIR = Path.home() / "Applications" / "FolderIcons"
MIN_OS = "13.0"
VERSION = "1.0"
LSREGISTER = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
# Command Line Tools are enough (no Xcode license / Apple ID needed)
ENV = dict(os.environ, DEVELOPER_DIR=os.environ.get("DEVELOPER_DIR", "/Library/Developer/CommandLineTools"))


def run(*cmd, check=True, quiet=False):
    if not quiet:
        print("+", " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], check=check, env=ENV,
                          stdout=subprocess.DEVNULL if quiet else None)


def write_plist(path: Path, data: dict):
    with open(path, "wb") as f:
        plistlib.dump(data, f)


def make_icns(src: Path, dest: Path, sidebar_tool: Path):
    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "icon.iconset"
        iconset.mkdir()
        for size in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                px = size * scale
                name = f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
                run("sips", "-s", "format", "png", "-z", px, px, src, "--out", iconset / name, quiet=True)
        run(sidebar_tool, src, iconset)
        run("iconutil", "-c", "icns", iconset, "-o", dest)


def swiftc(out: Path, sources, extra=()):
    run("xcrun", "swiftc", "-O", "-target", f"arm64-apple-macos{MIN_OS}", *extra, "-o", out, *sources)


def bundle_plist(bundle_id, name, exe, pkg_type, symbol=None, **extra):
    if symbol:
        extra['CFBundleIcons'] = {'CFBundlePrimaryIcon': {'CFBundleSymbolName': symbol}}
    return {
        "CFBundleIdentifier": bundle_id,
        "CFBundleName": name,
        "CFBundleDisplayName": name,
        "CFBundleExecutable": exe,
        "CFBundlePackageType": pkg_type,
        "CFBundleIconFile": "icon",
        "CFBundleVersion": VERSION,
        "CFBundleShortVersionString": VERSION,
        "LSMinimumSystemVersion": MIN_OS,
        **extra,
    }


def load_config():
    entries = json.loads((ROOT / 'folders.json').read_text())
    if not isinstance(entries, list) or not entries:
        raise ValueError('Expected a non-empty list. Use --uninstall to remove all icons.')
    config = {}
    seen = set()
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or set(entry) - {'id', 'icon', 'folders', 'name', 'symbol'}:
            raise ValueError(f'Entry {index}: expected id, icon, folders and optionally name or symbol')
        if 'symbol' in entry and (not isinstance(entry['symbol'], str) or not entry['symbol'].strip()):
            raise ValueError(f'Entry {index}: expected a non-empty SF Symbol name')
        eid = entry.get('id')
        if not isinstance(eid, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,62}', eid):
            raise ValueError(f'Entry {index}: invalid id (use letters, digits and hyphens)')
        if eid.lower() in config:
            raise ValueError(f'Duplicate id: {eid}')
        for key in ('icon', 'name'):
            value = entry.get(key, eid if key == 'name' else None)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'{eid}: invalid {key}')
        icon = ROOT / entry['icon']
        if not icon.is_file() or icon.suffix.lower() != '.png':
            raise ValueError(f'{eid}: expected a PNG file at {icon}')
        with icon.open('rb') as image:
            header = image.read(24)
        if (len(header) != 24 or not header.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR')
                or header[16:20] != header[20:24] or not int.from_bytes(header[16:20], 'big')):
            raise ValueError(f'{eid}: expected a square PNG at {icon}')
        folders = entry.get('folders')
        if not isinstance(folders, list) or not folders:
            raise ValueError(f'{eid}: folders must be a non-empty list')
        for position, folder in enumerate(folders):
            if not isinstance(folder, str) or not folder.startswith(('/', '~/')):
                raise ValueError(f'{eid}: use an absolute path or ~/ for each folder')
            path = Path(folder).expanduser().resolve()
            if not path.is_dir():
                raise ValueError(f'{eid}: folder not found: {path}')
            stat = path.stat()
            identity = stat.st_dev, stat.st_ino
            if identity in seen:
                raise ValueError(f'Folder listed twice: {path}')
            seen.add(identity)
            folders[position] = str(path)
        config[eid.lower()] = entry
    return config


def fingerprint(entry):
    digest = hashlib.sha256(json.dumps(entry, sort_keys=True).encode())
    for source in (Path(__file__), ROOT / 'Sources/App/main.swift', ROOT / 'Sources/SidebarIcon.swift',
                   ROOT / 'Sources/Extension/FolderIconSync.swift', ROOT / entry['icon']):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def build(config, stage):
    host_bin = stage / "host"
    sidebar_tool = stage / "SidebarIcon"
    swiftc(sidebar_tool, [ROOT / 'Sources/SidebarIcon.swift'])
    ext_bin = stage / "FolderIconSync"
    ent = stage / 'sandbox.entitlements'
    write_plist(ent, {'com.apple.security.app-sandbox': True})
    swiftc(host_bin, [ROOT / "Sources/App/main.swift"])
    swiftc(ext_bin, [ROOT / "Sources/Extension/FolderIconSync.swift"], [
        "-parse-as-library", "-application-extension", "-module-name", "FolderIconSync",
        "-framework", "FinderSync", "-Xlinker", "-e", "-Xlinker", "_NSExtensionMain",
    ])

    for e in config:
        eid, name = e["id"], e.get("name", e["id"])
        app_id = f"{BASE_ID}.{eid}"
        app = stage / f"{eid}.app" / "Contents"
        appex = app / "PlugIns" / "FolderIconSync.appex" / "Contents"
        for d in (app / "MacOS", app / "Resources", appex / "MacOS", appex / "Resources"):
            d.mkdir(parents=True, exist_ok=True)

        make_icns(ROOT / e["icon"], app / "Resources" / "icon.icns", sidebar_tool)
        shutil.copy2(app / "Resources" / "icon.icns", appex / "Resources" / "icon.icns")
        shutil.copy2(host_bin, app / "MacOS" / "FolderIcons")
        shutil.copy2(ext_bin, appex / "MacOS" / "FolderIconSync")

        write_plist(app / "Info.plist", bundle_plist(app_id, name, "FolderIcons", "APPL",
                                                    symbol=e.get('symbol'), LSUIElement=True, FIHash=fingerprint(e)))
        write_plist(appex / "Info.plist", bundle_plist(
            f"{app_id}.sync", name, "FolderIconSync", "XPC!",
            symbol=e.get('symbol'),
            NSExtension={
                "NSExtensionPointIdentifier": "com.apple.FinderSync",
                "NSExtensionPrincipalClass": "FolderIconSync",
                "NSExtensionAttributes": {},
            },
            FIFolders=e['folders'],
        ))
        for bundle in (appex.parent, app.parent):
            run('codesign', '--force', '--sign', '-', '--entitlements', ent, bundle)
        run('codesign', '--verify', '--deep', '--strict', app.parent)


def installed_apps():
    managed = {}
    for app in INSTALL_DIR.glob('*.app'):
        info = app / 'Contents/Info.plist'
        if app.is_symlink() or not info.is_file():
            continue
        try:
            data = plistlib.loads(info.read_bytes())
        except plistlib.InvalidFileException:
            continue
        if (isinstance(data, dict) and data.get('CFBundleIdentifier') == f'{BASE_ID}.{app.stem}'
                and data.get('CFBundleExecutable') == 'FolderIcons'):
            managed[app.stem.lower()] = (app, data.get('FIHash'))
    return managed


def unregister(app):
    run('pluginkit', '-r', app / 'Contents/PlugIns/FolderIconSync.appex', check=False)
    run(LSREGISTER, '-u', app, check=False)


def activate(app):
    appex = app / 'Contents/PlugIns/FolderIconSync.appex'
    ext_id = f'{BASE_ID}.{app.stem}.sync'
    run(LSREGISTER, '-f', app)
    for _ in range(10):
        run('pluginkit', '-a', appex, check=False)
        time.sleep(1)
        out = subprocess.run(['pluginkit', '-mAv', '-i', ext_id], capture_output=True, text=True).stdout
        if str(appex) in out:
            run('pluginkit', '-e', 'use', '-i', ext_id)
            return
    raise RuntimeError(f'Could not register {ext_id}')


def replace_apps(stage, old, new):
    saved = {}
    added = []
    try:
        for app in old:
            backup = INSTALL_DIR / ('.' + app.name + '.backup')
            if backup.exists() or backup.is_symlink():
                raise RuntimeError(f'Recover previous backup first: {backup}')
            saved[app] = backup
            unregister(app)
            app.rename(backup)
        for app in new:
            (stage / app.name).rename(app)
            added.append(app)
            activate(app)
    except BaseException:
        for app in reversed(added):
            try:
                unregister(app)
            except OSError as error:
                print(f'Could not unregister {app}: {error}', file=sys.stderr)
            app.rename(stage / app.name)
        for app, backup in saved.items():
            if backup.exists():
                backup.rename(app)
        for app in saved:
            try:
                activate(app)
            except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
                print(f'Restored {app}, but registration failed: {error}', file=sys.stderr)
        raise
    for backup in saved.values():
        shutil.rmtree(backup)


def install(config):
    if INSTALL_DIR.is_symlink():
        raise ValueError(f'Refusing to modify symlink: {INSTALL_DIR}')
    installed = installed_apps()
    changed = {}
    for key, entry in config.items():
        target = INSTALL_DIR / (entry['id'] + '.app')
        if (target.exists() or target.is_symlink()) and key not in installed:
            raise ValueError(f'Refusing to overwrite {target}')
        if key not in installed or installed[key][1] != fingerprint(entry):
            changed[key] = entry
    old = [app for key, (app, _) in installed.items() if key not in config or key in changed]
    if not changed and not old:
        print('No changes.')
        return False
    INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=INSTALL_DIR, prefix='.stage-') as tmp:
        stage = Path(tmp)
        if changed:
            build(changed.values(), stage)
        replace_apps(stage, old, [INSTALL_DIR / (entry['id'] + '.app') for entry in changed.values()])
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Install Finder sidebar icons from folders.json')
    parser.add_argument('--uninstall', action='store_true', help='Remove managed apps')
    parser.add_argument('--no-restart', action='store_true', help='Leave Finder running')
    args = parser.parse_args()
    try:
        updated = install({} if args.uninstall else load_config())
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f'Error: {error}')
    if updated and not args.no_restart:
        run('killall', 'Finder', check=False)
