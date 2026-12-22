// -----------------------------------------------------------------------------
// SCRIPT 2: Configure Date Table and Hierarchies
// Description: Sorts month/quarter/weekday columns via numeric helpers, creates
//              a "Calendar Hierarchy" (Year -> Quarter -> Month -> Date), and marks
//              'vdates' as the official Date Table (DataCategory="Time", IsKey=true).
//              Additionally sets date format to mm/dd/yyyy and formats
//              year_month, year_quarter, year_week as yyyy-mm, yyyy-qq, yyyy-ww.
// -----------------------------------------------------------------------------
string dateTableName  = "vdates";
string dateColumnName = "full_date";
var dateTable = Model.Tables[dateTableName];

dateTable.Columns["month_name"].SortByColumn      = dateTable.Columns["month_number"];
dateTable.Columns["quarter_name"].SortByColumn    = dateTable.Columns["quarter_number"];
dateTable.Columns["weekday_name"].SortByColumn    = dateTable.Columns["weekday_number"];
dateTable.Columns["year_month"].SortByColumn      = dateTable.Columns["year_month_number"];
dateTable.Columns["year_quarter"].SortByColumn    = dateTable.Columns["year_quarter_number"];
dateTable.Columns["year_week"].SortByColumn       = dateTable.Columns["year_week_number"];

dateTable.Columns["month_number"].IsHidden        = true;
dateTable.Columns["quarter_number"].IsHidden      = true;
dateTable.Columns["weekday_number"].IsHidden      = true;
dateTable.Columns["year_month_number"].IsHidden   = true;
dateTable.Columns["year_quarter_number"].IsHidden = true;
dateTable.Columns["year_week_number"].IsHidden    = true;
dateTable.Columns["date_key"].IsHidden            = true;

// Set date format to mm/dd/yyyy
dateTable.Columns[dateColumnName].FormatString = "mm/dd/yyyy";

// Format additional columns as requested
dateTable.Columns["year_month"].FormatString   = "yyyy-mm";
dateTable.Columns["year_quarter"].FormatString = "yyyy-qq";
dateTable.Columns["year_week"].FormatString    = "yyyy-ww";

if (dateTable.Hierarchies.Contains("Calendar Hierarchy"))
{
    dateTable.Hierarchies["Calendar Hierarchy"].Delete();
}

var hierarchy = dateTable.AddHierarchy("Calendar Hierarchy");
hierarchy.AddLevel(dateTable.Columns["year"]);
hierarchy.AddLevel(dateTable.Columns["quarter_name"]);
hierarchy.AddLevel(dateTable.Columns["month_name"]);
hierarchy.AddLevel(dateTable.Columns[dateColumnName]);

dateTable.DataCategory = "Time";
dateTable.Columns[dateColumnName].IsKey = true;

"'vdates' has been sorted, given a drill-down hierarchy, marked as the official Date Table, date format set to mm/dd/yyyy, and year_month/year_quarter/year_week formatted as yyyy-mm/yyyy-qq/yyyy-ww.".Output();
