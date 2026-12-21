import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
import scipy.sparse.linalg as spl

folder = Path(sys.argv[1])
out = Path(sys.argv[2])


def read(name):
    return pd.read_csv(folder / f"agribalyse_3.2_core_{name}.tsv", sep="\t", quoting=3, dtype=str)


systems = read("systems")
members = read("system_processes")
links = read("links")
exchanges = read("exchanges")
allocation = read("allocation")
flows = read("tech_flows")

exchanges = exchanges.merge(flows[["flow_id", "ref_id", "name", "type", "ref_unit"]], on="flow_id", how="left")
for c in ["amount", "unit_factor", "property_factor"]:
    exchanges[c] = exchanges[c].astype(float)
exchanges["ref_amount"] = exchanges.amount * exchanges.unit_factor / exchanges.property_factor
exchanges["is_input"] = exchanges.is_input == "1"
exchanges["provides"] = ((exchanges.type == "PRODUCT_FLOW") & ~exchanges.is_input) | (
    (exchanges.type == "WASTE_FLOW") & exchanges.is_input)
exchanges["demands"] = ((exchanges.type == "PRODUCT_FLOW") & exchanges.is_input) | (
    (exchanges.type == "WASTE_FLOW") & ~exchanges.is_input)

physical = allocation[allocation.type == "PHYSICAL"]
factors = {(p, f): float(v) for p, f, v in zip(physical.process_id, physical.product_flow_id, physical.value)}
by_process = dict(tuple(exchanges.groupby("process_id")))

rows = []
for _, system in systems.iterrows():
    procs = set(members.loc[members.system_id == system.system_id, "process_id"])
    sl = links[links.system_id == system.system_id]
    linked = {(p, e): (q, f) for p, e, q, f in zip(sl.process_id, sl.exchange_id, sl.provider_id, sl.flow_id)}

    columns = [(p, f) for p in procs if p in by_process
               for f in by_process[p].loc[by_process[p].provides, "flow_id"]]
    index = {c: i for i, c in enumerate(columns)}

    r, c, v, open_inputs = [], [], [], []
    for (p, f), j in index.items():
        ex = by_process[p]
        share = 1.0 if ex.provides.sum() == 1 else factors.get((p, f), 0.0)
        for e in ex.itertuples():
            if e.provides and e.flow_id == f:
                r.append(j); c.append(j); v.append(e.ref_amount)
            elif e.demands:
                provider = linked.get((p, e.exchange_id))
                if provider in index:
                    r.append(index[provider]); c.append(j); v.append(-e.ref_amount * share)
                else:
                    open_inputs.append((j, e.ref_id, e.name, e.ref_unit, e.ref_amount * share))

    A = sp.csc_matrix((v, (r, c)), shape=(len(columns), len(columns)))
    ref_flow = exchanges.loc[exchanges.exchange_id == system.ref_exchange, "flow_id"].iloc[0]
    demand = np.zeros(len(columns))
    demand[index[(system.ref_process, ref_flow)]] = 1.0
    scaling = spl.spsolve(A, demand)
    for j, ref_id, name, unit, amount in open_inputs:
        rows.append((system["name"], ref_id, name, unit, amount * scaling[j]))

result = pd.DataFrame(rows, columns=["product_system", "flow_ref", "flow", "unit", "amount_per_kg"])
result = result.groupby(["product_system", "flow_ref", "flow", "unit"], as_index=False).amount_per_kg.sum()
result.to_csv(out, index=False, float_format="%.6g")
print(result.groupby("product_system").size())
