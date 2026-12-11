"""17장: 감사 기록은 쌓기만 한다. 고치거나 지우면 DB 가 거부한다."""
from django.db import migrations

SQL = """
CREATE FUNCTION erp_audit_append_only() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION '감사 기록은 고치거나 지울 수 없습니다 (%)', TG_OP;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tg_audit_append_only
    BEFORE UPDATE OR DELETE ON common_auditlog
    FOR EACH ROW EXECUTE FUNCTION erp_audit_append_only();
"""

REVERSE = """
DROP TRIGGER IF EXISTS tg_audit_append_only ON common_auditlog;
DROP FUNCTION IF EXISTS erp_audit_append_only();
"""


class Migration(migrations.Migration):
    dependencies = [('common', '0001_initial')]
    operations = [migrations.RunSQL(SQL, REVERSE)]
