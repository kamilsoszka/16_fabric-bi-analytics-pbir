# Fabric BI Analytics PBIR Suite

[![Microsoft Fabric](https://img.shields.io/badge/Microsoft_Fabric-PBIR_%26_TMDL-742774?logo=microsoft&logoColor=white)](#architecture)
[![Power BI](https://img.shields.io/badge/Power_BI-PBIR_2.0-F2C811?logo=powerbi&logoColor=black)](#executive-report-pages)
[![Tabular Editor](https://img.shields.io/badge/Tabular_Editor-0_BP_Issues-0078D4)](#semantic-model--governance)
[![DAX Studio](https://img.shields.io/badge/DAX_Studio-3.6.2_Verified-2B579A)](#validation-results)
[![Python](https://img.shields.io/badge/Automation-SemPy_%26_REST_API-3776AB?logo=python&logoColor=white)](#programmatic-pbir-engine)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

<!-- Uncomment after adding .github/workflows/ci.yml:
[![CI](https://github.com/kamilsoszka/16_fabric-bi-analytics-pbir/actions/workflows/ci.yml/badge.svg)](https://github.com/kamilsoszka/16_fabric-bi-analytics-pbir/actions/workflows/ci.yml)
-->

A Microsoft Fabric portfolio project demonstrating an end-to-end **Analytics-as-Code** workflow: a star-schema semantic model engineered with **Tabular Editor** (Calculation Groups, dynamic `ISINSCOPE` time intelligence, built-in KPIs, `0` Best Practice Analyzer issues), validated via **DAX Studio**, programmatically redesigned at the **PBIR** JSON layer using **Python notebooks (`sempy.fabric` + Fabric REST API)**, and fully synchronized with **GitHub** via native Fabric Git integration.

## TL;DR

- **Problem:** A legacy Power BI report (`rp_analytics_legacy`) suffered from inconsistent styling (`AccessibleOrchid` built-in theme), cramped navigation with a typo (`Decompositon tree`), cluttered chart labels, missing executive KPI context, and 16 slicers hidden behind visuals. Additionally, selecting a dynamic metric in the `Metric Selection` Calculation Group overrode unrelated header measures and distorted percentage formats (e.g., rendering `Margin %` as `1000.0M%`).
- **Solution:** Built a read-only PBIR inspector notebook (`nb_01_model_inspector`) and a programmatic PBIR transformation engine (`nb_02_report_builder`) using deterministic MD5 visual IDs and `FabricRestClient`. Migrated all 9 pages into a clean, custom-themed executive report (`rp_analytics_executive`) preserving 100% of analytical logic (forecasting, anomaly detection, Pareto visual calculations, Calculation Groups, Decomposition Tree, Key Influencers, model KPIs), locked executive KPI strips against the `Metric Selection` Calculation Group via PBIR `visualInteractions: NoFilter`, and synced all artifacts to GitHub `main`.
- **Result:** 9 executive-ready pages with unified navigation, zero legacy report clutter (`rp_analytics_legacy` retired), `0` Best Practice Analyzer issues in Tabular Editor 2.29.0, exact XMLA metric reconciliation in DAX Studio 3.6.2 (`Sales = 1,679,505,130.62` ≈ `1.68bn`), and 4/4 workspace items `Synced` to GitHub.

## Business scenario

An executive retail analytics team needs:

- a single governed **star-schema semantic model** combining sales, customers, products, stores, promotions, and calendar intelligence
- dynamic metric switching (`Sales`, `Costs`, `Quantity`, `Margin`) powered by **Calculation Groups** without duplicating report pages
- **executive KPI strips** that always display authoritative revenue, margin, margin %, and growth metrics regardless of which metric is selected for analytical charts
- dedicated **time-series intelligence** (automated anomaly detection, forward forecasting, `PP` / `SPLY` comparisons, `PTD` / `Fiscal PTD` / `Rolling 12M`)
- root-cause AI visuals (**Decomposition Tree** across 15 dimensions and **Key Influencers**)
- clean **16-slicer global filtering** organized on a dedicated control page without sacrificing chart canvas area
- **source-controlled Analytics-as-Code** with reproducible programmatic report styling via Fabric Notebooks and native GitHub integration

## Architecture

```mermaid
flowchart LR
    TE[Tabular Editor 2.29.0<br/>C# Scripts & BPA: 0 issues] --> SM[(sm_analytics_core<br/>Large Semantic Model)]
    DAXS[DAX Studio 3.6.2<br/>XMLA Reconciliation] -.-> SM

    SM --> LEGACY[rp_analytics_legacy<br/>PBIR Source - retired]
    LEGACY -->|getDefinition format=PBIR| NB1[nb_01_model_inspector<br/>Read-only audit]
    LEGACY -->|Clone & transform JSON| NB2[nb_02_report_builder<br/>Theme, layout, NoFilter]
    NB2 -->|create / updateDefinition + LRO| EXEC[rp_analytics_executive<br/>9-page PBIR report]
    SM --> EXEC

    WS[Fabric Workspace:<br/>16_fabric-bi-analytics-pbir] <-->|Native Git Integration| GIT[GitHub Repository: main]
    GIT -.->|Optional next step| CI[GitHub Actions CI:<br/>Pytest + Ruff]
```

## Key Engineering Decisions

| Decision | Rationale & Rejected Alternatives |
| --- | --- |
| **Clone & patch existing PBIR (`getDefinition` → `updateDefinition`) instead of rebuilding from scratch** | Preserves 100% of complex, undocumented visual state — including `anomalyDetection`, `forecast`, `visualCalculations` (`Running sum` on `Pareto`), Calculation Group bindings, 15 `ExplainBy` Decomposition Tree fields, and `syncGroup` metadata — while upgrading the theme, layout, titles, and KPI cards. *Rejected:* regenerating all 9 pages manually in Power BI Desktop or writing brittle from-scratch JSON for AI visuals. |
| **PBIR `visualInteractions: NoFilter` (`Metric Selection` → KPI strips)** | Calculation Groups override *every* measure evaluated in their filter context, causing `Margin_Pct` to display `1000.0M%` when `Quantity` is selected. Explicitly adding `NoFilter` in each page's `page.json` isolates executive KPI strips from `Metric Selection` while keeping all 15 dimension slicers fully interactive on every KPI card. *Rejected:* duplicating semantic model measures or wrapping every KPI formula in `REMOVEFILTERS('Metric Selection')`. |
| **Dedicated `Filters` control page + synced hidden slicers (`z=0 < z=20`)** | Keeps analytical pages 100% focused on insights (full-width `1248 px` KPI strip + `1248 × 542 px` visual card) while retaining cross-page `syncGroup` synchronization and working `ClearAllSlicers` resets across all 9 pages. *Rejected:* cramming 16 dropdown slicers onto every analytical page. |
| **Deterministic MD5 visual IDs (`uid(prefix, key)`)** | Ensures idempotent notebook updates produce minimal, readable Git diffs instead of churning random UUIDs on every deployment. *Rejected:* random `uuid4()` IDs on generated headers, KPI strips, and navigation chrome. |
| **Custom theme (`AnalyticsExecTheme.json`) replacing `AccessibleOrchid.json`** | Enforces consistent typography (`Segoe UI Semibold`), contrast (`#0F172A` / `#2563EB` / `#10B981`), rounded cards (`#E2E8F0` border, subtle shadow), dark slate matrix headers, and unclipped `pageNavigator` styling across all 9 pages. *Rejected:* ad-hoc visual-by-visual manual formatting in Power BI Desktop. |

## Project evidence

### Workspace synced with GitHub (`main`)

All four Fabric items (`nb_01_model_inspector`, `nb_02_report_builder`, `rp_analytics_executive`, and `sm_analytics_core`) are source-controlled and show `Synced` status against branch `main` (commit `a0be5464`). The retired `rp_analytics_legacy` report has been removed from the workspace.

![Fabric workspace synced with GitHub](screenshots/01-workspace-git-synced.png)

### Star-schema semantic model (Large storage format)

`sm_analytics_core` follows a clean star schema centered on `vsales` with five dimension tables (`vcustomers`, `vdates`, `vproducts`, `vpromotions`, `vstores`), one dedicated `DAX` measure table, and three Calculation Groups (`Metric Selection`, `Period Comparisons`, `Time Intelligence`). Converted to the **large semantic model storage format** with version history enabled.

![Semantic model star schema](screenshots/02-semantic-model-star-schema.png)

### Tabular Editor governance (`0 BP issues`)

Inspected in **Tabular Editor 2.29.0**: organized display folders, `ISINSCOPE`-aware dynamic time intelligence (`Margin_Pct PP` switching `DAY` / `MONTH` / `QUARTER` / `YEAR`), `Metric Selection` Calculation Items (`Sales`, `Costs`, `Quantity`, `Margin`), and **`0` Best Practice Analyzer issues**.

![Tabular Editor BPA check](screenshots/03-tabular-editor-bpa.png)

### DAX Studio XMLA reconciliation

Queried directly against the Fabric workspace XMLA endpoint in **DAX Studio 3.6.2**, confirming the base `DAX[Sales]` formula and reconciling exact raw output (`1,679,505,130.62` ≈ `1.68bn` in executive KPI cards).

![DAX Studio verification](screenshots/04-dax-studio-validation.png)

### Executive report pages (`rp_analytics_executive`)

#### Sales Forecast (Before vs After)

*(If you add `screenshots/00-legacy-forecast-before.png`, uncomment the line below to showcase the side-by-side transformation.)*
<!-- ![Legacy Forecast page before redesign](screenshots/00-legacy-forecast-before.png) -->

![Forecast page](screenshots/05-page-forecast.png)

#### Anomaly Detection

![Anomalies page](screenshots/06-page-anomalies.png)

#### Pareto Analysis (80/20) — `Active Metric = Quantity` with locked KPI strip

Notice the intentional separation: bars and emerald cumulative curve dynamically switch to **Quantity** (`2.3M → 1.8M`, summing to `~10M` units), while the executive KPI strip above stays locked to authoritative measures (`Sales: 1.68bn`, `Margin: 344.21M`, `Units Sold: 10M`, `Active Customers: 200K`).

![Pareto page](screenshots/07-page-pareto.png)

#### Period Comparisons (Calculation Group)

![Period Comparisons page](screenshots/08-page-period-comparisons.png)

#### Time Intelligence (Calculation Group)

![Time Intelligence page](screenshots/09-page-time-intelligence.png)

#### Decomposition Tree (15 dimensions, typo fixed from `Decompositon tree`)

![Decomposition Tree page](screenshots/10-page-decomposition-tree.png)

#### Key Influencers (AI driver analysis)

![Key Influencers page](screenshots/11-page-key-influencers.png)

#### KPI Scorecard (Model KPIs: PP & SPLY)

![KPI Scorecard page](screenshots/12-page-kpi-scorecard.png)

#### Global Filter Control Center (5 × 3 synchronized slicer grid)

![Filters page](screenshots/13-page-filters.png)

## Fabric components

| Component | Type | Purpose |
| --- | --- | --- |
| `sm_analytics_core` | Semantic Model | Star-schema model (large storage format) with `DAX` measure folders, built-in KPIs, and 3 Calculation Groups. |
| `rp_analytics_executive` | Report (PBIR) | 9-page executive analytics suite with custom theme, dynamic charts, locked KPI strips, and global filter center. |
| `nb_01_model_inspector` | Notebook (Python) | Read-only inspector extracting PBIR/PBIR-Legacy report structure, analytics objects, and model tables/measures. |
| `nb_02_report_builder` | Notebook (Python) | Programmatic PBIR engine cloning visual logic, swapping themes, fixing layout/typography, and setting `NoFilter` interactions. |
| `16_fabric-bi-analytics-pbir` | Workspace + GitHub | Native Git integration syncing Fabric items to branch `main`. |

## Semantic model & governance

### Table inventory

| Table | Role | Notes |
| --- | --- | --- |
| `vsales` | Fact table | Granular sales transactions (`gross_value`, `discount_amount`, `is_return`, `delivery_days`, etc.) |
| `vdates` | Dimension | Calendar table with `Calendar Hierarchy` (`year` → `quarter_name` → `month_name` → `full_date`) |
| `vcustomers` | Dimension | Customer demographics, `city`, `loyalty_segment`, `full_name` |
| `vproducts` | Dimension | Product hierarchy (`category`, `brand`, `product_name`, `margin_pct`, `eco_score`) |
| `vstores` | Dimension | Store attributes (`region`, `store_type`, `store_name`, floor metrics) |
| `vpromotions` | Dimension | Channel and campaign metadata (`channel`, `promo_type`, `promo_name`) |
| `DAX` | Measure table | Organized into 9 display folders (base, profitability, time intelligence, rolling, KPIs, Pareto) |
| `Metric Selection` | Calculation Group | Calculation items: `Sales`, `Costs`, `Quantity`, `Margin` |
| `Period Comparisons` | Calculation Group | `Current Value`, `PP`, `Delta (PP)`, `Growth % (PP)`, `SPLY`, `Delta (SPLY)`, `Growth % (SPLY)`, `RT` |
| `Time Intelligence` | Calculation Group | `Current Value`, `PTD`, `PTD (PY)`, `Delta (PY)`, `Growth % (PY)`, `Fiscal PTD`, `Fiscal PTD (PY)`, `Delta (FP)`, `Growth % (FP)`, `RT` |

### Display folders in `DAX`

- `01. Base Metrics` (`Sales`, `Total Quantity`, `Transaction Count`)
- `02. Profitability` (`Costs`, `Margin`, `Margin_Pct`)
- `03. Time Intelligence` (`Net Sales YTD`, `Net Sales LY`, `YoY Sales Growth`, `Margin_Pct PP`, `Margin_Pct SPLY`)
- `04. Rolling Metrics` (`Sales Rolling 12M`)
- `05. Advanced KPIs` (`Active Customers Count`, `Sales per Store m2`)
- `06. Pareto Analysis` (`Customer Sales Rank`, `Cumulative Sales %`)
- `Format String Measures`
- `KPIs (Previous Period)` (`01 KPI Margin_Pct PP`, `02 Goal`, `03 Gap`, `04 Gap %`, `Status`, `Trend`)
- `KPIs (Year-over-Year)` (`01 KPI Margin_Pct SPLY`, `02 Goal`, `03 Gap`, `04 Gap %`, `Status`, `Trend`)

### Key DAX patterns verified

**Core Sales measure (DAX Studio 3.6.2):**

```dax
MEASURE 'DAX'[Sales] =
    CALCULATE (
        SUM ( vsales[gross_value] ) - SUM ( vsales[discount_amount] ),
        vsales[is_return] = 0
    )
```

**Scope-aware comparison (`Margin_Pct PP`, Tabular Editor 2.29.0):**

```dax
[Margin_Pct PP] :=
VAR _CurrentScope =
    SWITCH (
        TRUE (),
        ISINSCOPE ( 'vdates'[full_date] ), "DAY",
        ISINSCOPE ( 'vdates'[month_name] ), "MONTH",
        ISINSCOPE ( 'vdates'[quarter_name] ), "QUARTER",
        "YEAR"
    )
RETURN
    SWITCH (
        _CurrentScope,
        "DAY",     CALCULATE ( [Margin_Pct], DATEADD ( 'vdates'[full_date], -1, DAY ) ),
        "MONTH",   CALCULATE ( [Margin_Pct], DATEADD ( 'vdates'[full_date], -1, MONTH ) ),
        "QUARTER", CALCULATE ( [Margin_Pct], DATEADD ( 'vdates'[full_date], -1, QUARTER ) ),
        "YEAR",    CALCULATE ( [Margin_Pct], DATEADD ( 'vdates'[full_date], -1, YEAR ) )
    )
```

## Programmatic PBIR engine

Two Fabric Python notebooks power the automation layer using `sempy.fabric` (`FabricRestClient`, `resolve_item_id(..., item_type=...)` — zero deprecation warnings) and asynchronous LRO polling (`202 Accepted` → `Location` → `/result`):

1. **`nb_01_model_inspector` (read-only):**
   - Calls `POST v1/workspaces/{ws_id}/reports/{report_id}/getDefinition?format=PBIR` (with fallback for `PBIR-Legacy`).
   - Enumerates all pages, visibility flags, visual types, coordinates, field bindings, analytics objects (`forecast`, `anomalyDetection`, `trend`), action links, and model tables/measures.
2. **`nb_02_report_builder` (UI/UX transformation engine):**
   - Clones every PBIR JSON part from the source report without destroying visual calculations, `syncGroup` links, `forecast`, or `anomalyDetection` properties.
   - Replaces `AccessibleOrchid.json` with `StaticResources/RegisteredResources/AnalyticsExecTheme.json`.
   - Applies a strict `1280 × 720` executive grid: dark navy header banner (`#0F172A`, `h=48`), full-width 9-tab `pageNavigator` (`h=38`), tailored `cardVisual` KPI strip (`h=68`), and rounded white visual card (`1248 × 542`).
   - Cleans stale `Pareto` `dataPoint`/`border` overrides so `Sales` bars render solid `#2563EB` and the cumulative curve renders `#10B981`.
   - Injects `visualInteractions: [{source: metric_slicer_id, target: kpi_strip_id, type: "NoFilter"}]` on every page containing `Metric Selection.Metric`.
   - Fixes navigation typo (`Decompositon tree` → `Decomposition Tree`) and sets all 9 pages to `Visible`.
   - Exposes `SHOW_METRIC_ON_PAGES` toggle (`False` = 100% pure `Filters` tab, full-width KPI strips).

## Executive report pages

| # | Page | Visual Type | Executive KPI Strip | Analytical Capability |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `Anomalies` | `lineChart` | `Sales`, `Margin`, `Margin %`, `YoY Growth` | Automated `anomalyDetection` band + linear trend |
| 2 | `Forecast` | `lineChart` | `Sales`, `Rolling 12M`, `Sales YTD`, `YoY Growth` | Forward projection into 2027 + confidence interval |
| 3 | `Pareto` | `lineClusteredColumnComboChart` | `Sales`, `Margin`, `Units Sold`, `Active Customers` | Cumulative `Running sum` visual calculation |
| 4 | `Period Comparisons` | `pivotTable` | `Sales`, `Sales LY`, `YoY Growth`, `Margin %` | `Period Comparisons` Calculation Group (`PP`, `SPLY`, `RT`) |
| 5 | `Time Intelligence` | `pivotTable` | `Sales`, `Sales YTD`, `Sales LY`, `Rolling 12M` | `Time Intelligence` Calculation Group (`PTD`, `Fiscal PTD`, `RT`) |
| 6 | `Decomposition Tree` | `decompositionTreeVisual` | `Sales`, `Margin`, `Transactions`, `Sales / m²` | Interactive drill-down across 15 dimensions |
| 7 | `Key Influencers` | `keyDriversVisual` | `Sales`, `Margin`, `Margin %`, `Active Customers` | AI driver ranking across `Brand`, `Category`, `Product` |
| 8 | `KPI Scorecard` | `pivotTable` | `Margin %`, `Margin % (PP)`, `Gap vs PP`, `Margin % (SPLY)`, `Gap vs SPLY` | Built-in model KPIs (`Goal`, `Gap`, `% Gap`, `Status`, `Trend`) |
| 9 | `Filters` | 16 `slicer` + `cardVisual` | `Sales`, `Margin`, `Margin %`, `Transactions` | 5 × 3 synced global slicer control center + `Reset Filters` |

## Validation results

| Check | Tool / Method | Verified Result |
| --- | :--- | :--- |
| **Base measure reconciliation** | DAX Studio 3.6.2 (XMLA) | `DAX[Sales]` = **`1,679,505,130.61999`** (matches **`1.68bn`** KPI card) |
| **Model best practices** | Tabular Editor 2.29.0 BPA | **`0 BP issues`** |
| **Executive KPI isolation** | `Filters` (`Active Metric = Quantity`) | KPI cards locked at `Sales 1.68bn`, `Margin 344.21M`, `Margin % 20.5%`, `Transactions 10M` while charts switch dynamically to `Quantity` (`~10M` units) |
| **Pareto curve & styling** | Visual QA (`rp_analytics_executive`) | Solid `#2563EB` bars (`2.3M`, `2.1M`, `2.0M`, `1.8M`, `1.8M`) + `#10B981` curve (`23% → 44% → 64% → 82% → 100%`) |
| **Decomposition Tree total** | Visual QA (`Quantity` active) | Root node `10,000,000` (`All: 7,811,337` → `No Promotion: 7,000,754` → `2025: 2,680,515` → `2025-Q3: 789,408` → `2025-07: 276,509`) |
| **Key Influencers (`Sales`)** | Visual QA | Top driver: `Category is Electronics` (`1.9M` avg vs `839,752.57` baseline) |
| **Git source control** | Fabric Git Integration | 4/4 workspace items **`Synced`** to GitHub `main` (`a0be5464`) |

## Security & governance notes

- No passwords, PAT tokens, credentials, or connection strings are stored in the repository.
- Fabric API calls use the authenticated notebook runtime token via `sempy.fabric.FabricRestClient()`.
- Workspace access control and RLS roles are environment-level considerations not included in this demo dataset.

## Repository structure

```text
16_fabric-bi-analytics-pbir/
├── sm_analytics_core.SemanticModel/      # Synced from Fabric (TMDL definition)
├── rp_analytics_executive.Report/        # Synced from Fabric (PBIR definition + custom theme)
├── nb_01_model_inspector.Notebook/       # Synced from Fabric (Read-only PBIR/model auditor)
├── nb_02_report_builder.Notebook/        # Synced from Fabric (Programmatic PBIR transformer)
├── screenshots/                          # Verified visual evidence (01..13)
├── tabular-editor/                       # (Recommended) C# .csx model scripts
├── legacy/                               # (Recommended) Archived source .pbix backup
├── docs/                                 # (Recommended) OPERATIONS.md & RESTORE.md
├── LICENSE
└── README.md
```

*Fabric-generated item folders (`*.SemanticModel`, `*.Report`, `*.Notebook`) are maintained through native Fabric Git integration rather than ad-hoc manual edits.*

## Known limitations

- **One-shot migration builder (`nb_02_report_builder`):** References `SOURCE_REPORT_NAME = "rp_analytics_legacy"`. Because `rp_analytics_legacy` was retired after deployment, re-running the builder from scratch requires temporarily re-importing the archived `.pbix` backup (or refactoring the notebook to be in-place idempotent against `rp_analytics_executive`).
- **Dynamic legend label on `Pareto`:** While the `Metric Selection` Calculation Group dynamically swaps bar values to `Quantity`, Power BI retains the base measure name (`Sales`) in the legend.
- **Wide matrix scrolling on `KPI Scorecard`:** The 12-measure PP + SPLY matrix triggers a subtle horizontal scrollbar inside the `1248 px` card (`Trend (SPLY)` partially clipped on the right edge until scrolled).
- **Grand total KPI gap:** At total calendar scope, `Margin %`, `Margin % (PP)`, and `Margin % (SPLY)` all evaluate to `20.5%`, resulting in `0.00%` grand-total gaps (individual quarter/year deltas appear inside the matrix rows).
- **Calculation Group label scope in screenshots:** `Forecast`, `Anomalies`, `Pareto`, `Period Comparisons`, `Time Intelligence`, and `Decomposition Tree` screenshots were captured while `Active Metric` was set to `Quantity` (`10M` units), while `Key Influencers` reflects `Sales` (`1.68bn`).
- **Fabric Trial capacity:** Notebooks and Fabric Git integration require active Fabric capacity; all PBIR/TMDL artifacts remain safely versioned in GitHub for recovery or local Power BI Desktop development.

## Recommended next enhancements

- Add **GitHub Actions CI** (`.github/workflows/ci.yml` with `Pytest` + `Ruff`) to automatically validate PBIR JSON syntax, enforce `NoFilter` interactions on every page, block legacy theme regressions (`AccessibleOrchid`), and check for navigation typos.
- Add `nb_03_report_qa` notebook for automated bounding-box collision checks and broken measure-reference validation.
- Introduce a `Development -> Test -> Production` **Fabric Deployment Pipeline** when moving beyond Trial capacity.

## AI-assisted development disclosure

Developed with AI assistance; semantic model design, Tabular Editor C# scripts, DAX validation, visual acceptance testing, and final architecture decisions by the author.

## Skills demonstrated

- Microsoft Fabric & PBIR (`definition/pages`, `visualContainer/2.0.0`, `visualInteractions`)
- Star-schema modeling & Large semantic model storage format
- Tabular Editor 2.29.0 (Calculation Groups, `ISINSCOPE`, KPIs, Best Practice Analyzer)
- DAX Studio 3.6.2 & XMLA endpoint reconciliation
- Python automation (`sempy.fabric`, `FabricRestClient`, LRO polling, deterministic hashing)
- Executive BI UI/UX design & JSON custom theming
- Native Fabric Git integration with GitHub & technical documentation

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
