# MicroSoftEmailManage Docker Shell

This repository is a slim deployment shell. It does not vendor the application
source. During Docker build it downloads and runs:

```text
https://github.com/MoYangking/MicroSoftEmailManage.git
```

The local files here provide the single-port OpenResty/Supervisor wrapper and
the optional SQLite database sync service.

## Services

- App: `127.0.0.1:19090` inside the container
- Public port: `7860`
- Sync UI: `/sync/`
- SQLite database: `/data/mail.db`
- Exported mail HTML: `/data/html/`

## Build Source

```env
APP_REPO=https://github.com/MoYangking/MicroSoftEmailManage.git
APP_REF=main
```

`APP_REPO` and `APP_REF` are Docker build arguments. Override them if you want
to build from another fork, branch, or tag.

## Runtime Environment

```env
HOST_PORT=7860
ADMIN_PASSWORD=admin123
TZ=Asia/Shanghai

# Optional database sync
GITHUB_REPO=<owner>/<repo>
GITHUB_PAT=<token>
GIT_BRANCH=main
SYNC_TARGETS=data/mail.db data/html/
```

Use a private GitHub repository for sync because `mail.db` can contain mailbox
account data and tokens.

## Run

```bash
docker compose up -d --build
```

Open:

```text
http://localhost:7860/
```

Sync panel:

```text
http://localhost:7860/sync/
```

## Database Sync

The default sync targets are:

```text
data/mail.db
data/html/
```

On startup, the sync daemon pulls the configured sync repository, mirrors those
targets under `/home/user/.sync-backup`, and links `/data/mail.db` plus
`/data/html/` to that synced working tree. The daemon then periodically commits
and pushes changes. Manual sync is available from `/sync/`.
