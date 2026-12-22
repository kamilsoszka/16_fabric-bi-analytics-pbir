// -----------------------------------------------------------------------------
// SCRIPT 8: Clean Up and Govern Data Model
// Description: Hides ID/Key columns, disables auto-summarization on numeric columns,
//              and hides the fact table 'vsales' from report view.
// -----------------------------------------------------------------------------
foreach (var t in Model.Tables)
{
    foreach (var c in t.Columns)
    {
        if (c.Name.ToLower().EndsWith("_id") || c.Name.ToLower().EndsWith("_key"))
            c.IsHidden = true;
        if (c.DataType == DataType.Double || c.DataType == DataType.Int64 || c.DataType == DataType.Decimal)
            c.SummarizeBy = AggregateFunction.None;
    }
}

if (Model.Tables.Contains("vsales")) { Model.Tables["vsales"].IsHidden = true; }

"The data model has been successfully cleaned up and secured!".Output();
