# Source data and provenance

- **Publisher:** Centers for Medicare & Medicaid Services (CMS), United States.
- **Dataset:** [Medicare Part D Spending by Drug](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-medicaid-spending-by-drug/medicare-part-d-spending-by-drug).
- **Release:** 2024 annual release, published June 2026 (RY26). Includes annual columns 2020–2024.
- **File:** `DSD_PTD_RY26_P04_V10_DY24_BGM.csv` from CMS, provided by the project author; preserved byte-for-byte as `cms_partd_spending_by_drug_2024.csv`.
- **Unit of observation:** brand/generic/manufacturer aggregation. Drug-level rows labeled `Mftr_Name = Overall` are used to avoid double counting manufacturer detail.
- **Brand case studies:** Ozempic (semaglutide), Jardiance (empagliflozin), Trulicity (dulaglutide); selected for a bounded analysis; not a controlled therapeutic comparison.
- **Metrics:** `Tot_Spndng_YYYY` (gross drug spending, USD) and `Tot_Clms_YYYY` (prescription claims/fills). Derived average gross spending per fill = spending/claims. It is *not* the CMS claim-weighted average spending per dosage unit.
- **Scope:** Part D prescriptions included by CMS; not all Medicare or US prescriptions.
- **Gross-not-net warning:** Includes patient and plan payments, excludes manufacturer rebates and other concessions; not plan net expenditure or negotiated price.
- **Reproducibility:** Uses only the provided CMS CSV; no imputed or simulated input values.

## Official technical documentation

1. [CMS Medicare Part D Spending by Drug Methodology (2026 PDF)](https://data.cms.gov/sites/default/files/2026-06/d7e0a571-9d08-40ec-8278-1b2300f59424/DSD_PTD_RY26_20260603_Methodology_WDDSE_508.pdf)
2. [CMS Medicare Part D Spending by Drug Data Dictionary (2026 PDF)](https://data.cms.gov/sites/default/files/2026-06/Medicare%20Part%20D%20Spending%20by%20Drug%20Data%20Dictionary%2020260603_508.pdf)

## Data validation

The source contains 14,536 rows and 46 columns, including manufacturer-level detail. All three selected drug brands have complete 2020–2024 overall records. CMS excludes drugs with fewer than 11 claims in the most recent year and redacts some small historical values. No selected brand-year required imputation. Do not add manufacturer rows to overall rows.

## Interpretation cautions

- A claim is not a patient, a treatment course, or a standardized daily dose.
- Differences in dosage strengths, dosing, product mix, days supplied, or claims composition may affect mean per-fill spending.
- The accounting decomposition is an algebraic identity and does not establish causal drivers or drug-level value.
- The sample is deliberately restricted to three brands, and results should not be generalized to all drugs or interpreted as cost effectiveness or budget impact.
