"""Resolve Family Smart runtime data root (outside install dir).

Copy into each product as app/runtime_paths.py (or src/...); keep logic identical.
"""

from __future__ import annotations

import os
import platform
import shutil
from pathlib import Path


def platform_family_data_root(product_id: str) -> Path:
    """OS default: .../family-smart/<productId>/"""
    pid = (product_id or "unknown").strip() or "unknown"
    system = platform.system().lower()
    home = Path.home()
    if system == "darwin":
        return home / "Library" / "Application Support" / "family-smart" / pid
    if system == "windows":
        base = os.environ.get("LOCALAPPDATA") or str(home / "AppData" / "Local")
        return Path(base) / "family-smart" / pid
    return home / ".local" / "share" / "family-smart" / pid


def _dir_nonempty(path: Path) -> bool:
    if not path.is_dir():
        return False
    try:
        next(path.iterdir())
        return True
    except StopIteration:
        return False


def _legacy_candidates(install_root: Path, legacy_relative: str) -> list[Path]:
    """Prefer current install data; also check MXOnePeer `<install>.previous` while it still exists."""
    rel = legacy_relative
    out: list[Path] = [install_root / rel, Path(str(install_root) + ".previous") / rel]
    # Dedupe while preserving order
    seen: set[str] = set()
    uniq: list[Path] = []
    for path in out:
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        uniq.append(path)
    return uniq


def _migrate_tree_items(src: Path, data_root: Path) -> None:
    for item in src.iterdir():
        dest = data_root / item.name
        if dest.exists():
            continue
        try:
            shutil.move(str(item), str(dest))
        except OSError:
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)


def migrate_legacy_install_data(
    *,
    data_root: Path,
    install_root: Path,
    legacy_relative: str = "data",
) -> None:
    """Move install_root/<legacy> (or <install>.previous/<legacy>) into data_root once."""
    marker = data_root / ".migrated_from_install"
    if marker.is_file():
        return
    try:
        data_resolved = data_root.resolve()
    except OSError:
        data_resolved = data_root

    chosen: Path | None = None
    for candidate in _legacy_candidates(install_root, legacy_relative):
        try:
            legacy = candidate.resolve()
        except OSError:
            legacy = candidate
        if not legacy.is_dir():
            continue
        try:
            if legacy == data_resolved or data_resolved in legacy.parents:
                continue
        except OSError:
            pass
        if _dir_nonempty(legacy):
            chosen = legacy
            break
        if chosen is None:
            chosen = legacy

    if chosen is None or not chosen.is_dir():
        marker.write_text("no-legacy\n", encoding="utf-8")
        return
    try:
        if chosen.resolve() == data_resolved or data_resolved in chosen.resolve().parents:
            marker.write_text("legacy-is-target\n", encoding="utf-8")
            return
    except OSError:
        pass

    data_root.mkdir(parents=True, exist_ok=True)
    _migrate_tree_items(chosen, data_root)
    marker.write_text(f"from:{chosen}\n", encoding="utf-8")
    try:
        if not _dir_nonempty(chosen):
            chosen.rmdir()
    except OSError:
        pass


def migrate_legacy_named_dir(
    *,
    data_root: Path,
    install_root: Path,
    relative: str,
    marker_name: str,
) -> Path:
    """Ensure data_root/<relative> exists; migrate from install or `<install>.previous` once."""
    target = data_root / relative
    marker = data_root / marker_name
    if marker.is_file():
        target.mkdir(parents=True, exist_ok=True)
        return target
    target.mkdir(parents=True, exist_ok=True)
    source: Path | None = None
    for candidate in _legacy_candidates(install_root, relative):
        if candidate.is_dir() and _dir_nonempty(candidate):
            source = candidate
            break
    if source is not None:
        try:
            if source.resolve() != target.resolve():
                _migrate_tree_items(source, target)
        except OSError:
            pass
    marker.write_text(f"from:{source or 'none'}\n", encoding="utf-8")
    return target


def resolve_family_data_root(
    *,
    product_id: str,
    env_var: str,
    install_root: Path,
    legacy_relative: str = "data",
    migrate: bool = True,
) -> Path:
    override = (os.environ.get(env_var) or "").strip()
    if override:
        root = Path(override).expanduser()
    else:
        root = platform_family_data_root(product_id)
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError:
        # Sandbox / locked home dirs: fall back to install-tree data
        root = install_root / legacy_relative
        root.mkdir(parents=True, exist_ok=True)
        return root.resolve()
    if migrate:
        migrate_legacy_install_data(
            data_root=root,
            install_root=install_root,
            legacy_relative=legacy_relative,
        )
    return root.resolve()
