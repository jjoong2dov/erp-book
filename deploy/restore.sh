#!/usr/bin/env bash
# 19장: 백업을 새 DB 에 되살린다. 운영 DB 를 바로 덮어쓰지 않는다.
# 먼저 빈 DB 를 만든다(erp 사용자는 DB 를 만들 권한이 없다):
#   sudo -u postgres createdb --owner=erp erp_restored
# 사용: sudo -u erp /srv/erp/app/deploy/restore.sh /srv/erp/backup/db-YYYYmmdd-HHMMSS.dump erp_restored
set -euo pipefail
DUMP=$1; NEWDB=$2
ENV_FILE=${ENV_FILE:-/srv/erp/erp.env}
if [ -f "$ENV_FILE" ]; then set -a; . "$ENV_FILE"; set +a; fi
export PGPASSWORD=${ERP_DB_PASSWORD:-}
pg_restore -h "${ERP_DB_HOST:-localhost}" -p "${ERP_DB_PORT:-5432}" -U "${ERP_DB_USER:-erp}" \
           -d "$NEWDB" --no-owner --exit-on-error "$DUMP"
echo "복구 완료: $NEWDB"
echo "점검: sudo -u erp env ERP_DB_NAME=$NEWDB $(dirname "$0")/manage.sh check_stock   (check_audit 도)"
echo "첨부파일: media-*.tar.gz 를 ERP_MEDIA_ROOT 의 부모 폴더에서 tar -xzf 로 푼다"
