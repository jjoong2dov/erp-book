#!/usr/bin/env bash
# 19장: DB 와 첨부파일 백업. erp 사용자의 cron 에서 매일 밤: 30 1 * * * /srv/erp/app/deploy/backup.sh >> /srv/erp/backup/backup.log 2>&1
# 접속 정보는 /srv/erp/erp.env(ENV_FILE)에서 읽는다. BACKUP_DIR(기본 /srv/erp/backup), KEEP_DAYS(기본 30)
set -euo pipefail
cd /                             # 어느 폴더에서 불러도(erp 가 못 들어가는 곳이어도) 되게
ENV_FILE=${ENV_FILE:-/srv/erp/erp.env}
if [ -f "$ENV_FILE" ]; then set -a; . "$ENV_FILE"; set +a; fi
export PGPASSWORD=${ERP_DB_PASSWORD:-}     # pg_dump 는 ERP_ 변수를 모른다
BACKUP_DIR=${BACKUP_DIR:-/srv/erp/backup}
MEDIA_DIR=${ERP_MEDIA_ROOT:-/srv/erp/media}
KEEP_DAYS=${KEEP_DAYS:-30}
STAMP=$(date +%Y%m%d-%H%M%S)
umask 077                      # 백업 파일은 실행 사용자만 읽는다
mkdir -p "$BACKUP_DIR" && chmod 700 "$BACKUP_DIR"
pg_dump -h "${ERP_DB_HOST:-localhost}" -p "${ERP_DB_PORT:-5432}" -U "${ERP_DB_USER:-erp}" \
        -Fc -f "$BACKUP_DIR/db-$STAMP.dump" "${ERP_DB_NAME:-erp}"
if [ -d "$MEDIA_DIR" ]; then
  tar -C "$(dirname "$MEDIA_DIR")" -czf "$BACKUP_DIR/media-$STAMP.tar.gz" "$(basename "$MEDIA_DIR")"
fi
# 백업이 실제로 읽히는지 목록을 떠 본다(깨진 파일이면 여기서 실패)
pg_restore -l "$BACKUP_DIR/db-$STAMP.dump" > /dev/null
find "$BACKUP_DIR" -name 'db-*.dump' -mtime +"$KEEP_DAYS" -delete
find "$BACKUP_DIR" -name 'media-*.tar.gz' -mtime +"$KEEP_DAYS" -delete
echo "백업 완료: $BACKUP_DIR/db-$STAMP.dump"
