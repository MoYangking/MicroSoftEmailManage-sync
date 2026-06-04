FROM ubuntu:24.04

ARG APT_MIRROR=http://azure.archive.ubuntu.com/ubuntu
ARG PIP_INDEX_URL=https://pypi.org/simple/
ARG APP_REPO=https://github.com/MoYangking/MicroSoftEmailManage.git
ARG APP_REF=main

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Shanghai

RUN set -eux; \
    mirror="${APT_MIRROR%/}"; \
    if [ -f /etc/apt/sources.list ]; then \
      sed -i "s|http://archive.ubuntu.com/ubuntu|${mirror}|g; s|http://security.ubuntu.com/ubuntu|${mirror}|g" /etc/apt/sources.list; \
    fi; \
    if [ -f /etc/apt/sources.list.d/ubuntu.sources ]; then \
      sed -i "s|http://archive.ubuntu.com/ubuntu|${mirror}|g; s|http://security.ubuntu.com/ubuntu|${mirror}|g" /etc/apt/sources.list.d/ubuntu.sources; \
    fi

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl gnupg lsb-release bash tar gzip \
    git jq rsync openssl procps wget sqlite3 \
    python3 python3-pip python3-venv supervisor \
 && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    mkdir -p --mode=0755 /usr/share/keyrings; \
    curl -fsSL https://openresty.org/package/pubkey.gpg | gpg --dearmor -o /usr/share/keyrings/openresty.gpg; \
    echo "deb [signed-by=/usr/share/keyrings/openresty.gpg] http://openresty.org/package/ubuntu $(lsb_release -sc) main" \
      > /etc/apt/sources.list.d/openresty.list; \
    apt-get update; \
    apt-get install -y --no-install-recommends openresty; \
    rm -rf /var/lib/apt/lists/*

RUN mkdir -p /home/user/logs /data/html /home/user/.sync-backup \
    && chown -R 1000:1000 /home/user /data

ENV HOME=/home/user \
    VIRTUAL_ENV=/home/user/.venv \
    PATH=/home/user/.venv/bin:/home/user/.local/bin:/usr/local/openresty/bin:$PATH

WORKDIR /home/user/app

RUN git clone --depth 1 --branch "${APP_REF}" "${APP_REPO}" /home/user/app && \
    chown -R 1000:1000 /home/user/app

RUN python3 -m venv "$VIRTUAL_ENV" && \
    "$VIRTUAL_ENV/bin/pip" install --no-cache-dir --upgrade pip && \
    "$VIRTUAL_ENV/bin/pip" install --no-cache-dir --index-url "${PIP_INDEX_URL}" -r /home/user/app/requirements.txt httpx

COPY --chown=1000:1000 sync /home/user/sync
COPY --chown=1000:1000 supervisor/supervisord.conf /home/user/supervisord.conf

RUN mkdir -p /home/user/nginx \
      /home/user/nginx/tmp/body \
      /home/user/nginx/tmp/proxy \
      /home/user/nginx/tmp/fastcgi \
      /home/user/nginx/tmp/uwsgi \
      /home/user/nginx/tmp/scgi
COPY --chown=1000:1000 nginx/nginx.conf /home/user/nginx/nginx.conf

RUN mkdir -p /home/user/scripts
COPY --chown=1000:1000 scripts /home/user/scripts
RUN sed -i 's/\r$//' /home/user/scripts/*.sh && chmod +x /home/user/scripts/*.sh

ENV ADMIN_PASSWORD=admin123 \
    APP_PORT=19090 \
    DATABASE_URL=sqlite:////data/mail.db \
    EXPORT_HTML_DIR=/data/html \
    SYNC_TARGETS="data/mail.db data/html/"

EXPOSE 7860

ENTRYPOINT ["/home/user/scripts/container-entrypoint.sh"]
CMD ["supervisord", "-c", "/home/user/supervisord.conf"]
