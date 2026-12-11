#!/usr/bin/env bash
# 19장: DB 와 첨부파일 백업. cron 에서 매일 밤: 30 1 * * * /srv/erp/app/deploy/backup.sh
# 환경변수: ERP_DB_NAME ERP_DB_USER ERP_DB_HOST ERP_DB_PORT, BACKUP_DIR(기본 /srv/erp/backup), MEDIA_DIR, KEEP_DAYS
set -euo pipefail
BACKUP_DIR=${BACKUP_DIR:-/srv/erp/backup}
MEDIA_DIR=${MEDIA_DIR:-/srv/erp/media}
KEEP_DAYS=${KEEP_DAYS:-30}
STAMP=$(date +%Y%m%d-%H%M%S)
umask 077                      # 백업 파일은 실행 사용자만 읽는다
mkdir -p "$BACKUP_DIR" && chmod 700 "$BACKUP_DIR"
pg_dump -h "${ERP_DB_HOST:-localhost}" -p "${ERP_DB_PORT:-5432}" -U "${ERP_DB_USER:-erp}" \
        -Fc -f "$BACKUP_DIR/db-$STAMP.dump" "${ERP_DB_NAME:-yeje}"
if [ -d "$MEDIA_DIR" ]; then
  tar -C "$(dirname "$MEDIA_DIR")" -czf "$BACKUP_DIR/media-$STAMP.tar.gz" "$(basename "$MEDIA_DIR")"
fi
# 백업이 실제로 읽히는지 목록을 떠 본다(깨진 파일이면 여기서 실패)
pg_restore -l "$BACKUP_DIR/db-$STAMP.dump" > /dev/null
find "$BACKUP_DIR" -name 'db-*.dump' -mtime +"$KEEP_DAYS" -delete
find "$BACKUP_DIR" -name 'media-*.tar.gz' -mtime +"$KEEP_DAYS" -delete
echo "백업 완료: $BACKUP_DIR/db-$STAMP.dump"
