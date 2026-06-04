from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any


DEFAULT_BASE = os.environ.get("BASE", "/")
DEFAULT_HIST_DIR = os.environ.get("HIST_DIR", "/home/user/.sync-backup")
DEFAULT_BRANCH = os.environ.get("GIT_BRANCH", "main")
DEFAULT_SYNC_TARGETS = ["data/mail.db", "data/html/"]

DEFAULT_TARGETS = (
    os.environ.get("SYNC_TARGETS", " ".join(DEFAULT_SYNC_TARGETS)).strip().split()
)

DEFAULT_EXCLUDES = os.environ.get("EXCLUDE_PATHS", "").strip().split()

SYSTEM_EXCLUDES = [
    ".sync-complete",
    ".sync-progress.json",
    ".sync.ready",
]

DEFAULT_LFS_ENABLED = os.environ.get("LFS_ENABLED", "true").lower() == "true"
DEFAULT_LFS_THRESHOLD = int(os.environ.get("LFS_THRESHOLD", str(60 * 1024 * 1024)))
DEFAULT_LFS_RELEASE_TAG = os.environ.get("LFS_RELEASE_TAG", "large-files-v1")
DEFAULT_LFS_MAX_VERSIONS = int(os.environ.get("LFS_MAX_VERSIONS", "3"))
DEFAULT_LFS_MAX_WORKERS = int(os.environ.get("LFS_MAX_WORKERS", "3"))


@dataclass
class Settings:
    base: str
    hist_dir: str
    branch: str
    github_pat: str
    github_repo: str
    targets: list[str]
    excludes: list[str]
    ready_file: str
    lfs_enabled: bool
    lfs_threshold: int
    lfs_release_tag: str
    lfs_max_versions: int
    lfs_max_workers: int
    sync_complete_file: str
    sync_progress_file: str


def _load_file_overrides(hist_dir: str) -> dict[str, Any]:
    cfg_path = os.path.join(hist_dir, "sync-config.json")
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            obj = json.load(f)
            if isinstance(obj, dict):
                return obj
    except FileNotFoundError:
        pass
    except Exception:
        pass
    return {}


def save_file_overrides(hist_dir: str, data: dict[str, Any]) -> None:
    os.makedirs(hist_dir, exist_ok=True)
    cfg_path = os.path.join(hist_dir, "sync-config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_settings() -> Settings:
    base = DEFAULT_BASE.rstrip("/") or "/"
    hist_dir = os.path.abspath(DEFAULT_HIST_DIR)
    branch = DEFAULT_BRANCH

    github_pat = os.environ.get("GITHUB_PAT", "")
    github_repo = os.environ.get("GITHUB_REPO", "")

    targets = list(DEFAULT_TARGETS)
    excludes = list(DEFAULT_EXCLUDES)

    overrides = _load_file_overrides(hist_dir)
    if isinstance(overrides.get("targets"), list) and overrides["targets"]:
        targets = [str(x).lstrip("/") for x in overrides["targets"] if str(x).strip()]
    if isinstance(overrides.get("excludes"), list):
        ex = [str(x).strip("/") for x in overrides["excludes"] if str(x).strip()]
        if ex:
            excludes = ex

    for sys_ex in SYSTEM_EXCLUDES:
        if sys_ex not in excludes:
            excludes.append(sys_ex)

    ready_file = os.environ.get("SYNC_READY_FILE", os.path.join(hist_dir, ".sync.ready"))

    return Settings(
        base=base,
        hist_dir=hist_dir,
        branch=branch,
        github_pat=github_pat,
        github_repo=github_repo,
        targets=targets,
        excludes=excludes,
        ready_file=ready_file,
        lfs_enabled=DEFAULT_LFS_ENABLED,
        lfs_threshold=DEFAULT_LFS_THRESHOLD,
        lfs_release_tag=DEFAULT_LFS_RELEASE_TAG,
        lfs_max_versions=DEFAULT_LFS_MAX_VERSIONS,
        lfs_max_workers=DEFAULT_LFS_MAX_WORKERS,
        sync_complete_file=os.path.join(hist_dir, ".sync-complete"),
        sync_progress_file=os.path.join(hist_dir, ".sync-progress.json"),
    )


def to_abs_under_base(base: str, rel: str) -> str:
    if rel.startswith("/"):
        return rel
    if base == "/":
        return "/" + rel
    return os.path.normpath(os.path.join(base, rel))


def to_under_hist(hist: str, rel: str) -> str:
    rel = rel.lstrip("/")
    return os.path.normpath(os.path.join(hist, rel))
