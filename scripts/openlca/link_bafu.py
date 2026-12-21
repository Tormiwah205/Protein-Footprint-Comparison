import os, sys, codecs
from org.openlca.app.db import Database
from org.openlca.core.database import NativeSql, ProcessDao, FlowDao, ImpactCategoryDao
from org.openlca.core.model import ImpactFactor

db = Database.get()
folder = os.path.join(os.path.expanduser('~'), 'lca_export')
log = codecs.open(os.path.join(folder, 'step7_log.txt'), 'w', 'utf-8')
flows = FlowDao(db)
processes = ProcessDao(db)
categories = ImpactCategoryDao(db)


def say(s):
    print(s)
    log.write(unicode(s) + u'\n')
    log.flush()


def read_tsv(name):
    f = codecs.open(os.path.join(folder, name), 'r', 'utf-8')
    header = f.readline().rstrip(u'\r\n').split(u'\t')
    rows = [dict(zip(header, line.rstrip(u'\r\n').split(u'\t'))) for line in f if line.strip()]
    f.close()
    return rows


def query(sql, ncols):
    rows = []
    def collect(rs):
        rows.append([rs.getString(i) for i in range(1, ncols + 1)])
        return True
    NativeSql.on(db).query(sql, collect)
    return rows


def clear_cache():
    try:
        db.clearCache()
    except:
        pass


plan = {}
for m in read_tsv('bafu_mapping.tsv'):
    old = flows.getForRefId(m['agb_flow_ref'])
    new = flows.getForRefId(m['bafu_flow_ref'])
    provider = processes.getForRefId(m['bafu_process_ref'])
    if old is None or new is None or provider is None:
        say('missing: %s' % m['agb_flow'])
        continue
    plan[old.id] = (new.id, provider.id, float(m['factor']), m['agb_type'] != m['bafu_type'])
say('flows to replace: %d' % len(plan))

ids = u','.join([unicode(i) for i in plan.keys()])
owners = [long(r[0]) for r in query(u'SELECT DISTINCT f_owner FROM tbl_exchanges WHERE f_flow IN (%s)' % ids, 1)]
say('processes to update: %d' % len(owners))

replaced = 0
updated = 0
errors = 0
for k, pid in enumerate(owners):
    try:
        p = processes.getForId(pid)
        changed = False
        for e in p.exchanges:
            if e.flow is None or e.flow.id not in plan:
                continue
            new_id, provider_id, factor, flip = plan[e.flow.id]
            new = flows.getForId(new_id)
            unit_factor = e.unit.conversionFactor if e.unit is not None else 1.0
            property_factor = e.flowPropertyFactor.conversionFactor if e.flowPropertyFactor is not None else 1.0
            conv = unit_factor / property_factor * factor
            e.amount = e.amount * conv
            if e.formula is not None and e.formula.strip():
                e.formula = u'(%s)*%r' % (e.formula, conv)
            if e.uncertainty is not None:
                try:
                    e.uncertainty.scale(conv)
                except:
                    e.uncertainty = None
            e.flow = new
            e.flowPropertyFactor = new.getReferenceFactor()
            e.unit = new.getReferenceUnit()
            if flip:
                e.isInput = not e.isInput
            e.defaultProviderId = provider_id
            replaced += 1
            changed = True
        if changed:
            processes.update(p)
            updated += 1
    except:
        errors += 1
        say('error in process %s: %s' % (pid, sys.exc_info()[1]))
    if (k + 1) % 250 == 0:
        clear_cache()
        say('%d / %d processes checked' % (k + 1, len(owners)))
clear_cache()
say('exchanges replaced: %d in %d processes, errors: %d' % (replaced, updated, errors))

bafu = [r for r in read_tsv('bafu_ef31_factor_values_loc.tsv') if not r.get('location')]
bafu_refs = set(r['category_ref'] for r in bafu)
wanted = {}
for r in bafu:
    wanted.setdefault(r['category'], {})[r['flow_ref']] = float(r['value'])

groups = {}
for cid, cref, name, cat_folder in query(u"""SELECT ic.id, ic.ref_id, ic.name, c.name
FROM tbl_impact_categories ic LEFT JOIN tbl_categories c ON ic.f_category = c.id""", 4):
    if cat_folder is not None and u'EF 3.1' in cat_folder:
        groups.setdefault(name, []).append((long(cid), cref))

cache = {}
total = 0
for name, candidates in sorted(groups.items()):
    if len(candidates) > 1:
        say('%d categories named %s' % (len(candidates), name))
    target = [c for c in candidates if c[1] not in bafu_refs] or candidates
    cat = categories.getForId(target[0][0])
    existing = dict((f.flow.refId, f.value) for f in cat.impactFactors if f.flow is not None and f.location is None)
    added = 0
    differing = 0
    for flow_ref, value in wanted.get(name, {}).items():
        if flow_ref in existing:
            old = existing[flow_ref]
            if abs(old - value) > 0.01 * max(abs(old), abs(value), 1e-30):
                differing += 1
            continue
        if flow_ref not in cache:
            cache[flow_ref] = flows.getForRefId(flow_ref)
        flow = cache[flow_ref]
        if flow is None:
            continue
        f = ImpactFactor()
        f.flow = flow
        f.flowPropertyFactor = flow.getReferenceFactor()
        f.unit = flow.getReferenceUnit()
        f.value = value
        cat.impactFactors.add(f)
        added += 1
    if added:
        categories.update(cat)
    total += added
    say('%-45s added %5d, differing shared factors %d' % (name, added, differing))
say('factors added: %d' % total)
log.close()
