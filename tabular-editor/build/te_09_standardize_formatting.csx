// =================================================================================
// SCRIPT 9: Standardize Measure Formatting
// Description: Applies format strings (%, integer, currency/decimal) to all measures
//              based on naming conventions.
// Fix:         Qty / Count / Rank check runs BEFORE Sales / Cost / Amount / Value /
//              Margin so "Customer Sales Rank" receives "#,0" instead of "#,0.00".
// =================================================================================
foreach (var m in Model.AllMeasures)
{
    // Percentage measures: %, Pct, Growth, Rate
    if (m.Name.Contains("%") || m.Name.Contains("Pct") || m.Name.Contains("Growth") || m.Name.Contains("Rate"))
        m.FormatString = "0.0%";
    // Integer measures: Qty, Count, Rank (checked before currency keywords)
    else if (m.Name.Contains("Qty") || m.Name.Contains("Count") || m.Name.Contains("Rank"))
        m.FormatString = "#,0";
    // Currency/Decimal measures: Sales, Cost, Amount, Value, Margin (absolute)
    else if (m.Name.Contains("Sales") || m.Name.Contains("Cost") || m.Name.Contains("Amount") || m.Name.Contains("Value") || m.Name.Contains("Margin"))
        m.FormatString = "#,0.00";
}

"Measure formatting standardized.".Output();
