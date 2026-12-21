import os, codecs
from org.openlca.app.db import Database
from org.openlca.core.database import NativeSql, ProcessDao, FlowDao

AGB_SOY_NO_DEFORESTATION = '5e96f7a7-372d-3a98-b8f3-a189bb27b580'
BAFU_SOY_BR = '5aa7f69f-bd10-3189-964f-9e03b3ac6d71'
BAFU_SOY_US = 'e58d7440-1f2e-33cf-8a3a-6e9f2d7a3464'
BAFU_SOY_US_PROCESS = 'fb30ad5a-0529-38e7-865a-efb34a8b0916'

db = Database.get()
path = os.path.join(os.path.expanduser('~'), 'lca_export', 'soy_nodefor_exchanges.tsv')

if db.getName() == 'agribalyse 3.2 core':
    rows = []
    def collect(rs):
        rows.append((rs.getString(1), rs.getString(2)))
        return True
    NativeSql.on(db).query("""SELECT p.ref_id, e.internal_id FROM tbl_exchanges e
    JOIN tbl_flows f ON e.f_flow = f.id JOIN tbl_processes p ON e.f_owner = p.id
    WHERE f.ref_id = '%s'""" % AGB_SOY_NO_DEFORESTATION, collect)
    out = codecs.open(path, 'w', 'utf-8')
    for process_ref, internal_id in rows:
        out.write(u'%s\t%s\n' % (process_ref, internal_id))
    out.close()
    print('listed %d exchanges' % len(rows))
else:
    processes = ProcessDao(db)
    us_soy = FlowDao(db).getForRefId(BAFU_SOY_US)
    us_provider = processes.getForRefId(BAFU_SOY_US_PROCESS)
    relinked = 0
    for line in codecs.open(path, 'r', 'utf-8'):
        process_ref, internal_id = line.strip().split(u'\t')
        p = processes.getForRefId(process_ref)
        if p is None:
            continue
        changed = False
        for e in p.exchanges:
            if e.internalId == int(internal_id) and e.flow is not None and e.flow.refId == BAFU_SOY_BR:
                e.flow = us_soy
                e.flowPropertyFactor = us_soy.getReferenceFactor()
                e.unit = us_soy.getReferenceUnit()
                e.defaultProviderId = us_provider.id
                changed = True
                relinked += 1
        if changed:
            processes.update(p)
    print('relinked %d exchanges' % relinked)
