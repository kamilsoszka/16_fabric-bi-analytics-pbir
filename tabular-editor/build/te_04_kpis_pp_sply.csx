// -----------------------------------------------------------------------------
// SCRIPT 4: Complete KPI Setup for PP and SPLY
//
// Creates two complete KPI sets:
//   1. Previous Period
//   2. Same Period Last Year
//
// Improvements:
//   - Existing measure expressions are updated on every execution.
//   - Status and Trend exist only inside the KPI objects.
//   - Old duplicated Status and Trend measures are removed.
//   - Goal, Gap and Gap % remain available as regular measures.
// -----------------------------------------------------------------------------

string measureTableNameKPI = "DAX";

var measureTableKPI =
    Model.Tables.FirstOrDefault(
        t => t.Name == measureTableNameKPI
    );

if (measureTableKPI == null)
{
    measureTableKPI =
        Model.AddCalculatedTable(
            measureTableNameKPI,
            "ROW(\"Value\", 1)"
        );
}

string actualExpression = @"
[Margin_Pct]
";

string goalPPExpression = @"
VAR _CurrentScope =
    SWITCH(
        TRUE(),
        ISINSCOPE('vdates'[full_date]),    ""DAY"",
        ISINSCOPE('vdates'[month_name]),   ""MONTH"",
        ISINSCOPE('vdates'[quarter_name]), ""QUARTER"",
        ""YEAR""
    )
RETURN
    SWITCH(
        _CurrentScope,
        ""DAY"",
            CALCULATE(
                [Margin_Pct],
                DATEADD('vdates'[full_date], -1, DAY)
            ),
        ""MONTH"",
            CALCULATE(
                [Margin_Pct],
                DATEADD('vdates'[full_date], -1, MONTH)
            ),
        ""QUARTER"",
            CALCULATE(
                [Margin_Pct],
                DATEADD('vdates'[full_date], -1, QUARTER)
            ),
        ""YEAR"",
            CALCULATE(
                [Margin_Pct],
                DATEADD('vdates'[full_date], -1, YEAR)
            )
    )
";

string goalSPLYExpression = @"
CALCULATE(
    [Margin_Pct],
    SAMEPERIODLASTYEAR('vdates'[full_date])
)
";

string gapPPExpression = @"
[01 KPI Margin_Pct PP] - [02 Goal Margin_Pct PP]
";

string gapPctPPExpression = @"
DIVIDE(
    [01 KPI Margin_Pct PP] - [02 Goal Margin_Pct PP],
    [02 Goal Margin_Pct PP]
)
";

string gapSPLYExpression = @"
[01 KPI Margin_Pct SPLY] - [02 Goal Margin_Pct SPLY]
";

string gapPctSPLYExpression = @"
DIVIDE(
    [01 KPI Margin_Pct SPLY] - [02 Goal Margin_Pct SPLY],
    [02 Goal Margin_Pct SPLY]
)
";

string statusPPExpression = @"
VAR _Actual = [01 KPI Margin_Pct PP]
VAR _Goal = [02 Goal Margin_Pct PP]
VAR _Difference = _Actual - _Goal
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(_Actual) || ISBLANK(_Goal), BLANK(),
        _Difference > 0.001, 1,
        _Difference < -0.001, -1,
        0
    )
";

string statusSPLYExpression = @"
VAR _Actual = [01 KPI Margin_Pct SPLY]
VAR _Goal = [02 Goal Margin_Pct SPLY]
VAR _Difference = _Actual - _Goal
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(_Actual) || ISBLANK(_Goal), BLANK(),
        _Difference > 0.001, 1,
        _Difference < -0.001, -1,
        0
    )
";

string trendPPExpression = @"
VAR _Actual = [01 KPI Margin_Pct PP]
VAR _Goal = [02 Goal Margin_Pct PP]
VAR _Difference = _Actual - _Goal
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(_Actual) || ISBLANK(_Goal), BLANK(),
        _Difference > 0, 1,
        _Difference < 0, -1,
        0
    )
";

string trendSPLYExpression = @"
VAR _Actual = [01 KPI Margin_Pct SPLY]
VAR _Goal = [02 Goal Margin_Pct SPLY]
VAR _Difference = _Actual - _Goal
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(_Actual) || ISBLANK(_Goal), BLANK(),
        _Difference > 0, 1,
        _Difference < 0, -1,
        0
    )
";

Action<string, string, string, string, string> UpsertMeasure = (name, expr, fmt, folder, desc) => {
    var m = measureTableKPI.Measures.FirstOrDefault(x => x.Name == name);
    if (m == null) m = measureTableKPI.AddMeasure(name, expr);
    m.Expression = expr;
    m.FormatString = fmt;
    m.DisplayFolder = folder;
    m.IsHidden = false;
    m.Description = desc;
};

