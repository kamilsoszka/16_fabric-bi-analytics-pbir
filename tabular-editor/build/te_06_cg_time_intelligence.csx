// -----------------------------------------------------------------------------
// SCRIPT 6: Time Intelligence — Fiscal PTD fixed with ALL('vdates')
// Root cause of the "no running total" bug: CALCULATE with a boolean filter
// only on 'vdates'[full_date] does NOT remove existing filters on other
// columns of the same table (month_name, quarter_name, year) coming from the
// visual's hierarchy. Fix: ALL('vdates') strips every filter from the date
// table first, then the exact date range is reapplied — true running total
// at every drill level, per SQLBI's canonical RT pattern.
// -----------------------------------------------------------------------------

string cgTableName = "Time Intelligence";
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

string currentPTD =
    "VAR _CurrentPTD = SWITCH(_CurrentScope, " +
    "\"DAY\", TOTALMTD(SELECTEDMEASURE(), 'vdates'[full_date]), " +
    "\"MONTH\", TOTALQTD(SELECTEDMEASURE(), 'vdates'[full_date]), " +
    "\"QUARTER\", TOTALYTD(SELECTEDMEASURE(), 'vdates'[full_date]), " +
    "\"YEAR\", TOTALYTD(SELECTEDMEASURE(), 'vdates'[full_date])) ";

string priorYearPTD =
    "VAR _PriorYearPTD = SWITCH(_CurrentScope, " +
    "\"DAY\", CALCULATE(TOTALMTD(SELECTEDMEASURE(), 'vdates'[full_date]), SAMEPERIODLASTYEAR('vdates'[full_date])), " +
    "\"MONTH\", CALCULATE(TOTALQTD(SELECTEDMEASURE(), 'vdates'[full_date]), SAMEPERIODLASTYEAR('vdates'[full_date])), " +
    "\"QUARTER\", CALCULATE(TOTALYTD(SELECTEDMEASURE(), 'vdates'[full_date]), SAMEPERIODLASTYEAR('vdates'[full_date])), " +
    "\"YEAR\", CALCULATE(TOTALYTD(SELECTEDMEASURE(), 'vdates'[full_date]), SAMEPERIODLASTYEAR('vdates'[full_date]))) ";

cgTable.AddCalculationItem("Current Value", "SELECTEDMEASURE()").Ordinal = 0;

cgTable.AddCalculationItem("PTD",
    scopeLogic + currentPTD + "RETURN _CurrentPTD").Ordinal = 1;

cgTable.AddCalculationItem("PTD (PY)",
    scopeLogic + priorYearPTD + "RETURN _PriorYearPTD").Ordinal = 2;

cgTable.AddCalculationItem("Delta (PY)",
    scopeLogic + currentPTD + priorYearPTD +
    "RETURN IF(ISBLANK(_PriorYearPTD), BLANK(), _CurrentPTD - _PriorYearPTD)").Ordinal = 3;

var growthPY = cgTable.AddCalculationItem("Growth % (PY)",
    scopeLogic + currentPTD + priorYearPTD +
    "RETURN IF(ISBLANK(_PriorYearPTD), BLANK(), DIVIDE(_CurrentPTD - _PriorYearPTD, _PriorYearPTD))");
growthPY.Ordinal = 4;
growthPY.FormatStringExpression = "\"0.0%;-0.0%;\"";

string fiscalCore =
    "VAR _MaxDate = MAX('vdates'[full_date]) " +
    "VAR _Month = MONTH(_MaxDate) " +
    "VAR _Year = YEAR(_MaxDate) " +
    "VAR _FYStartYear = IF(_Month >= 3, _Year, _Year - 1) " +
    "VAR _FYStartDate = DATE(_FYStartYear, 3, 1) ";

string fiscalCurrentPTD =
    "VAR _FiscalPTD = CALCULATE(SELECTEDMEASURE(), " +
    "'vdates'[full_date] >= _FYStartDate && 'vdates'[full_date] <= _MaxDate, " +
    "ALL('vdates')) ";

string fiscalPriorPTD =
    "VAR _PriorFYStartDate = DATE(_FYStartYear - 1, 3, 1) " +
    "VAR _PriorMaxDate = DATE(YEAR(_MaxDate) - 1, MONTH(_MaxDate), DAY(_MaxDate)) " +
    "VAR _FiscalPriorPTD = CALCULATE(SELECTEDMEASURE(), " +
    "'vdates'[full_date] >= _PriorFYStartDate && 'vdates'[full_date] <= _PriorMaxDate, " +
    "ALL('vdates')) ";

cgTable.AddCalculationItem("Fiscal PTD",
    fiscalCore + fiscalCurrentPTD + "RETURN _FiscalPTD").Ordinal = 5;

cgTable.AddCalculationItem("Fiscal PTD (PY)",
    fiscalCore + fiscalCurrentPTD + fiscalPriorPTD + "RETURN _FiscalPriorPTD").Ordinal = 6;

cgTable.AddCalculationItem("Delta (FP)",
    fiscalCore + fiscalCurrentPTD + fiscalPriorPTD +
    "RETURN IF(ISBLANK(_FiscalPriorPTD), BLANK(), _FiscalPTD - _FiscalPriorPTD)").Ordinal = 7;

var growthFP = cgTable.AddCalculationItem("Growth % (FP)",
    fiscalCore + fiscalCurrentPTD + fiscalPriorPTD +
    "RETURN IF(ISBLANK(_FiscalPriorPTD), BLANK(), DIVIDE(_FiscalPTD - _FiscalPriorPTD, _FiscalPriorPTD))");
growthFP.Ordinal = 8;
growthFP.FormatStringExpression = "\"0.0%;-0.0%;\"";

cgTable.AddCalculationItem("RT",
    "VAR _MaxDate = MAX('vdates'[full_date]) " +
    "VAR _RT = CALCULATE(SELECTEDMEASURE(), 'vdates'[full_date] <= _MaxDate, ALLSELECTED('vdates')) " +
    "RETURN _RT").Ordinal = 9;

"The Time Intelligence Calculation Group has been successfully deployed with unified naming (PTD (PY), Delta (PY), Growth % (PY), Delta (FP), Growth % (FP)).".Output();
