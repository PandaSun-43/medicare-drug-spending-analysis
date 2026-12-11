# Medicare Part D Drug Spending and Utilization | 2020–2024

An independently reproducible, **descriptive HEOR-style case study** using real US Centers for Medicare & Medicaid Services (CMS) Medicare Part D spending data.

**Research question:** For selected prescription drugs, how did gross spending and prescription-fill volume change from 2020 to 2024, and how much of the spending change can be *arithmetically* attributed to changes in fill volume versus average gross spending per fill?

## Results at a glance

| Drug | Gross spending 2020 | Gross spending 2024 | 2020–24 change | Fill-volume component* | Per-fill component* |
|:--|--:|--:|--:|--:|--:|
| Ozempic | $1.46B | $12.97B | +$11.51B | +$11.30B | +$0.21B |
| Jardiance | $2.38B | $11.44B | +$9.06B | +$8.23B | +$0.83B |
| Trulicity | $3.28B | $5.45B | +$2.17B | +$1.80B | +$0.37B |

*Symmetric additive accounting decomposition (averaging the two endpoint reference paths); **not causal inference**. Amounts are rounded; see `data/decomposition_results.csv` for exact values.*

**Interpretation:** All three selected brands exhibited higher nominal gross Part D spending and more fills in 2024 than in 2020. In this decomposition, fill-volume changes account for most of each brand's observed gross spending increase. **This cannot establish changes in drug prices, real payer costs, treatment effectiveness, net rebates, or policy impacts.**

## Figures

![Annual gross spending](figures/spending_trends.png)

![Annual prescription fills](figures/utilization_trends.png)

![Additive decomposition of change](figures/spending_decomposition.png)

[One-page executive summary (PDF)](report/executive_summary.pdf)

## Repository structure

```text
medicare-drug-spending-analysis/
├── README.md
├── requirements.txt
├── .gitignore
├── .github/workflows/validate.yml
├── data/
│   ├── data_sources.md
│   ├── cms_partd_spending_by_drug_2024.csv
│   ├── analysis_results.csv
│   └── decomposition_results.csv
├── analysis/
│   ├── spending_analysis.py
│   └── spending_analysis.R
├── tests/
│   └── test_analysis.py
├── figures/
│   ├── spending_trends.png
│   ├── utilization_trends.png
│   └── spending_decomposition.png
└── report/
    └── executive_summary.pdf
```

## Reproduce

**Python** (regenerates all three figures, two result CSVs and the one-page PDF):

```bash
python -m pip install -r requirements.txt
python analysis/spending_analysis.py
```

**R** (independent base-R implementation; regenerates figures, two CSVs and an additional R-generated PDF):

```bash
Rscript analysis/spending_analysis.R
```

To verify source selection and decomposition calculations, run `python -m unittest discover -s tests -v`. The repository also includes a GitHub Actions workflow that runs these checks on push.

Run from the repository root. The source data are included in `data/` for deterministic results; you can also replace the file with a fresh matching CMS release, but the code expects 2020–2024 year columns and checks required fields. No API key or patient-level data are needed. **Python was executed and its outputs independently checked. The R script is supplied as a reproducible alternative but was not executed in the authoring environment because R was unavailable.**

## Methods

For each brand and year, select the unique `Overall` manufacturer aggregation row and compute:

- Gross drug spending: `S_y = Tot_Spndng_y` (USD)
- Prescription fills: `Q_y = Tot_Clms_y`
- Average gross spending per fill: `P_y = S_y / Q_y`

The exact difference `ΔS = S_2024 − S_2020` is decomposed symmetrically:

- Volume component: `ΔQ × (P_2020 + P_2024)/2`
- Per-fill component: `ΔP × (Q_2020 + Q_2024)/2`

These two terms **sum exactly to ΔS** (up to machine precision). It is an accounting identity; the components are **not** identifiable causal effects. Compare with a 2020-base path as a sensitivity check in `decomposition_results.csv`.

## Limitations

- CMS gross spending is not net spending: the measures include plan + beneficiary payments and exclude manufacturer rebates, discounts and other concessions.
- A prescription claim is not the same as a patient, a full treatment course or a standardized dose. Mean gross spending per fill is not a unit price.
- The three chosen brands differ in indications and formulations; the analysis makes **no** comparative clinical effectiveness or value claims.
- Nominal US dollars, unadjusted for inflation; observational, descriptive, limited to the 2024 CMS release and selected brands.
- The dataset uses aggregated public information, so no individual-level inference is possible.

## Sources

CMS [Medicare Part D Spending by Drug](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-medicaid-spending-by-drug/medicare-part-d-spending-by-drug), [Methodology](https://data.cms.gov/sites/default/files/2026-06/d7e0a571-9d08-40ec-8278-1b2300f59424/DSD_PTD_RY26_20260603_Methodology_WDDSE_508.pdf), and [Data Dictionary](https://data.cms.gov/sites/default/files/2026-06/Medicare%20Part%20D%20Spending%20by%20Drug%20Data%20Dictionary%2020260603_508.pdf).

**Author:** Yiwen Hu · December 2026 · Educational portfolio analysis, not commissioned HEOR research.
