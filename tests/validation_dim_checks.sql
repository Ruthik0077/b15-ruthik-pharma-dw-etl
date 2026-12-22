-- Commercial Pharma MySQL validation

-- BEGIN D1
SELECT COUNT(*) AS total,
 SUM(CASE WHEN is_current=1 AND hcp_sk<>-1 THEN 1 ELSE 0 END) AS active,
 SUM(CASE WHEN is_current=0 THEN 1 ELSE 0 END) AS expired,
 SUM(CASE WHEN hcp_sk=-1 THEN 1 ELSE 0 END) AS unknown_member,
 (SELECT COUNT(*) FROM Dim_Product) AS products,
 SUM(CASE WHEN hcp_sk=-1 OR eff_start_date<'2026-12-06 00:00:00' THEN 1 ELSE 0 END) AS baseline_rows
FROM Dim_HCP;
-- END D1

-- BEGIN D2
SELECT territory_code, is_current, COUNT(*) AS versions
FROM Dim_HCP WHERE hcp_sk<>-1
GROUP BY territory_code,is_current ORDER BY territory_code,is_current;
-- END D2

-- BEGIN D3
SELECT hcp_id,COUNT(*) AS active_versions
FROM Dim_HCP WHERE is_current=1 AND hcp_sk<>-1
GROUP BY hcp_id HAVING COUNT(*)<>1;
-- END D3

-- BEGIN D4
SELECT hcp_id,full_name,specialty,clinic_city,territory_code,tier,email
FROM Dim_HCP
WHERE is_current=1 AND hcp_id IN ('HCP-001','HCP-002','HCP-004')
ORDER BY hcp_id;
-- END D4

-- BEGIN D5
SELECT 'HCP' AS entity, CAST(hcp_sk AS CHAR) AS record_key
FROM Dim_HCP
WHERE hcp_id IS NULL OR trim(hcp_id)='' OR npi IS NULL OR trim(npi)='' OR BINARY npi<>BINARY upper(npi)
 OR full_name IS NULL OR trim(full_name)='' OR specialty IS NULL OR trim(specialty)=''
 OR BINARY specialty<>BINARY upper(specialty) OR clinic_city IS NULL OR trim(clinic_city)=''
 OR territory_code IS NULL OR trim(territory_code)='' OR BINARY territory_code<>BINARY upper(territory_code)
 OR tier IS NULL OR trim(tier)='' OR email IS NULL
 OR email NOT REGEXP '^[^[:space:]@]+@[^[:space:]@.]+([.][^[:space:]@.]+)+$'
 OR instr(email,'@')<2
 OR instr(substr(email,instr(email,'@')+1),'.')<2 OR instr(email,' ')>0 OR BINARY email<>BINARY lower(email)
 OR eff_start_date>eff_end_date OR (is_current=1 AND eff_end_date<>'9999-12-31 23:59:59')
UNION ALL
SELECT 'Product',product_id FROM Dim_Product
WHERE brand_name IS NULL OR trim(brand_name)='' OR therapeutic_area IS NULL
 OR trim(therapeutic_area)='' OR BINARY therapeutic_area<>BINARY upper(therapeutic_area)
 OR unit_price<=0 OR rebate_pct IS NULL OR rebate_pct NOT BETWEEN 0 AND 100
 OR launch_year<>CAST(substr(launch_date,1,4) AS SIGNED);
-- END D5

