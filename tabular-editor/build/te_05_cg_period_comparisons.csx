// -----------------------------------------------------------------------------
// SCRIPT 5: Create Dynamic Period Comparison Calculation Group
// Description: Order: Current Value, PP, Delta (PP), Growth % (PP), SPLY,
//              Delta (SPLY), Growth % (SPLY), RT.
// -----------------------------------------------------------------------------

string cgTableName = "Period Comparisons";
if (Model.Tables.Contains(cgTableName)) { Model.Tables[cgTableName].Delete(); }

var cgTable = Model.AddCalculationGroup(cgTableName);
var cgColumn = cgTable.Columns["Name"];
cgColumn.Name = "Period";

string scopeLogic =
    "VAR _CurrentScope = SWITCH(TRUE(), " +
    "ISINSCOPE('vdates'[full_date]), \"DAY\", " +
    "ISINSCOPE('vdates'[month_name]), \"MONTH\", " +
    "ISINSCOPE('vdates'[quarter_name]), \"QUARTER\", " +
    "\"YEAR\") ";

cgTable.AddCalculationItem("Current Value", "SELECTEDMEASURE()").Ordinal = 0;

cgTable.AddCalculationItem(
    "PP",
    scopeLogic +
    "RETURN SWITCH(_CurrentScope, " +
    "\"DAY\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, DAY)), " +
    "\"MONTH\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, MONTH)), " +
    "\"QUARTER\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, QUARTER)), " +
    "\"YEAR\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, YEAR)))"
).Ordinal = 1;

cgTable.AddCalculationItem(
    "Delta (PP)",
    scopeLogic +
    "VAR _Current = SELECTEDMEASURE() " +
    "VAR _Prev = SWITCH(_CurrentScope, " +
    "\"DAY\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, DAY)), " +
    "\"MONTH\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, MONTH)), " +
    "\"QUARTER\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, QUARTER)), " +
    "\"YEAR\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, YEAR))) " +
    "RETURN _Current - _Prev"
).Ordinal = 2;

var growthPop = cgTable.AddCalculationItem(
    "Growth % (PP)",
    scopeLogic +
    "VAR _Current = SELECTEDMEASURE() " +
    "VAR _Prev = SWITCH(_CurrentScope, " +
    "\"DAY\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, DAY)), " +
    "\"MONTH\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, MONTH)), " +
    "\"QUARTER\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, QUARTER)), " +
    "\"YEAR\", CALCULATE(SELECTEDMEASURE(), DATEADD('vdates'[full_date], -1, YEAR))) " +
    "RETURN DIVIDE(_Current - _Prev, _Prev, BLANK())"
);
growthPop.Ordinal = 3;
growthPop.FormatStringExpression = "\"0.0%;-0.0%;\"";

cgTable.AddCalculationItem(
    "SPLY",
    "CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR('vdates'[full_date]))"
).Ordinal = 4;

cgTable.AddCalculationItem(
    "Delta (SPLY)",
    "VAR _Current = SELECTEDMEASURE() " +
    "VAR _Prev = CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR('vdates'[full_date])) " +
    "RETURN _Current - _Prev"
).Ordinal = 5;

var growthSply = cgTable.AddCalculationItem(
    "Growth % (SPLY)",
    "VAR _Current = SELECTEDMEASURE() " +
    "VAR _Prev = CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR('vdates'[full_date])) " +
    "RETURN DIVIDE(_Current - _Prev, _Prev, BLANK())"
);
growthSply.Ordinal = 6;
growthSply.FormatStringExpression = "\"0.0%;-0.0%;\"";

cgTable.AddCalculationItem(
    "RT",
    "VAR _MaxDate = MAX('vdates'[full_date]) " +
    "VAR _RT = CALCULATE(SELECTEDMEASURE(), 'vdates'[full_date] <= _MaxDate, ALLSELECTED('vdates')) " +
    "RETURN _RT"
).Ordinal = 7;

"The Period Comparisons Calculation Group updated: 'PoP' renamed to 'PP' everywhere, and 'RT' added as last item.".Output();
