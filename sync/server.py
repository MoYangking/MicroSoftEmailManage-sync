from __future__ import annotations

import os
from typing import Any

from sync.core import git_ops
from sync.core.blacklist import ensure_git_info_exclude
from sync.core.config import load_settings, save_file_overrides
from sync.core.linker import migrate_and_link, precreate_dirlike, track_empty_dirs
from sync.utils.logging import err


def _remote_url(pat: str, repo: str) -> str:
    return f"https://x-access-token:{pat}@github.com/{repo}.git"


def _sync_to_github(daemon, commit_message: str) -> bool:
    st = load_settings()
    if daemon is not None:
        daemon.pull_commit_push(commit_message=commit_message)
        return True

    git_ops.run(["git", "pull", "--rebase", "origin", st.branch], cwd=st.hist_dir, check=False)
    changed = git_ops.add_all_and_commit_if_needed(st.hist_dir, commit_message)
    if changed:
        git_ops.push(st.hist_dir, st.branch)
    return changed


def create_app(daemon=None):
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    from fastapi.staticfiles import StaticFiles

    app = FastAPI(title="Database Sync Manager", version="1.0.0")

    @app.get("/sync/api/status")
    def api_status() -> dict[str, Any]:
        st = load_settings()
        have_git = os.path.isdir(os.path.join(st.hist_dir, ".git"))

        try:
            dirty = bool(git_ops.run(["git", "status", "--porcelain"], cwd=st.hist_dir, check=False).stdout.strip())
        except Exception:
            dirty = False

        try:
            head = git_ops.run(["git", "rev-parse", "HEAD"], cwd=st.hist_dir, check=False).stdout.strip()
        except Exception:
            head = ""

        try:
            remote_head = git_ops.run(
                ["git", "rev-parse", f"origin/{st.branch}"], cwd=st.hist_dir, check=False
            ).stdout.strip()
        except Exception:
            remote_head = ""

        return {
            "base": st.base,
            "hist_dir": st.hist_dir,
            "branch": st.branch,
            "repo": st.github_repo,
            "targets": st.targets,
            "excludes": st.excludes,
            "ready": os.path.exists(st.sync_complete_file),
            "git_initialized": have_git,
            "dirty": dirty,
            "head": head,
            "remote_head": remote_head,
        }

    @app.post("/sync/api/init")
    def api_init():
        st = load_settings()
        try:
            git_ops.ensure_repo(st.hist_dir, st.branch)
            ensure_git_info_exclude(st.hist_dir, st.excludes)
            git_ops.set_remote(st.hist_dir, _remote_url(st.github_pat, st.github_repo))
            if git_ops.remote_is_empty(st.hist_dir):
                git_ops.initial_commit_if_needed(st.hist_dir)
                git_ops.push(st.hist_dir, st.branch)
            else:
                git_ops.fetch_and_checkout(st.hist_dir, st.branch)
            precreate_dirlike(st.hist_dir, st.targets)
            migrate_and_link(st.base, st.hist_dir, st.targets)
            track_empty_dirs(st.hist_dir, st.targets, st.excludes)
            changed = git_ops.add_all_and_commit_if_needed(st.hist_dir, "chore(sync): initialize data links")
            if changed:
                git_ops.push(st.hist_dir, st.branch)
            return {"ok": True, "changed": changed}
        except Exception as e:
            err(str(e))
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.post("/sync/api/sync-now")
    def api_sync_now():
        try:
            changed = _sync_to_github(daemon, "chore(sync): sync mail database")
            return {"ok": True, "changed": changed}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.post("/sync/api/pull")
    def api_pull():
        try:
            st = load_settings()
            git_ops.run(["git", "pull", "--rebase", "origin", st.branch], cwd=st.hist_dir, check=False)
            return {"ok": True}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.post("/sync/api/push")
    def api_push():
        try:
            st = load_settings()
            git_ops.run(["git", "push", "origin", st.branch], cwd=st.hist_dir, check=False)
            return {"ok": True}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.post("/sync/api/relink")
    def api_relink():
        try:
            st = load_settings()
            precreate_dirlike(st.hist_dir, st.targets)
            migrate_and_link(st.base, st.hist_dir, st.targets)
            track_empty_dirs(st.hist_dir, st.targets, st.excludes)
            changed = git_ops.add_all_and_commit_if_needed(st.hist_dir, "chore(sync): refresh data links")
            if changed:
                git_ops.push(st.hist_dir, st.branch)
            return {"ok": True, "changed": changed}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.post("/sync/api/track-empty")
    def api_track_empty():
        try:
            st = load_settings()
            written = track_empty_dirs(st.hist_dir, st.targets, st.excludes)
            changed = git_ops.add_all_and_commit_if_needed(st.hist_dir, f"chore(sync): track empty dirs ({written})")
            if changed:
                git_ops.push(st.hist_dir, st.branch)
            return {"ok": True, "written": written, "changed": changed}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.get("/sync/api/targets")
    def api_get_targets():
        st = load_settings()
        return {"targets": st.targets}

    @app.post("/sync/api/targets")
    def api_set_targets(payload: dict[str, Any]):
        try:
            st = load_settings()
            data = {"targets": payload.get("targets", st.targets), "excludes": st.excludes}
            save_file_overrides(st.hist_dir, data)
            return {"ok": True}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.get("/sync/api/excludes")
    def api_get_excludes():
        st = load_settings()
        return {"excludes": st.excludes}

    @app.post("/sync/api/excludes")
    def api_set_excludes(payload: dict[str, Any]):
        try:
            st = load_settings()
            data = {"targets": st.targets, "excludes": payload.get("excludes", st.excludes)}
            save_file_overrides(st.hist_dir, data)
            ensure_git_info_exclude(st.hist_dir, data["excludes"])
            return {"ok": True}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.get("/sync/api/logs")
    def api_logs(n: int = 20):
        st = load_settings()
        try:
            res = git_ops.run(
                ["git", "log", f"-n{n}", "--pretty=format:%h|%s|%cr|%an"],
                cwd=st.hist_dir,
                check=False,
            )
            if res.returncode != 0:
                return {"ok": False, "error": res.stderr}

            logs = []
            for line in res.stdout.strip().splitlines():
                parts = line.split("|")
                if len(parts) >= 4:
                    logs.append({"hash": parts[0], "message": parts[1], "date": parts[2], "author": parts[3]})
            return {"ok": True, "logs": logs}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.get("/sync/api/files")
    def api_files(limit: int = 100):
        st = load_settings()
        try:
            res = git_ops.run(["git", "ls-files"], cwd=st.hist_dir, check=False)
            if res.returncode != 0:
                return {"ok": False, "error": res.stderr}
            all_files = res.stdout.strip().splitlines()
            return {"ok": True, "files": all_files[:limit], "total": len(all_files), "limit": limit}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.get("/sync/api/lfs/status")
    def api_lfs_status():
        st = load_settings()
        return {
            "enabled": st.lfs_enabled,
            "threshold": st.lfs_threshold,
            "release_tag": st.lfs_release_tag,
            "max_versions": st.lfs_max_versions,
            "max_workers": st.lfs_max_workers,
        }

    @app.post("/sync/api/lfs/scan")
    def api_lfs_scan():
        try:
            if daemon is None or not daemon._lfs_api or not daemon._lfs_manifest:
                return JSONResponse({"ok": False, "error": "LFS is not available"}, status_code=400)
            from sync.core.lfs_ops import scan_large_files

            st = load_settings()
            large_files = scan_large_files(st.hist_dir, st.lfs_threshold, st.excludes)
            files = [os.path.relpath(f, st.hist_dir) for f in large_files]
            return {"ok": True, "files": files, "count": len(files), "threshold_mb": st.lfs_threshold / 1048576}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.post("/sync/api/lfs/upload")
    def api_lfs_upload():
        try:
            if daemon is None or not daemon._lfs_api or not daemon._lfs_manifest:
                return JSONResponse({"ok": False, "error": "LFS is not available"}, status_code=400)
            daemon.process_large_files()
            return {"ok": True}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.post("/sync/api/lfs/restore")
    def api_lfs_restore():
        try:
            if daemon is None or not daemon._lfs_api or not daemon._lfs_manifest:
                return JSONResponse({"ok": False, "error": "LFS is not available"}, status_code=400)
            daemon.restore_lfs_files()
            return {"ok": True}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    @app.get("/sync/api/lfs/list")
    def api_lfs_list():
        try:
            if daemon is None or not daemon._lfs_manifest:
                return JSONResponse({"ok": False, "error": "LFS is not available"}, status_code=400)
            files = []
            for file_path in daemon._lfs_manifest.list_all_files():
                record = daemon._lfs_manifest.get_file_record(file_path)
                current = daemon._lfs_manifest.get_current_version(file_path) if record else None
                if record and current:
                    files.append(
                        {
                            "path": file_path,
                            "current_hash": record.current_hash[:16] + "...",
                            "size": current.size,
                            "version_count": len(record.versions),
                            "asset_name": current.asset_name,
                        }
                    )
            return {"ok": True, "files": files, "count": len(files)}
        except Exception as e:
            return JSONResponse({"ok": False, "error": str(e)}, status_code=500)

    web_dir = os.path.join(os.path.dirname(__file__), "web")
    if os.path.isdir(web_dir):
        app.mount("/sync", StaticFiles(directory=web_dir, html=True), name="web")

    return app


def serve(daemon=None) -> int:
    try:
        import uvicorn  # type: ignore
    except Exception:
        err("fastapi and uvicorn are required")
        return 1

    app = create_app(daemon=daemon)
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("SYNC_PORT", "5321")))
    return 0
