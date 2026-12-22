-- MySQL 8.0.23+ (InnoDB). Run in the selected database.
CREATE TABLE IF NOT EXISTS Dim_HCP (
 hcp_sk INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
 hcp_id VARCHAR(20) NOT NULL, npi VARCHAR(15) NOT NULL,
 full_name VARCHAR(100) NOT NULL, specialty VARCHAR(50) NOT NULL,
 clinic_city VARCHAR(50) NOT NULL, territory_code VARCHAR(20) NOT NULL,
 tier VARCHAR(20) NOT NULL, email VARCHAR(100) NOT NULL,
 eff_start_date DATETIME NOT NULL, eff_end_date DATETIME NOT NULL,
 is_current BOOLEAN NOT NULL, created_date DATETIME NOT NULL, modified_date DATETIME NOT NULL,
 current_hcp_id VARCHAR(20) GENERATED ALWAYS AS
   (CASE WHEN is_current=1 THEN hcp_id ELSE NULL END) STORED INVISIBLE,
 UNIQUE KEY ux_hcp_current (current_hcp_id),
 UNIQUE KEY ux_hcp_version (hcp_id,eff_start_date),
 CHECK (eff_start_date<=eff_end_date), CHECK (is_current IN (0,1))
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Dim_Product (
 product_sk INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
 product_id VARCHAR(20) NOT NULL UNIQUE, brand_name VARCHAR(100) NOT NULL,
 therapeutic_area VARCHAR(50) NOT NULL, unit_price DECIMAL(10,2) NOT NULL,
 rebate_pct DECIMAL(5,2) NOT NULL, launch_date DATE NOT NULL, launch_year INT NOT NULL,
 CHECK (unit_price>0), CHECK (rebate_pct BETWEEN 0 AND 100)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Fact_Rx_Sales (
 rx_id VARCHAR(20) NOT NULL PRIMARY KEY, rx_date DATE NOT NULL,
 hcp_sk INT NOT NULL, product_sk INT NOT NULL, trx_qty INT NOT NULL, nrx_qty INT NOT NULL,
 gross_sales_amt DECIMAL(12,2) NOT NULL, discount_amt DECIMAL(12,2) NOT NULL,
 net_sales_amt DECIMAL(12,2) NOT NULL, nrx_pct DECIMAL(5,2) NOT NULL,
 CONSTRAINT fk_rx_hcp FOREIGN KEY (hcp_sk) REFERENCES Dim_HCP(hcp_sk),
 CONSTRAINT fk_rx_product FOREIGN KEY (product_sk) REFERENCES Dim_Product(product_sk),
 CHECK (trx_qty>0), CHECK (nrx_qty>0 AND nrx_qty<=trx_qty)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS control_table (
 table_id VARCHAR(50) NOT NULL PRIMARY KEY,
 max_created_date DATETIME NOT NULL, max_modified_date DATETIME NOT NULL
) ENGINE=InnoDB;
