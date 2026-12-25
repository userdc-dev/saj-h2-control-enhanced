#!/usr/bin/env python3
"""Opt-in offline migration of the original, unmodified SAJ Energy dashboard.

Run only while Home Assistant is stopped. Never modify entity, history, forecast,
integration entry, resource, inverter or TOU dashboard storage.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

PATH = "saj-safe-monitor"
TOU = "saj-tou-control"
ORIGINAL_HASH = "6c14b685e9d4400b279988dd26d61e8d5e8c18dfce53397f0726bdc4894d5f34"
NOOP = '''async def async_ensure_dashboard(hass):
    """Retired by SAJ H2 Control Enhanced; retain monitoring and custom cards."""
    return None
'''
EXPECTED = {"title": "SAJ Energy", "views": [{
    "title": "SAJ Energy", "path": "monitor", "icon": "mdi:solar-power",
    "type": "panel", "cards": [{"type": "custom:saj-safe-monitor-card"}],
}]}


def digest(source):
    return hashlib.sha256(source.replace('\r\n', '\n').strip().encode()).hexdigest()


def read_regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    return path.read_bytes()


def patch_monitor(path):
    """Return replacement bytes only for the exact known legacy function."""
    if not path.exists():
        init = path.with_name("__init__.py")
        if init.exists() and "frontend_setup" in read_regular(init).decode():
            raise ValueError("Monitor imports a missing frontend module; inspect manually.")
        return None
    raw = read_regular(path)
    source = raw.decode("utf-8")
    tree = ast.parse(source)
    functions = [n for n in tree.body if isinstance(n, ast.AsyncFunctionDef)
                 and n.name == "async_ensure_dashboard"]
    if len(functions) != 1:
        raise ValueError("Unknown monitor dashboard implementation; no changes made.")
    fn = functions[0]
    lines = source.splitlines(keepends=True)
    original = "".join(lines[fn.lineno-1:fn.end_lineno])
    if digest(original) == digest(NOOP):
        return None
    constants = {n.targets[0].id: n.value.value for n in tree.body
                 if isinstance(n, ast.Assign) and len(n.targets) == 1
                 and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant)}
    if (digest(original) != ORIGINAL_HASH or fn.decorator_list or
            constants.get("PATH") != PATH or constants.get("CARD") != "custom:saj-safe-monitor-card"):
        raise ValueError("Unknown/custom monitor dashboard code; no changes made.")
    lines = source.splitlines(keepends=True)
    updated = "".join(lines[:fn.lineno-1]) + NOOP + "".join(lines[fn.end_lineno:])
    ast.parse(updated)
    return updated.encode("utf-8")


def load_storage(path, key):
    doc = json.loads(read_regular(path))
    if not isinstance(doc, dict) or doc.get("key") != key or doc.get("version") != 1:
        raise ValueError(f"Unknown storage schema: {path}")
    if not isinstance(doc.get("data"), dict):
        raise ValueError(f"Malformed storage: {path}")
    return doc


def view_path(storage, item):
    ident = item.get("id")
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", ident):
        raise ValueError("Unexpected dashboard ID; no changes made.")
    return storage / f"lovelace.{ident}"


def atomic_write(path, content):
    info = path.stat()
    fd, tmp = tempfile.mkstemp(prefix=".saj-retire-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, info.st_mode & 0o7777)
        if hasattr(os, 'geteuid') and os.geteuid() == 0:
            os.chown(tmp, info.st_uid, info.st_gid)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def retire(config):
    storage = config / ".storage"
    frontend = config / "custom_components/saj_h2_safe/frontend_setup.py"
    replacement = patch_monitor(frontend)
    index = storage / "lovelace_dashboards"
    changes, extras = {}, []
    if replacement is not None:
        changes[frontend] = replacement
    if index.exists():
        doc = load_storage(index, "lovelace_dashboards")
        items = doc["data"].get("items")
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            raise ValueError("Malformed Lovelace dashboard list.")
        legacy = [i for i in items if i.get("url_path") == PATH]
        if len(legacy) > 1:
            raise ValueError("Multiple legacy dashboard records; no changes made.")
        if legacy:
            old = legacy[0]
            if (old.get("title") != "SAJ Energy" or old.get("icon") != "mdi:solar-power"
                    or old.get("mode") != "storage" or old.get("require_admin", False)
                    or set(old) - {"id", "url_path", "title", "icon", "mode", "require_admin", "show_in_sidebar"}):
                raise ValueError("Legacy dashboard metadata is customized; no changes made.")
            old_view = view_path(storage, old)
            if load_storage(old_view, old_view.name)["data"].get("config") != EXPECTED:
                raise ValueError("Legacy dashboard layout is customized; no changes made.")
            tou = [i for i in items if i.get("url_path") == TOU]
            if len(tou) != 1 or tou[0].get("mode") != "storage":
                raise ValueError("Existing SAJ TOU dashboard not confirmed; no changes made.")
            tou_view = view_path(storage, tou[0])
            if not isinstance(load_storage(tou_view, tou_view.name)["data"].get("config"), dict):
                raise ValueError("Existing TOU layout not confirmed; no changes made.")
            if old_view == tou_view:
                raise ValueError("Dashboard IDs conflict; no changes made.")
            # Keep the old layout file intact, and remove only its route record.
            # No resource removal: a user-created card may still use it.
            extras.append(old_view)
            doc["data"]["items"] = [i for i in items if i is not old]
            changes[index] = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()
    if not changes:
        print("Legacy dashboard already absent; no changes needed.")
        return None
    # Validate everything and back up every affected file before the first write.
    base = config / ".saj-h2-backups"
    base.mkdir(exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="legacy-dashboard-", dir=base))
    for path in [*changes, *extras]:
        dest = backup / path.relative_to(config)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
    print(f"Legacy dashboard backup: {backup}")
    applied = []
    try:
        for path, content in changes.items():
            atomic_write(path, content)
            applied.append(path)
    except Exception:
        for path in reversed(applied):
            atomic_write(path, (backup / path.relative_to(config)).read_bytes())
        raise
    print("Retired legacy SAJ Energy dashboard; monitoring and TOU data preserved.")
    return backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--ha-stopped", action="store_true", required=True,
                        help="Confirm HA is stopped; never run against live storage.")
    args = parser.parse_args()
    if not args.config.is_dir():
        parser.error("Config directory does not exist.")
    try:
        retire(args.config.resolve())
    except (ValueError, OSError, SyntaxError) as exc:
        parser.exit(1, f"Legacy dashboard retirement failed: {exc}\n")


if __name__ == "__main__":
    main()
