import os, codecs
from org.openlca.app.db import Database
from org.openlca.core.database import NativeSql

db = Database.get()
path = os.path.join(os.path.expanduser('~'), 'lca_export', 'bafu_ef31_factor_values_loc.tsv')
rows = []

def collect(rs):
    rows.append([rs.getString(i) for i in range(1, 9)])
    return True

NativeSql.on(db).query("""SELECT f.ref_id, ic.ref_id, ic.name, c.name, i.value,
u.conversion_factor, fpf.conversion_factor, l.code
FROM tbl_impact_factors i
JOIN tbl_impact_categories ic ON i.f_impact_category = ic.id
LEFT JOIN tbl_categories c ON ic.f_category = c.id
JOIN tbl_flows f ON i.f_flow = f.id
LEFT JOIN tbl_units u ON i.f_unit = u.id
LEFT JOIN tbl_flow_property_factors fpf ON i.f_flow_property_factor = fpf.id
LEFT JOIN tbl_locations l ON i.f_location = l.id""", collect)

rows = [r for r in rows if r[3] is not None and 'EF 3.1' in r[3]]
out = codecs.open(path, 'w', 'utf-8')
out.write(u'flow_ref\tcategory_ref\tcategory\tfolder\tvalue\tunit_factor\tproperty_factor\tlocation\n')
for r in rows:
    out.write(u'\t'.join([u'' if x is None else unicode(x) for x in r]) + u'\n')
out.close()
print('%d factors, %d without location' % (len(rows), len([r for r in rows if r[7] is None])))
