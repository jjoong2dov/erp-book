#!/usr/bin/env bash
# 19장: 서버에서 manage.py 를 운영 설정(/srv/erp/erp.env)으로 실행한다.
# 사용: sudo -u erp /srv/erp/app/deploy/manage.sh migrate
#       sudo -u erp env ERP_DB_NAME=erp_restored /srv/erp/app/deploy/manage.sh check_stock   (다른 DB 를 점검할 때)
set -euo pipefail
ENV_FILE=${ENV_FILE:-/srv/erp/erp.env}
DB=${ERP_DB_NAME:-}
set -a; . "$ENV_FILE"; set +a
if [ -n "$DB" ]; then export ERP_DB_NAME=$DB; fi      # 앞에서 준 DB 이름이 있으면 그것을 쓴다
cd "$(dirname "$0")/.."
exec /srv/erp/venv/bin/python manage.py "$@"
