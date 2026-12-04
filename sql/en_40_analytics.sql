-- 1. En verimsiz binalar (m2 basina tuketim yogunluguna gore)
SELECT TOP 10
    b.building_id,
    b.building_name,
    b.building_type,
    b.area_sqm,
    b.efficiency_score,
    SUM(i.consumption_amount) AS total_consumption,
    CAST(
        SUM(i.consumption_amount) / NULLIF(b.area_sqm, 0)
        AS DECIMAL(18, 4)
    ) AS consumption_per_sqm,
    SUM(i.total_cost_tl) AS total_cost_tl
FROM Buildings b
JOIN Meters m ON m.building_id = b.building_id
JOIN Invoices i ON i.meter_id = m.meter_id
GROUP BY
    b.building_id,
    b.building_name,
    b.building_type,
    b.area_sqm,
    b.efficiency_score
ORDER BY
    consumption_per_sqm DESC,
    total_consumption DESC;

-- 2. Kurtarilan TL (Anomalies.saved_amount_tl bazli bina ozeti)
SELECT
    b.building_id,
    b.building_name,
    COALESCE(SUM(a.saved_amount_tl), 0) AS saved_amount_tl,
    COALESCE(SUM(i.total_cost_tl), 0) AS total_invoice_cost_tl
FROM Buildings b
LEFT JOIN Meters m ON m.building_id = b.building_id
LEFT JOIN Invoices i ON i.meter_id = m.meter_id
LEFT JOIN Anomalies a ON a.invoice_id = i.invoice_id
GROUP BY
    b.building_id,
    b.building_name
ORDER BY
    saved_amount_tl DESC;
