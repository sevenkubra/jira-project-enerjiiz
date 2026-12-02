from pathlib import Path
import openpyxl


def build_insert_sql(xlsx_path: Path, output_sql: Path) -> None:
    wb = openpyxl.load_workbook(xlsx_path)
    ws = wb["Invoices"]

    values_sql = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None:
            continue

        meter_id = int(row[0])
        billing_period = str(row[4]).strip().replace("'", "''")
        consumption_amount = float(row[5])
        total_cost_tl = float(row[6])
        entry_method = str(row[7]).strip().replace("'", "''")
        uploaded_by = int(row[8])

        values_sql.append(
            f"    ({meter_id}, N'{billing_period}', {consumption_amount}, {total_cost_tl}, N'{entry_method}', {uploaded_by})"
        )

    sql_text = f"""USE EnerjiIzDB;
GO

;WITH SeedRows (meter_id, billing_period, consumption_amount, total_cost_tl, entry_method, uploaded_by) AS (
    SELECT v.meter_id, v.billing_period, v.consumption_amount, v.total_cost_tl, v.entry_method, v.uploaded_by
    FROM (
        VALUES
{",\n".join(values_sql)}
    ) AS v(meter_id, billing_period, consumption_amount, total_cost_tl, entry_method, uploaded_by)
)
INSERT INTO dbo.Invoices (
    meter_id,
    billing_period,
    consumption_amount,
    total_cost_tl,
    entry_method,
    uploaded_by
)
SELECT
    s.meter_id,
    s.billing_period,
    s.consumption_amount,
    s.total_cost_tl,
    s.entry_method,
    s.uploaded_by
FROM SeedRows s
WHERE NOT EXISTS (
    SELECT 1
    FROM dbo.Invoices i
    WHERE i.meter_id = s.meter_id
      AND i.billing_period = s.billing_period
);
GO

SELECT COUNT(*) AS total_invoices FROM dbo.Invoices;
SELECT TOP 10 * FROM dbo.Invoices ORDER BY invoice_id;
GO
"""

    output_sql.write_text(sql_text, encoding="utf-8")
    print(f"SQL hazır: {output_sql} ({len(values_sql)} satır)")


if __name__ == "__main__":
    build_insert_sql(Path("data/seed.xlsx"), Path("import_invoices.sql"))