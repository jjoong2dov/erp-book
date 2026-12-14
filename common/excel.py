"""16장: 엑셀 내려받기 공통."""
import io

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font


def xlsx_response(filename, headers, rows):
    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in rows:
        ws.append(list(r))
        for c in ws[ws.max_row]:
            # 사용자가 넣은 이름이 '=' 로 시작해도 수식이 아니라 글자로 저장한다
            if isinstance(c.value, str) and c.value.startswith('='):
                c.data_type = 's'
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(10, max(len(str(c.value or '')) for c in col) + 2)
    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(buf.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = f"attachment; filename*=UTF-8''{filename}"
    return resp
