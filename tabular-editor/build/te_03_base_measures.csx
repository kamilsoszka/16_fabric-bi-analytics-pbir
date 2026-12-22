// -----------------------------------------------------------------------------
// SCRIPT 3: Deploy Advanced DAX Measures
// Description: Validates required tables, creates a calculated 'DAX' table, and
//              deploys a comprehensive set of base, profitability, time intelligence,
//              rolling, KPI, and Pareto analysis measures using correct TOM API.
// -----------------------------------------------------------------------------
string measureTableName = "DAX";

// Validation: Check if all required tables exist
string[] requiredTables = { "vsales", "vproducts", "vdates", "vstores", "vcustomers" };
foreach (var tblName in requiredTables)
{
    if (Model.Tables.FirstOrDefault(t => t.Name == tblName) == null)
    {
        throw new Exception("Missing table '" + tblName + "' in the model. Add it before running the script.");
    }
}

// Delete old table if it exists
var existingTable = Model.Tables.FirstOrDefault(t => t.Name == measureTableName);
if (existingTable != null)
{
    existingTable.Delete();
}

// Create new table as calculated table (ensures proper QueryDefinition)
var measureTable = Model.AddCalculatedTable(measureTableName, "ROW(\"Value\", 1)");

// Hide the dummy column
var dummyColumn = measureTable.Columns.FirstOrDefault(c => c.Name == "Value");
if (dummyColumn != null)
{
    dummyColumn.IsHidden = true;
    dummyColumn.DataType = DataType.Int64;
}

// Delete old measures (if any remain)
List<string> oldMeasuresToRemove = new List<string> { "Total Net Sales", "Total COGS", "Gross Profit", "Gross Margin %" };
foreach (string oldName in oldMeasuresToRemove)
{
    var measureToRemove = measureTable.Measures.FirstOrDefault(m => m.Name == oldName);
    if (measureToRemove != null)
    {
        measureToRemove.Delete();
    }
}

// Helper to add measures with error handling
Action<string, string, string, string, string> AddMeasure = (name, dax, folder, format, description) => {
    var existingMeasure = measureTable.Measures.FirstOrDefault(m => m.Name == name);
    if (existingMeasure != null)
    {
        existingMeasure.Delete();
    }

    try
    {
        var m = measureTable.AddMeasure(name, dax);
        m.DisplayFolder = folder;
        m.FormatString = format;
        m.Description = description;
    }
    catch (Exception ex)
    {
        throw new Exception("Error adding measure '" + name + "': " + ex.Message);
    }
};

// 01. Base Metrics
AddMeasure("Sales", "CALCULATE(SUM(vsales[gross_value]) - SUM(vsales[discount_amount]), vsales[is_return] = 0)", "01. Base Metrics", "#,0.00", "Total net sales amount; handles blank values gracefully.");
AddMeasure("Total Quantity", "SUM('vsales'[qty])", "01. Base Metrics", "#,0", "Sum of all units sold.");
AddMeasure("Transaction Count", "DISTINCTCOUNT('vsales'[sales_id])", "01. Base Metrics", "#,0", "Unique count of purchase receipts.");

// 02. Profitability
AddMeasure("Costs", "CALCULATE(SUMX(vsales, vsales[qty] * RELATED(vproducts[unit_cost])), vsales[is_return] = 0)", "02. Profitability", "#,0.00", "Total COGS calculated at row level.");
AddMeasure("Margin", "[Sales] - [Costs]", "02. Profitability", "#,0.00", "Absolute gross profit.");
AddMeasure("Margin_Pct", "DIVIDE([Margin], [Sales], 0)", "02. Profitability", "0.00%", "Gross margin percentage; divide-by-zero protected.");

// 03. Time Intelligence
AddMeasure("Net Sales YTD", "CALCULATE([Sales], DATESYTD('vdates'[full_date]))", "03. Time Intelligence", "#,0.00", "Year-to-date cumulative net sales.");
AddMeasure("Net Sales LY", "CALCULATE([Sales], SAMEPERIODLASTYEAR('vdates'[full_date]))", "03. Time Intelligence", "#,0.00", "Net sales from the same period last year.");
AddMeasure("YoY Sales Growth", "VAR _Current = [Sales] VAR _Previous = [Net Sales LY] RETURN DIVIDE(_Current - _Previous, _Previous, BLANK())", "03. Time Intelligence", "0.00%", "Year-over-year growth rate.");

// 04. Rolling Metrics
AddMeasure("Sales Rolling 12M", "VAR _LastVisibleDate = MAX('vdates'[full_date]) VAR _Period = DATESINPERIOD('vdates'[full_date], _LastVisibleDate, -12, MONTH) VAR _Result = CALCULATE([Sales], KEEPFILTERS(_Period)) RETURN _Result", "04. Rolling Metrics", "#,0.00", "Trailing 12-month rolling net sales.");

// 05. Advanced KPIs
AddMeasure("Active Customers Count", "CALCULATE(DISTINCTCOUNT('vsales'[customer_id]), KEEPFILTERS('vsales'[net_amount] > 0))", "05. Advanced KPIs", "#,0", "Distinct buyers with revenue > 0.");
AddMeasure("Sales per Store m2", "VAR _Sales = [Sales] VAR _Area = SUM('vstores'[size_m2]) RETURN DIVIDE(_Sales, _Area, BLANK())", "05. Advanced KPIs", "#,0.00", "Sales performance per square meter.");

// 06. Pareto Analysis
AddMeasure("Customer Sales Rank", "IF(ISINSCOPE('vcustomers'[customer_id]), RANKX(ALLSELECTED('vcustomers'), [Sales], , DESC))", "06. Pareto Analysis", "#,0", "Dynamic descending rank of customers.");
AddMeasure("Cumulative Sales %", "VAR _TotalSales = CALCULATE([Sales], ALLSELECTED('vcustomers')) VAR _Rank = [Customer Sales Rank] VAR _CumulativeSales = CALCULATE([Sales], FILTER(ALLSELECTED('vcustomers'), RANKX(ALLSELECTED('vcustomers'), [Sales], , DESC) <= _Rank)) RETURN DIVIDE(_CumulativeSales, _TotalSales, BLANK())", "06. Pareto Analysis", "0.0%", "Running cumulative percentage for ABC classification.");

"Done! Measures have been successfully deployed to the DAX table.".Output();
