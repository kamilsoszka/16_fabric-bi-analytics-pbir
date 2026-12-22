// -----------------------------------------------------------------------------
// SCRIPT 10: Format All DAX Expressions Globally
// Description: Batch-formats all measure expressions (incl. KPI expressions)
//              and calculation item expressions using FormatDax().
// -----------------------------------------------------------------------------

// 1. Queue all measures for formatting (covers Expression, DetailRowsExpression & KPI)
foreach (var m in Model.AllMeasures)
{
    m.FormatDax();
}

// 2. Queue calculation items for formatting (covers Expression & FormatStringExpression)
foreach (var t in Model.Tables)
{
    var cgTable = t as CalculationGroupTable;
    if (cgTable != null)
    {
        foreach (var item in cgTable.CalculationGroup.CalculationItems)
        {
            item.FormatDax();
        }
    }
}

"Success! All Measures, Calculation Items and KPI expressions have been fully formatted.".Output();
