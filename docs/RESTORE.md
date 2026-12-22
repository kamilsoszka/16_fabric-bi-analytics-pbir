# Restore & Recovery Guide

## What Git restores automatically

- `sm_analytics_core.SemanticModel/` — full TMDL model schema, relationships, DAX measures, KPIs, and Calculation Groups
- `rp_analytics_executive.Report/` — full PBIR layout, pages, custom theme (`AnalyticsExecTheme.json`), and `visualInteractions`
- `nb_01_model_inspector.Notebook/` & `nb_02_report_builder.Notebook/` — automation notebooks
- `.github/workflows/ci.yml` & `tests/` — CI validation suite

## What Git does NOT restore

- Cached/imported row data inside `sm_analytics_core` (requires semantic model refresh)
- Source database credentials & gateway/cloud connections
- Workspace capacity assignment (Fabric / F-SKU / Premium)
- Microsoft Entra workspace roles and permissions
- Scheduled refresh configuration

## Recovery procedure (new workspace or post-trial capacity)

1. Create a new Fabric workspace assigned to an active capacity.
2. Connect **Workspace settings → Git integration** to `kamilsoszka/16_fabric-bi-analytics-pbir`, branch `main`, root folder `/`.
3. Click **Update all** to materialize `sm_analytics_core`, `rp_analytics_executive`, and both notebooks.
4. Configure data source credentials on `sm_analytics_core` and trigger a full **Refresh**.
5. Confirm `rp_analytics_executive` loads all 9 pages, KPI cards reconcile with DAX Studio (`Sales ≈ 1.68bn`), and `Active Metric = Quantity` does not distort KPI strips.
