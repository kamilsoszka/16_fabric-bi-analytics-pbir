// =================================================================================
// SCRIPT 1 (tst): Auto-Create Relationships (one pass, activate immediately)
// Description: Matches *_id / *_key columns across tables and creates single-column
//              relationships, activating only one active path per table pair.
// =================================================================================

int added = 0;

foreach (var table in Model.Tables)
{
    foreach (var col in table.Columns.ToList())
    {
        string suffix = null;
        if (col.Name.EndsWith("_id")) suffix = "_id";
        else if (col.Name.EndsWith("_key")) suffix = "_key";
        else continue;

        string baseName = col.Name.Substring(0, col.Name.Length - suffix.Length).ToLower();

        var candidates = Model.Tables
            .Where(t => t != table
                     && t.Columns.Contains(col.Name)
                     && t.Name.ToLower().Contains(baseName))
            .ToList();

        if (candidates.Count == 0) continue;
        if (candidates.Count > 1)
        {
            Info("Ambiguous match for " + table.Name + "[" + col.Name + "], candidates: " +
                 string.Join(", ", candidates.Select(t => t.Name)) + " - skipped.");
            continue;
        }

        var targetTable = candidates[0];
        var toColumn = targetTable.Columns[col.Name];

        bool exists = Model.Relationships
            .OfType<SingleColumnRelationship>()
            .Any(r =>
                (r.FromColumn == col && r.ToColumn == toColumn) ||
                (r.FromColumn == toColumn && r.ToColumn == col));

        if (exists) continue;

        bool hasActiveBetweenTables = Model.Relationships
            .OfType<SingleColumnRelationship>()
            .Any(r => r.IsActive &&
                ((r.FromColumn.Table == table && r.ToColumn.Table == targetTable) ||
                 (r.FromColumn.Table == targetTable && r.ToColumn.Table == table)));

        try
        {
            var rel = Model.AddRelationship();
            rel.FromColumn = col;
            rel.ToColumn = toColumn;
            rel.IsActive = !hasActiveBetweenTables;
            added++;
            Info((rel.IsActive ? "Active" : "Inactive") + ": " + table.Name + "[" + col.Name + "] -> " + targetTable.Name + "[" + col.Name + "]");
        }
        catch (Exception ex)
        {
            Info("Failed for " + table.Name + "[" + col.Name + "] -> " + targetTable.Name + "[" + col.Name + "]: " + ex.Message);
        }
    }
}

Info("Done. Added " + added + " relationships.");
