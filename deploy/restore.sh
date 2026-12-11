#!/usr/bin/env bash
# 19장: 백업에서 새 DB 로 복구. 사용: restore.sh db-YYYYmmdd-HHMMSS.dump 새DB이름
# 운영 DB 를 바로 덮어쓰지 않는다. 새 DB 에 되살려 확인한 뒤 설정을 바꾼다.
set -euo pipefail
DUMP=$1; NEWDB=$2
H=${ERP_DB_HOST:-localhost}; P=${ERP_DB_PORT:-5432}; U=${ERP_DB_USER:-erp}
createdb -h "$H" -p "$P" -U "$U" "$NEWDB"
pg_restore -h "$H" -p "$P" -U "$U" -d "$NEWDB" --no-owner "$DUMP"
echo "복구 완료: $NEWDB  → 이어서 ERP_DB_NAME=$NEWDB python manage.py check_stock && ... check_audit 로 점검"
echo "첨부파일은 media-*.tar.gz 를 ERP_MEDIA_ROOT 의 부모 폴더에서 tar -xzf 로 푼다"
