from pathlib import Path

import openpyxl
import pandas as pd

root = Path(__file__).resolve().parents[2]
products = pd.read_csv(root / "inputs" / "products.csv").set_index("product")

exports = {
    "beef": "Meat_without_bone__beef__for_direct_consumption__FR__U___FR.xlsx",
    "pork": "Meat_without_bone__pork__FR__U___FR.xlsx",
    "chicken": "Meat_without_bone__chicken__for_direct_consumption__FR__U___FR.xlsx",
    "egg": "Chicken_egg__raw__without_shell__at_plant__FR__U___FR.xlsx",
    "milk": "Milk__whole__pasteurised__at_plant__FR__U___FR.xlsx",
    "pea": "Winter_pea__conventional__15__moisture__at_farm_gate__FR__U___FR.xlsx",
}

rows = []
for product in products.index:
    wb = openpyxl.load_workbook(root / "results" / "openlca_exports" / exports[product], read_only=True)
    for r in wb["Impacts"].iter_rows(min_row=3, values_only=True):
        if r[2]:
            rows.append({"product": product, "impact_category": r[2], "unit": r[3].strip(), "per_kg": r[4]})

results = pd.DataFrame(rows)
results["per_kg_protein"] = results.per_kg * results["product"].map(products.kg_product_per_kg_protein)
results["per_kg_diaas_protein"] = results.per_kg * results["product"].map(products.kg_product_per_kg_diaas_protein)
results.to_csv(root / "results" / "results.csv", index=False, float_format="%.6g")
print(results.pivot(index="impact_category", columns="product", values="per_kg_protein").round(3))
