# Tabular Editor C# Scripts (`sm_analytics_core`)

Automation scripts (`.csx`) used in **Tabular Editor 2.29.0** to build, govern, format, and validate the `sm_analytics_core` semantic model.

## Execution order (`build/`)

1. `te_01_relationships_auto.csx` — Auto-creates `1:*` relationships on matching `*_id` / `*_key` columns (one active path per table pair).
2. `te_02_date_table_hierarchy.csx` — Marks `vdates` as the official Date Table, configures `SortByColumn`, hides helper keys, and creates `Calendar Hierarchy`.
3. `te_03_base_measures.csx` — Creates the `DAX` measure table and deploys base, profitability, time intelligence, rolling, KPI, and Pareto measures.
4. `te_04_kpis_pp_sply.csx` — Configures built-in PP and SPLY KPI objects (`Target`, `Status`, `Trend`) on `Margin_Pct`.
5. `te_05_cg_period_comparisons.csx` — Deploys the `Period Comparisons` Calculation Group (`Current Value`, `PP`, `Delta (PP)`, `Growth % (PP)`, `SPLY`, `Delta (SPLY)`, `Growth % (SPLY)`, `RT`).
6. `te_06_cg_time_intelligence.csx` — Deploys the `Time Intelligence` Calculation Group (calendar & March-start fiscal PTD with `ALL('vdates')` fix, plus `RT`).
7. `te_07_cg_metric_selection.csx` — Deploys the `Metric Selection` Calculation Group (`Sales`, `Costs`, `Quantity`, `Margin`, `Precedence = 10`).
8. `te_08_model_governance.csx` — Hides `*_id` / `*_key` columns, disables auto-summarization on numeric columns, and hides `vsales`.
9. `te_09_standardize_formatting.csx` — Standardizes measure format strings by naming convention (with `Qty`/`Count`/`Rank` checked before currency keywords so `Customer Sales Rank` uses `#,0`).
10. `te_10_format_dax.csx` — Batch-formats all measures, KPI expressions, and Calculation Items via `FormatDax()`.

> Re-run `te_04_kpis_pp_sply.csx` after `te_09` if KPI measures should retain `0.00%` precision instead of `0.0%`.
