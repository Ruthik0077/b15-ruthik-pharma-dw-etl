-- MySQL dump 10.13  Distrib 8.0.30, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: pharma_batch15_delivery
-- ------------------------------------------------------
-- Server version	8.0.30

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `control_table`
--

/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `control_table` (
  `table_id` varchar(50) NOT NULL,
  `max_created_date` datetime NOT NULL,
  `max_modified_date` datetime NOT NULL,
  PRIMARY KEY (`table_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `control_table`
--

LOCK TABLES `control_table` WRITE;
/*!40000 ALTER TABLE `control_table` DISABLE KEYS */;
INSERT INTO `control_table` VALUES ('Dim_HCP','2026-12-06 14:00:00','2026-12-06 14:00:00');
/*!40000 ALTER TABLE `control_table` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_hcp`
--

/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_hcp` (
  `hcp_sk` int NOT NULL AUTO_INCREMENT,
  `hcp_id` varchar(20) NOT NULL,
  `npi` varchar(15) NOT NULL,
  `full_name` varchar(100) NOT NULL,
  `specialty` varchar(50) NOT NULL,
  `clinic_city` varchar(50) NOT NULL,
  `territory_code` varchar(20) NOT NULL,
  `tier` varchar(20) NOT NULL,
  `email` varchar(100) NOT NULL,
  `eff_start_date` datetime NOT NULL,
  `eff_end_date` datetime NOT NULL,
  `is_current` tinyint(1) NOT NULL,
  `created_date` datetime NOT NULL,
  `modified_date` datetime NOT NULL,
  `current_hcp_id` varchar(20) GENERATED ALWAYS AS ((case when (`is_current` = 1) then `hcp_id` else NULL end)) STORED /*!80023 INVISIBLE */,
  PRIMARY KEY (`hcp_sk`),
  UNIQUE KEY `ux_hcp_version` (`hcp_id`,`eff_start_date`),
  UNIQUE KEY `ux_hcp_current` (`current_hcp_id`),
  CONSTRAINT `dim_hcp_chk_1` CHECK ((`eff_start_date` <= `eff_end_date`)),
  CONSTRAINT `dim_hcp_chk_2` CHECK ((`is_current` in (0,1)))
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_hcp`
--

LOCK TABLES `dim_hcp` WRITE;
/*!40000 ALTER TABLE `dim_hcp` DISABLE KEYS */;
INSERT INTO `dim_hcp` (`hcp_sk`, `hcp_id`, `npi`, `full_name`, `specialty`, `clinic_city`, `territory_code`, `tier`, `email`, `eff_start_date`, `eff_end_date`, `is_current`, `created_date`, `modified_date`) VALUES (-1,'UNKNOWN','UNKNOWN','UNKNOWN','GENERAL PRACTICE','Unknown','UNASSIGNED','Standard','not_provided@unknown.com','1900-01-01 00:00:00','9999-12-31 23:59:59',1,'1900-01-01 00:00:00','1900-01-01 00:00:00'),(1,'HCP-001','1001001001','Dr. Anil Sharma','CARDIOLOGY','Chennai','SOUTH-T1','Gold','anil.sharma@hospital.com','2026-12-01 09:00:00','2026-12-05 23:59:59',0,'2026-12-01 09:00:00','2026-12-01 09:05:00'),(2,'HCP-002','1001001002','Dr. Priya Nair','ONCOLOGY','Bengaluru','SOUTH-T2','Standard','not_provided@unknown.com','2026-12-01 10:00:00','9999-12-31 23:59:59',1,'2026-12-01 10:00:00','2026-12-01 10:00:00'),(3,'HCP-003','1001001003','Dr. Rajesh Menon','NEUROLOGY','Mumbai','WEST-T1','Silver','rajesh.menon@med.in','2026-12-02 11:00:00','2026-12-05 23:59:59',0,'2026-12-02 11:00:00','2026-12-02 11:00:00'),(4,'HCP-004','1001001004','Dr. Kavita Iyer','PULMONOLOGY','Hyderabad','UNASSIGNED','Bronze','kavita.iyer@clinic.in','2026-12-02 12:30:00','9999-12-31 23:59:59',1,'2026-12-02 12:30:00','2026-12-02 12:30:00'),(5,'HCP-005','1001001005','Dr. Suresh Kumar','ENDOCRINOLOGY','Delhi','NORTH-T1','Gold','suresh.k@care.in','2026-12-03 08:45:00','9999-12-31 23:59:59',1,'2026-12-03 08:45:00','2026-12-03 08:45:00'),(6,'HCP-006','1001001006','Dr. Meera Desai','CARDIOLOGY','Pune','WEST-T2','Silver','meera.desai@heart.in','2026-12-03 14:15:00','9999-12-31 23:59:59',1,'2026-12-03 14:15:00','2026-12-03 14:15:00'),(7,'HCP-007','1001001007','Dr. Arjun Reddy','ONCOLOGY','Chennai','SOUTH-T1','Platinum','arjun@onco.in','2026-12-04 09:20:00','9999-12-31 23:59:59',1,'2026-12-04 09:20:00','2026-12-04 09:20:00'),(8,'HCP-008','1001001008','Dr. Sneha Kulkarni','GENERAL PRACTICE','Bengaluru','SOUTH-T2','Bronze','sneha.k@med.in','2026-12-04 16:00:00','9999-12-31 23:59:59',1,'2026-12-04 16:00:00','2026-12-04 16:00:00'),(9,'HCP-001','1001001001','Dr. Anil Sharma','CARDIOLOGY','Chennai','SOUTH-T3','Platinum','anil.sharma@hospital.com','2026-12-06 00:00:00','9999-12-31 23:59:59',1,'2026-12-01 09:00:00','2026-12-06 10:00:00'),(10,'HCP-003','1001001003','Dr. Rajesh Menon','NEUROLOGY','Mumbai','WEST-T2','Silver','rajesh.menon@med.in','2026-12-06 00:00:00','9999-12-31 23:59:59',1,'2026-12-02 11:00:00','2026-12-06 11:30:00'),(11,'HCP-009','1001001009','Dr. Vikram Bose','CARDIOLOGY','Kolkata','EAST-T1','Silver','vikram.bose@eastmed.in','2026-12-06 00:00:00','9999-12-31 23:59:59',1,'2026-12-06 12:00:00','2026-12-06 12:00:00'),(12,'HCP-010','1001001010','Dr. Ananya Rao','IMMUNOLOGY','Mumbai','WEST-T1','Gold','not_provided@unknown.com','2026-12-06 00:00:00','9999-12-31 23:59:59',1,'2026-12-06 14:00:00','2026-12-06 14:00:00');
/*!40000 ALTER TABLE `dim_hcp` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_product`
--

/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_product` (
  `product_sk` int NOT NULL AUTO_INCREMENT,
  `product_id` varchar(20) NOT NULL,
  `brand_name` varchar(100) NOT NULL,
  `therapeutic_area` varchar(50) NOT NULL,
  `unit_price` decimal(10,2) NOT NULL,
  `rebate_pct` decimal(5,2) NOT NULL,
  `launch_date` date NOT NULL,
  `launch_year` int NOT NULL,
  PRIMARY KEY (`product_sk`),
  UNIQUE KEY `product_id` (`product_id`),
  CONSTRAINT `dim_product_chk_1` CHECK ((`unit_price` > 0)),
  CONSTRAINT `dim_product_chk_2` CHECK ((`rebate_pct` between 0 and 100))
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_product`
--

LOCK TABLES `dim_product` WRITE;
/*!40000 ALTER TABLE `dim_product` DISABLE KEYS */;
INSERT INTO `dim_product` VALUES (1,'PRD-101','Cardioshield Xr','CARDIOLOGY',120.00,10.00,'2022-05-15',2022),(2,'PRD-102','Oncomax Iv','ONCOLOGY',450.00,15.00,'2023-08-01',2023),(3,'PRD-103','Neurocalm 10Mg','NEUROLOGY',85.00,0.00,'2021-11-20',2021),(4,'PRD-104','Respiraclear','PULMONOLOGY',65.00,5.00,'2024-02-10',2024),(5,'PRD-105','Glucobalance','ENDOCRINOLOGY',42.00,8.00,'2020-07-05',2020);
/*!40000 ALTER TABLE `dim_product` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `fact_rx_sales`
--

/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `fact_rx_sales` (
  `rx_id` varchar(20) NOT NULL,
  `rx_date` date NOT NULL,
  `hcp_sk` int NOT NULL,
  `product_sk` int NOT NULL,
  `trx_qty` int NOT NULL,
  `nrx_qty` int NOT NULL,
  `gross_sales_amt` decimal(12,2) NOT NULL,
  `discount_amt` decimal(12,2) NOT NULL,
  `net_sales_amt` decimal(12,2) NOT NULL,
  `nrx_pct` decimal(5,2) NOT NULL,
  PRIMARY KEY (`rx_id`),
  KEY `fk_rx_hcp` (`hcp_sk`),
  KEY `fk_rx_product` (`product_sk`),
  CONSTRAINT `fk_rx_hcp` FOREIGN KEY (`hcp_sk`) REFERENCES `dim_hcp` (`hcp_sk`),
  CONSTRAINT `fk_rx_product` FOREIGN KEY (`product_sk`) REFERENCES `dim_product` (`product_sk`),
  CONSTRAINT `fact_rx_sales_chk_1` CHECK ((`trx_qty` > 0)),
  CONSTRAINT `fact_rx_sales_chk_2` CHECK (((`nrx_qty` > 0) and (`nrx_qty` <= `trx_qty`)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `fact_rx_sales`
--

LOCK TABLES `fact_rx_sales` WRITE;
/*!40000 ALTER TABLE `fact_rx_sales` DISABLE KEYS */;
INSERT INTO `fact_rx_sales` VALUES ('RX-1001','2026-12-01',1,1,20,5,2400.00,240.00,2160.00,25.00),('RX-1002','2026-12-02',2,2,10,3,4500.00,675.00,3825.00,30.00),('RX-1003','2026-12-02',3,3,15,4,1275.00,0.00,1275.00,26.67),('RX-1004','2026-12-03',4,4,25,6,1625.00,81.25,1543.75,24.00),('RX-1005','2026-12-03',5,5,30,10,1260.00,100.80,1159.20,33.33),('RX-1006','2026-12-04',6,1,18,4,2160.00,216.00,1944.00,22.22),('RX-1007','2026-12-04',7,2,12,2,5400.00,810.00,4590.00,16.67),('RX-1008','2026-12-05',8,4,22,5,1430.00,71.50,1358.50,22.73),('RX-1009','2026-12-06',9,1,28,8,3360.00,336.00,3024.00,28.57),('RX-1010','2026-12-06',11,1,14,6,1680.00,168.00,1512.00,42.86),('RX-1011','2026-12-06',-1,2,5,1,2250.00,337.50,1912.50,20.00);
/*!40000 ALTER TABLE `fact_rx_sales` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-21 12:49:36
