import os, codecs
from org.openlca.app.db import Database
from org.openlca.core.database import NativeSql

db = Database.get()
home = os.path.expanduser('~')
tag = db.getName().replace(' ', '_')


def clean(v):
    return u'' if v is None else v.replace('\t', ' ').replace('\n', ' ')


def write(fname, header, rows):
    path = os.path.join(home, fname)
    out = codecs.open(path, 'w', 'utf-8')
    out.write(u'\t'.join(header) + u'\n')
    for r in rows:
        out.write(u'\t'.join([clean(x) for x in r]) + u'\n')
    out.close()
    print('%d rows -> %s' % (len(rows), path))


flows = {}

def collect(rs):
    d = flows.setdefault(rs.getString(1), {'name': rs.getString(2), 'type': rs.getString(3),
                                           'cat': rs.getString(6), 'units': set(), 'in': 0, 'out': 0})
    if rs.getInt(4) == 1:
        d['in'] += rs.getInt(7)
    else:
        d['out'] += rs.getInt(7)
    if rs.getString(5):
        d['units'].add(rs.getString(5))
    return True

NativeSql.on(db).query("""SELECT f.ref_id, f.name, f.flow_type, e.is_input, u.name, c.name, COUNT(*)
FROM tbl_exchanges e
JOIN tbl_flows f ON e.f_flow = f.id
LEFT JOIN tbl_units u ON e.f_unit = u.id
LEFT JOIN tbl_categories c ON f.f_category = c.id
WHERE f.flow_type <> 'ELEMENTARY_FLOW'
GROUP BY f.ref_id, f.name, f.flow_type, e.is_input, u.name, c.name""", collect)

open_rows = []
for fid, d in flows.items():
    open_product = d['type'] == 'PRODUCT_FLOW' and d['in'] > 0 and d['out'] == 0
    open_waste = d['type'] == 'WASTE_FLOW' and d['out'] > 0 and d['in'] == 0
    if open_product or open_waste:
        uses = d['in'] if open_product else d['out']
        open_rows.append([fid, d['name'], d['type'], u'|'.join(d['units']), d['cat'], unicode(uses)])
open_rows.sort(key=lambda r: -int(r[5]))
write(tag + '_open_flows.tsv', ['flow_id', 'flow_name', 'flow_type', 'unit', 'category', 'times_used'], open_rows)

procs = []

def collect_process(rs):
    procs.append([rs.getString(i) for i in range(1, 8)])
    return True

NativeSql.on(db).query("""SELECT p.ref_id, p.name, f.ref_id, f.name, u.name, l.code, c.name
FROM tbl_processes p
JOIN tbl_exchanges e ON e.id = p.f_quantitative_reference
JOIN tbl_flows f ON e.f_flow = f.id
LEFT JOIN tbl_units u ON e.f_unit = u.id
LEFT JOIN tbl_locations l ON p.f_location = l.id
LEFT JOIN tbl_categories c ON p.f_category = c.id""", collect_process)
write(tag + '_processes.tsv', ['process_id', 'process_name', 'ref_flow_id', 'ref_flow_name', 'unit', 'location', 'category'], procs)
