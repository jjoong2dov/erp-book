#!/usr/bin/env python3
"""실제 DB 에서 영역별 ERD(SVG)를 그린다. 사용: erd.py --db yeje --out erd
표마다 컬럼(PK·FK 표시), 같은 영역 안의 FK 는 선, 다른 영역 FK 는 컬럼 옆에 '→표 이름'."""
import argparse
import html
import os
import subprocess

AREAS = {
    'accounts': ('사용자·권한', ['accounts_department', 'accounts_user', 'accounts_datascope']),
    'masters': ('기준 정보', ['masters_partner', 'masters_itemcategory', 'masters_item',
                            'masters_partnerprice', 'masters_warehouse']),
    'inventory': ('재고', ['inventory_stockbalance', 'inventory_stockledger', 'inventory_stockopening',
                          'inventory_stockadjustment', 'inventory_adjustmentline',
                          'inventory_stockcount', 'inventory_stockcountline']),
    'returns': ('반품', ['inventory_returndoc', 'inventory_returnline', 'sales_shipmentline',
                        'purchase_receiptline']),
    'purchase': ('구매', ['purchase_purchaseorder', 'purchase_purchaseorderline', 'purchase_receipt',
                         'purchase_receiptline']),
    'sales': ('판매', ['sales_salesorder', 'sales_salesorderline', 'sales_shipment', 'sales_shipmentline']),
    'approval': ('결재', ['approval_approvaldoc', 'approval_approvalline', 'approval_approvalhistory',
                         'approval_attachment', 'purchase_purchaseorder']),
    'finance': ('재무', ['finance_tradevoucher', 'finance_paymentallocation', 'finance_payment',
                      'finance_partneropeningbalance', 'finance_periodclose']),
    'common': ('공통', ['common_commoncodegroup', 'common_commoncode', 'common_docsequence',
                       'common_requestkey', 'common_auditlog']),
}
SKIP_COLS = {'created_at', 'updated_at', 'created_by_id', 'updated_by_id'}


def q(a, sql):
    out = subprocess.run(['psql', '-h', 'localhost', '-p', str(a.port), '-U', a.user, '-d', a.db,
                          '-AtF', '\t', '-c', sql], capture_output=True, text=True, check=True).stdout
    return [l.split('\t') for l in out.splitlines() if l]


def short(t):
    return t.split('_', 1)[1]


def draw(a, key, title, tables):
    cols, fks = {}, {}
    for t in tables:
        cols[t] = q(a, f"select a.attname, format_type(a.atttypid,a.atttypmod), a.attnotnull from pg_attribute a "
                       f"where a.attrelid='{t}'::regclass and a.attnum>0 and not a.attisdropped order by a.attnum")
        for col, ref in q(a, f"select a.attname, c.confrelid::regclass from pg_constraint c join pg_attribute a "
                             f"on a.attrelid=c.conrelid and a.attnum=c.conkey[1] where c.contype='f' "
                             f"and c.conrelid='{t}'::regclass"):
            fks[(t, col)] = ref
    W, LH, PAD, GAPX, GAPY = 300, 18, 8, 70, 50
    per_row = 3 if len(tables) > 4 else 2
    boxes, x, y, rowh = {}, 60, 50, 0
    for i, t in enumerate(tables):
        shown = [c for c in cols[t] if c[0] not in SKIP_COLS]
        h = 28 + LH * len(shown) + PAD
        if i and i % per_row == 0:
            x, y, rowh = 60, y + rowh + GAPY, 0
        boxes[t] = (x, y, h, shown)
        x += W + GAPX
        rowh = max(rowh, h)
    width = 60 + per_row * (W + GAPX)
    height = y + rowh + 40
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
         f'font-family="Noto Sans CJK KR, sans-serif" font-size="12">',
         '<defs><marker id="ar" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto">'
         '<path d="M0,0 L9,3 L0,6 z" fill="#555"/></marker></defs>',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<text x="20" y="28" font-size="18" font-weight="bold">{html.escape(title)} 영역 ERD</text>']
    lines = []
    for t, (bx, by, h, shown) in boxes.items():
        s.append(f'<rect x="{bx}" y="{by}" width="{W}" height="{h}" rx="6" fill="#f7f9fc" stroke="#345"/>')
        s.append(f'<rect x="{bx}" y="{by}" width="{W}" height="24" rx="6" fill="#345"/>')
        s.append(f'<text x="{bx + 8}" y="{by + 17}" fill="white" font-weight="bold">{short(t)}</text>')
        for j, (c, typ, nn) in enumerate(shown):
            cy = by + 24 + LH * (j + 1) - 4
            mark = 'PK ' if c == 'id' else ('FK ' if (t, c) in fks else '')
            ref = fks.get((t, c))
            extra = ''
            if ref and ref in boxes and ref != t:
                rx, ry, rh, _ = boxes[ref]
                lines.append((bx, cy - 4, rx, ry, rh, by))
            elif ref and ref != t:
                extra = f' → {short(ref)}'
            weight = ' font-weight="bold"' if mark else ''
            s.append(f'<text x="{bx + 8}" y="{cy}"{weight}>{mark}{html.escape(c)}{"" if nn == "t" else " ?"}</text>')
            s.append(f'<text x="{bx + W - 8}" y="{cy}" text-anchor="end" fill="#666">'
                     f'{html.escape(typ.replace("character varying", "varchar").replace("timestamp with time zone", "timestamptz"))}'
                     f'{html.escape(extra)}</text>')
    for (x1, y1, rx, ry, rh, by0) in lines:
        # 화살표는 상대 표의 제목 줄 옆면으로. 같은 열이면 왼쪽 바깥으로 돌아간다.
        ty = ry + 12
        if ry == by0 and abs(rx - x1) > W + GAPX:
            # 같은 줄에서 사이에 다른 표가 있으면 위쪽으로 넘어간다
            top = by0 - 14
            sx = x1 if rx < x1 else x1 + W
            ex = rx + W if rx < x1 else rx
            o = -12 if rx < x1 else 12
            d = f'M{sx},{y1} L{sx + o},{y1} L{sx + o},{top} L{ex - o},{top} L{ex - o},{ty} L{ex},{ty}'
        elif rx == x1:
            sx, tx, bend = x1, rx, -45
            d = f'M{sx},{y1} C{sx + bend},{y1} {tx + bend},{ty} {tx},{ty}'
        elif rx > x1:
            sx, tx = x1 + W, rx
            d = f'M{sx},{y1} C{(sx + tx) / 2},{y1} {(sx + tx) / 2},{ty} {tx},{ty}'
        else:
            sx, tx = x1, rx + W
            d = f'M{sx},{y1} C{(sx + tx) / 2},{y1} {(sx + tx) / 2},{ty} {tx},{ty}'
        s.append(f'<path d="{d}" fill="none" stroke="#555" stroke-width="1.2" marker-end="url(#ar)"/>')
    s.append(f'<text x="20" y="{height - 12}" fill="#666">PK 기본 키 · FK 외래 키(화살표가 가리키는 표) · ? NULL 허용 · '
             f'created/updated 공통 4컬럼 생략</text>')
    s.append('</svg>')
    return '\n'.join(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', default='5432')
    ap.add_argument('--user', default='erpbook')
    ap.add_argument('--db', default='yeje')
    ap.add_argument('--out', default='erd')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for key, (title, tables) in AREAS.items():
        with open(os.path.join(a.out, f'erd_{key}.svg'), 'w', encoding='utf-8') as f:
            f.write(draw(a, key, title, tables))
    print('ok', len(AREAS))


if __name__ == '__main__':
    main()
