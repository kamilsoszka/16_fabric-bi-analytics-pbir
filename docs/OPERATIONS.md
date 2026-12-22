# Operations Guide

## Routine changes

1. **Semantic model changes (`sm_analytics_core`):**
   - Make DAX, Calculation Group, or KPI edits in Tabular Editor 2.x or Fabric Web Modeling.
   - Run Best Practice Analyzer and confirm `0 BP issues` before committing.
   - Validate affected headline metrics in DAX Studio via XMLA endpoint.
   - Commit changes through Fabric **Source control** to `main`.

2. **Report visual changes (`rp_analytics_executive`):**
   - Apply targeted visual updates in Fabric/Power BI Desktop **or** via Python PBIR scripts.
   - Commit through Fabric **Source control** so GitHub Actions CI runs automatically.
   - Never delete or break `visualInteractions: NoFilter` between `Metric Selection.Metric` and `cardVisual` KPI strips.

3. **Re-auditing the report:**
   - Run `nb_01_model_inspector` (read-only) with `REPORT_NAME = "rp_analytics_executive"` to capture an updated JSON inventory of pages, fields, analytics objects, and measures.

## Slicer behavior

- All **15 dimension slicers** on `Filters` synchronize across every page and filter both charts and KPI cards.
- **`Active Metric`** (`Metric Selection.Metric`) switches analytical visuals dynamically (`Sales`, `Costs`, `Quantity`, `Margin`) while leaving executive KPI cards locked to their true measures and formats.
- **`Reset Filters`** triggers `ClearAllSlicers` across synced groups.