// Previous Period measures
UpsertMeasure("01 KPI Margin_Pct PP", actualExpression, "0.00%", "📊 KPIs (Previous Period)", "Current Margin_Pct used as the base value of the Previous Period KPI.");
UpsertMeasure("02 Goal Margin_Pct PP", goalPPExpression, "0.00%", "📊 KPIs (Previous Period)", "Margin_Pct for the immediately preceding day, month, quarter or year.");
UpsertMeasure("03 Gap PP", gapPPExpression, "0.00%", "📊 KPIs (Previous Period)", "Difference in percentage points between current Margin_Pct and Previous Period Margin_Pct.");
UpsertMeasure("04 Gap % PP", gapPctPPExpression, "0.00%", "📊 KPIs (Previous Period)", "Relative difference between current Margin_Pct and Previous Period Margin_Pct.");

// Same Period Last Year measures
UpsertMeasure("01 KPI Margin_Pct SPLY", actualExpression, "0.00%", "📊 KPIs (Year-over-Year)", "Current Margin_Pct used as the base value of the Year-over-Year KPI.");
UpsertMeasure("02 Goal Margin_Pct SPLY", goalSPLYExpression, "0.00%", "📊 KPIs (Year-over-Year)", "Margin_Pct for the same period in the previous year.");
UpsertMeasure("03 Gap SPLY", gapSPLYExpression, "0.00%", "📊 KPIs (Year-over-Year)", "Difference in percentage points between current Margin_Pct and Same Period Last Year Margin_Pct.");
UpsertMeasure("04 Gap % SPLY", gapPctSPLYExpression, "0.00%", "📊 KPIs (Year-over-Year)", "Relative difference between current Margin_Pct and Same Period Last Year Margin_Pct.");

// Remove obsolete duplicate Status and Trend measures
string[] obsoleteMeasureNames = { "05 Status PP", "06 Trend PP", "05 Status SPLY", "06 Trend SPLY" };
foreach (string obsoleteMeasureName in obsoleteMeasureNames)
{
    var obsoleteMeasure = measureTableKPI.Measures.FirstOrDefault(m => m.Name == obsoleteMeasureName);
    if (obsoleteMeasure != null) obsoleteMeasure.Delete();
}

// Configure Previous Period KPI
var kpiPP = measureTableKPI.Measures["01 KPI Margin_Pct PP"];
var kpiPPObj = kpiPP.KPI ?? kpiPP.AddKPI();
kpiPPObj.TargetExpression = "[02 Goal Margin_Pct PP]";
kpiPPObj.TargetFormatString = "0.00%";
kpiPPObj.StatusExpression = statusPPExpression;
kpiPPObj.TrendExpression = trendPPExpression;
kpiPPObj.StatusGraphic = "Three Circles Colored";
kpiPPObj.TrendGraphic = "Standard Arrow";
kpiPPObj.Description = "Margin_Pct KPI compared with the immediately preceding period.";
kpiPPObj.TargetDescription = "Margin_Pct for the immediately preceding period.";
kpiPPObj.StatusDescription = "Status compares current Margin_Pct with Previous Period Margin_Pct using a tolerance of 0.1 percentage point.";
kpiPPObj.TrendDescription = "Trend indicates whether current Margin_Pct is above, equal to or below Previous Period Margin_Pct.";

// Configure Same Period Last Year KPI
var kpiSPLY = measureTableKPI.Measures["01 KPI Margin_Pct SPLY"];
var kpiSPLYObj = kpiSPLY.KPI ?? kpiSPLY.AddKPI();
kpiSPLYObj.TargetExpression = "[02 Goal Margin_Pct SPLY]";
kpiSPLYObj.TargetFormatString = "0.00%";
kpiSPLYObj.StatusExpression = statusSPLYExpression;
kpiSPLYObj.TrendExpression = trendSPLYExpression;
kpiSPLYObj.StatusGraphic = "Three Circles Colored";
kpiSPLYObj.TrendGraphic = "Standard Arrow";
kpiSPLYObj.Description = "Margin_Pct KPI compared with the same period in the previous year.";
kpiSPLYObj.TargetDescription = "Margin_Pct for the same period in the previous year.";
kpiSPLYObj.StatusDescription = "Status compares current Margin_Pct with Same Period Last Year using a tolerance of 0.1 percentage point.";
kpiSPLYObj.TrendDescription = "Trend indicates whether current Margin_Pct is above, equal to or below Same Period Last Year.";

"Two KPI sets successfully created or updated. Status and Trend are stored only inside the KPI objects.".Output();
