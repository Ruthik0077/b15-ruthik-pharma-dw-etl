-- Commercial Pharma MySQL validation

-- BEGIN F1
SELECT CASE WHEN net_sales_amt<1000 THEN '<1K'
            WHEN net_sales_amt<=3000 THEN '1K-3K' ELSE '>3K' END AS band,
 COUNT(*) AS transactions,SUM(trx_qty) AS trx_qty,SUM(nrx_qty) AS nrx_qty,
 ROUND(SUM(gross_sales_amt),2) AS gross_sales,
 ROUND(SUM(discount_amt),2) AS discount,
 ROUND(SUM(net_sales_amt),2) AS net_sales
FROM Fact_Rx_Sales GROUP BY band ORDER BY band;
-- END F1

-- BEGIN F2
WITH expected(rx_id,hcp_id,territory,tier) AS (
 SELECT 'RX-1001','HCP-001','SOUTH-T1','Gold'
 UNION ALL SELECT 'RX-1009','HCP-001','SOUTH-T3','Platinum'
 UNION ALL SELECT 'RX-1011','UNKNOWN','UNASSIGNED','Standard'
)
SELECT f.rx_id AS violation FROM Fact_Rx_Sales f
LEFT JOIN Dim_HCP h ON h.hcp_sk=f.hcp_sk
LEFT JOIN Dim_Product p ON p.product_sk=f.product_sk
WHERE h.hcp_sk IS NULL OR p.product_sk IS NULL
 OR (f.hcp_sk<>-1 AND f.rx_date NOT BETWEEN DATE(h.eff_start_date) AND DATE(h.eff_end_date))
UNION ALL
SELECT e.rx_id FROM expected e
LEFT JOIN Fact_Rx_Sales f ON f.rx_id=e.rx_id
LEFT JOIN Dim_HCP h ON h.hcp_sk=f.hcp_sk
WHERE f.rx_id IS NULL OR h.hcp_id<>e.hcp_id OR h.territory_code<>e.territory OR h.tier<>e.tier
 OR (e.rx_id='RX-1011' AND f.hcp_sk<>-1);
-- END F2

