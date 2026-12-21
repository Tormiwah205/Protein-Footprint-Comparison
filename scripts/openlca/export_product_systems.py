import os, sys, codecs
from org.openlca.app.db import Database
from org.openlca.core.database import NativeSql

db = Database.get()
tag = db.getName().replace(' ', '_')
outdir = os.path.join(os.path.expanduser('~'), 'lca_export')
if not os.path.exists(outdir):
    os.makedirs(outdir)


def text(v):
    return u'' if v is None else unicode(v).replace(u'\t', u' ').replace(u'\n', u' ')


def write(name, header, rows):
    out = codecs.open(os.path.join(outdir, tag + '_' + name + '.tsv'), 'w', 'utf-8')
    out.write(u'\t'.join(header) + u'\n')
    for r in rows:
        out.write(u'\t'.join([text(x) for x in r]) + u'\n')
    out.close()
    print('%s: %d rows' % (name, len(rows)))


def query(sql, ncols, keep=None):
    rows = []
    def collect(rs):
        r = [rs.getString(i) for i in range(1, ncols + 1)]
        if keep is None or keep(r):
            rows.append(r)
        return True
    NativeSql.on(db).query(sql, collect)
    return rows


write('systems', ['system_id', 'name', 'ref_process', 'ref_exchange', 'target_amount'],
      query("SELECT id, name, f_reference_process, f_reference_exchange, target_amount FROM tbl_product_systems", 5))

members = query("SELECT f_product_system, f_process FROM tbl_product_system_processes", 2)
proc_ids = set(r[1] for r in members)
write('system_processes', ['system_id', 'process_id'], members)

write('links', ['system_id', 'process_id', 'exchange_id', 'provider_id', 'flow_id'],
      query("SELECT f_product_system, f_process, f_exchange, f_provider, f_flow FROM tbl_process_links", 5))

write('exchanges', ['exchange_id', 'process_id', 'flow_id', 'is_input', 'avoided',
                    'amount', 'unit_factor', 'property_factor', 'default_provider'],
      query("""SELECT e.id, e.f_owner, e.f_flow, e.is_input, e.avoided_product,
      e.resulting_amount_value, u.conversion_factor, fpf.conversion_factor, e.f_default_provider
      FROM tbl_exchanges e JOIN tbl_flows f ON e.f_flow = f.id
      LEFT JOIN tbl_units u ON e.f_unit = u.id
      LEFT JOIN tbl_flow_property_factors fpf ON e.f_flow_property_factor = fpf.id
      WHERE f.flow_type <> 'ELEMENTARY_FLOW'""", 9, lambda r: r[1] in proc_ids))

write('system_process_info', ['process_id', 'ref_id', 'name', 'alloc_method', 'qref_exchange'],
      query("SELECT id, ref_id, name, default_allocation_method, f_quantitative_reference FROM tbl_processes",
            5, lambda r: r[0] in proc_ids))

write('allocation', ['process_id', 'type', 'product_flow_id', 'value', 'exchange_id'],
      query("SELECT f_process, allocation_type, f_product, value, f_exchange FROM tbl_allocation_factors",
            5, lambda r: r[0] in proc_ids))

write('tech_flows', ['flow_id', 'ref_id', 'name', 'type', 'ref_unit'],
      query("""SELECT f.id, f.ref_id, f.name, f.flow_type, ru.name
      FROM tbl_flows f
      LEFT JOIN tbl_flow_properties fp ON f.f_reference_flow_property = fp.id
      LEFT JOIN tbl_unit_groups ug ON fp.f_unit_group = ug.id
      LEFT JOIN tbl_units ru ON ug.f_reference_unit = ru.id
      WHERE f.flow_type <> 'ELEMENTARY_FLOW'""", 5))

write('elementary_used', ['ref_id', 'name', 'category', 'times_used'],
      query("""SELECT f.ref_id, f.name, c.name, COUNT(*)
      FROM tbl_exchanges e JOIN tbl_flows f ON e.f_flow = f.id
      LEFT JOIN tbl_categories c ON f.f_category = c.id
      WHERE f.flow_type = 'ELEMENTARY_FLOW'
      GROUP BY f.ref_id, f.name, c.name""", 4))

write('ef31_factors', ['flow_ref_id', 'impact_category', 'method_folder'],
      query("""SELECT f.ref_id, ic.name, c.name
      FROM tbl_impact_factors i
      JOIN tbl_impact_categories ic ON i.f_impact_category = ic.id
      LEFT JOIN tbl_categories c ON ic.f_category = c.id
      JOIN tbl_flows f ON i.f_flow = f.id""", 3, lambda r: r[2] is not None and 'EF 3.1' in r[2]))
