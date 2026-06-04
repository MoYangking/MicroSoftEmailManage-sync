# MicroSoftEmailManage Docker Shell

This repository is only the deployment wrapper. The app source is downloaded at
Docker build time from `APP_REPO` and `APP_REF`.

Defaults:

```env
APP_REPO=https://github.com/MoYangking/MicroSoftEmailManage.git
APP_REF=main
```

Run:

```bash
docker compose up -d --build
```

Open `http://localhost:7860/`.

The SQLite database lives at `/data/mail.db`. Optional GitHub sync tracks
`data/mail.db` and `data/html/`.
