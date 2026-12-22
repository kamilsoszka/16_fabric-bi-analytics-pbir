// -----------------------------------------------------------------------------
// SCRIPT 7: Create Dynamic Metric Switcher Calculation Group
// Description: Creates the 'Metric Selection' group (precedence=10) to toggle
//              between Sales, Costs, Quantity, and Margin measures while
//              preserving formatting from the time-intelligence group.
// -----------------------------------------------------------------------------
string cgNameMetrics = "Metric Selection";
if (Model.Tables.Contains(cgNameMetrics)) { Model.Tables[cgNameMetrics].Delete(); }

var cgTableMetrics = Model.AddCalculationGroup(cgNameMetrics);
cgTableMetrics.CalculationGroup.Precedence = 10;
cgTableMetrics.Columns[0].Name = "Metric";

// Logic to preserve percentage formatting if the underlying measure uses it
string safeFormatLogic = "IF(SEARCH(\"%\", SELECTEDMEASUREFORMATSTRING(), 1, 0) > 0, SELECTEDMEASUREFORMATSTRING(), ";

// 1. Sales
var itemSales = cgTableMetrics.AddCalculationItem("Sales", "[Sales]");
itemSales.Ordinal = 0;
itemSales.FormatStringExpression = safeFormatLogic + "SELECTEDMEASUREFORMATSTRING())";

// 2. Costs
var itemCosts = cgTableMetrics.AddCalculationItem("Costs", "[Costs]");
itemCosts.Ordinal = 1;
itemCosts.FormatStringExpression = safeFormatLogic + "\"#,0.00\")";

// 3. Quantity (renamed from Total Quantity)
var itemQuantity = cgTableMetrics.AddCalculationItem("Quantity", "[Total Quantity]");
itemQuantity.Ordinal = 2;
itemQuantity.FormatStringExpression = safeFormatLogic + "\"#,0\")";

// 4. Margin
var itemMargin = cgTableMetrics.AddCalculationItem("Margin", "[Margin]");
itemMargin.Ordinal = 3;
itemMargin.FormatStringExpression = safeFormatLogic + "SELECTEDMEASUREFORMATSTRING())";

"Dynamic metric selection group with Sales, Costs, Quantity, and Margin has been successfully deployed!".Output();
