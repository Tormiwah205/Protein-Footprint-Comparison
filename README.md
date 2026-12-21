# Protein footprint comparison of six foods

A cradle-to-gate life cycle assessment of beef, pork, chicken, eggs, milk and dry peas, compared per kg of protein and per kg of DIAAS-adjusted protein, built entirely with free software and data.

Note: Agribalyse 3.2 Core has no background database, so 480 of the 494 open supply chains in these six products were linked to BAFU:2026 before calculation.

## Results

| Product | kg CO2 eq per kg protein | kg CO2 eq per kg DIAAS-adjusted protein | Land use (pt) per kg protein | Fossil resources (MJ) per kg protein |
|---|---|---|---|---|
| Beef | 131.3 | 117.2 | 8,965 | 234 |
| Milk | 35.0 | 30.2 | 2,078 | 96 |
| Pork | 28.2 | 24.8 | 1,798 | 208 |
| Chicken | 21.8 | 20.2 | 2,032 | 182 |
| Egg | 10.6 | 9.3 | 1,194 | 85 |
| Pea | 1.9 | 3.0 | 700 | 10 |

All 25 EF 3.1 categories are in `results/results.csv`.

## Data and software

openLCA 2.7.1; Agribalyse 3.2 Core and BAFU:2026 v1.1 (openLCA Nexus); EF 3.1 Method (adapted), openLCA LCIA Methods 2.7.3; Ciqual 2025 for protein content; DIAAS values from Ertl et al. (2016a, 2016b). The databases are not included here and can be downloaded free from nexus.openlca.org.

## Method

- Agribalyse processes at the first processing stage: boneless meat, raw egg without shell, pasteurised whole milk; dry pea at farm gate, since dry peas are sold without further processing.
- Open ecoinvent-derived flows were found by script (`export_open_flows.py`, `export_product_systems.py`), their demand per kg of product was computed (`open_flow_demand.py`), and 480 of 494 were matched to BAFU processes, with unit and content conversions where needed (`mapping/bafu_mapping.tsv`). The remaining 14 are cut-off recycling flows or have negligible demand.
- BAFU was imported into a copy of Agribalyse, the matched flows were replaced and linked (`link_bafu.py`), and 288 BAFU EF 3.1 factors missing from Agribalyse's method were added.
- Deforestation-free Brazilian soybean was relinked to BAFU US soybean (`fix_deforestation_free_soy.py`).
- Results were calculated in openLCA (allocation as defined in processes) and converted to protein bases (`build_results.py`).

In `bafu_mapping.tsv` the `match` column gives how each flow was matched: `rule` (explicit rule), `fuzzyNN` (name similarity score, reviewed) or `manual`.

## Repository structure
```
protein_footprint_comparison/
├── README.md
├── protein_footprint_lca_report.docx
├── inputs/
│   ├── products.csv
│   └── ciqual_cuts.csv
├── mapping/
│   ├── bafu_mapping.tsv
│   └── open_flow_demand.csv
├── scripts/
│   ├── openlca/
│   │   ├── export_open_flows.py
│   │   ├── export_product_systems.py
│   │   ├── export_bafu_ef31_factors.py
│   │   ├── link_bafu.py
│   │   └── fix_deforestation_free_soy.py
│   └── analysis/
│       ├── open_flow_demand.py
│       └── build_results.py
├── results/
│   ├── results.csv
│   └── openlca_exports/
└── logs/
    └── step7_log.txt
```

## Sources

ADEME (2024) Agribalyse 3.2.

Anses (2025) Ciqual French food composition table, doi:10.5281/zenodo.17550133. 

Database of the Swiss Federal Administration, BAFU:2026, Federal Office for the Environment, 2026. 

Ertl, P., Knaus, W. and Zollitsch, W. (2016) An approach to including protein quality when assessing the net contribution of livestock to human food supply. Animal 10(11):1883-1889. 

Ertl, P., Steinwidder, A., Schönauer, M., Krimberger, K., Knaus, W. and Zollitsch, W. (2016) Net food production of different livestock: a national analysis for Austria including relative occupation of different land categories. Die Bodenkultur 67(2):91-103. GreenDelta, openLCA 2.7.1.
