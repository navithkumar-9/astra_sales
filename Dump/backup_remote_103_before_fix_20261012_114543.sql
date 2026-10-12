-- MySQL dump 10.13  Distrib 8.4.11, for Linux (x86_64)
--
-- Host: 103.114.153.155    Database: astra_sales
-- ------------------------------------------------------
-- Server version	8.0.46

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
-- Table structure for table `auth_group`
--

DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group`
--

LOCK TABLES `auth_group` WRITE;
/*!40000 ALTER TABLE `auth_group` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int DEFAULT NULL,
  `name` varchar(50) DEFAULT NULL,
  `content_type_id` int DEFAULT NULL,
  `codename` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_permission`
--

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',3,'add_permission'),(6,'Can change permission',3,'change_permission'),(7,'Can delete permission',3,'delete_permission'),(8,'Can view permission',3,'view_permission'),(9,'Can add group',2,'add_group'),(10,'Can change group',2,'change_group'),(11,'Can delete group',2,'delete_group'),(12,'Can view group',2,'view_group'),(13,'Can add content type',4,'add_contenttype'),(14,'Can change content type',4,'change_contenttype'),(15,'Can delete content type',4,'delete_contenttype'),(16,'Can view content type',4,'view_contenttype'),(17,'Can add session',5,'add_session'),(18,'Can change session',5,'change_session'),(19,'Can delete session',5,'delete_session'),(20,'Can view session',5,'view_session'),(21,'Can add user',21,'add_user'),(22,'Can change user',21,'change_user'),(23,'Can delete user',21,'delete_user'),(24,'Can view user',21,'view_user'),(25,'Can add customer',7,'add_customer'),(26,'Can change customer',7,'change_customer'),(27,'Can delete customer',7,'delete_customer'),(28,'Can view customer',7,'view_customer'),(29,'Can add division',8,'add_division'),(30,'Can change division',8,'change_division'),(31,'Can delete division',8,'delete_division'),(32,'Can view division',8,'view_division'),(33,'Can add fg',16,'add_fg'),(34,'Can change fg',16,'change_fg'),(35,'Can delete fg',16,'delete_fg'),(36,'Can view fg',16,'view_fg'),(37,'Can add mail',17,'add_mail'),(38,'Can change mail',17,'change_mail'),(39,'Can delete mail',17,'delete_mail'),(40,'Can view mail',17,'view_mail'),(41,'Can add rfq',19,'add_rfq'),(42,'Can change rfq',19,'change_rfq'),(43,'Can delete rfq',19,'delete_rfq'),(44,'Can view rfq',19,'view_rfq'),(45,'Can add sbu',20,'add_sbu'),(46,'Can change sbu',20,'change_sbu'),(47,'Can delete sbu',20,'delete_sbu'),(48,'Can view sbu',20,'view_sbu'),(49,'Can add enquiry',12,'add_enquiry'),(50,'Can change enquiry',12,'change_enquiry'),(51,'Can delete enquiry',12,'delete_enquiry'),(52,'Can view enquiry',12,'view_enquiry'),(53,'Can add enquiry fg detail',14,'add_enquiryfgdetail'),(54,'Can change enquiry fg detail',14,'change_enquiryfgdetail'),(55,'Can delete enquiry fg detail',14,'delete_enquiryfgdetail'),(56,'Can view enquiry fg detail',14,'view_enquiryfgdetail'),(57,'Can add enquiry audit log',13,'add_enquiryauditlog'),(58,'Can change enquiry audit log',13,'change_enquiryauditlog'),(59,'Can delete enquiry audit log',13,'delete_enquiryauditlog'),(60,'Can view enquiry audit log',13,'view_enquiryauditlog'),(61,'Can add activity',6,'add_activity'),(62,'Can change activity',6,'change_activity'),(63,'Can delete activity',6,'delete_activity'),(64,'Can view activity',6,'view_activity'),(65,'Can add export job',15,'add_exportjob'),(66,'Can change export job',15,'change_exportjob'),(67,'Can delete export job',15,'delete_exportjob'),(68,'Can view export job',15,'view_exportjob'),(69,'Can add notification',18,'add_notification'),(70,'Can change notification',18,'change_notification'),(71,'Can delete notification',18,'delete_notification'),(72,'Can view notification',18,'view_notification'),(73,'Can add email log',10,'add_emaillog'),(74,'Can change email log',10,'change_emaillog'),(75,'Can delete email log',10,'delete_emaillog'),(76,'Can view email log',10,'view_emaillog'),(77,'Can add email template',11,'add_emailtemplate'),(78,'Can change email template',11,'change_emailtemplate'),(79,'Can delete email template',11,'delete_emailtemplate'),(80,'Can view email template',11,'view_emailtemplate'),(81,'Can add email campaign',9,'add_emailcampaign'),(82,'Can change email campaign',9,'change_emailcampaign'),(83,'Can delete email campaign',9,'delete_emailcampaign'),(84,'Can view email campaign',9,'view_emailcampaign'),(85,'Can add Blacklisted Token',22,'add_blacklistedtoken'),(86,'Can change Blacklisted Token',22,'change_blacklistedtoken'),(87,'Can delete Blacklisted Token',22,'delete_blacklistedtoken'),(88,'Can view Blacklisted Token',22,'view_blacklistedtoken'),(89,'Can add Outstanding Token',23,'add_outstandingtoken'),(90,'Can change Outstanding Token',23,'change_outstandingtoken'),(91,'Can delete Outstanding Token',23,'delete_outstandingtoken'),(92,'Can view Outstanding Token',23,'view_outstandingtoken'),(93,'Can add import job',24,'add_importjob'),(94,'Can change import job',24,'change_importjob'),(95,'Can delete import job',24,'delete_importjob'),(96,'Can view import job',24,'view_importjob');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_customer`
--

DROP TABLE IF EXISTS `core_customer`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_customer` (
  `id` int DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `name` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_customer`
--

LOCK TABLES `core_customer` WRITE;
/*!40000 ALTER TABLE `core_customer` DISABLE KEYS */;
INSERT INTO `core_customer` VALUES (103,'2026-10-09 07:01:21','2026-10-09 07:01:21','A-THON ALLTERRAIN PVT LTD'),(104,'2026-10-09 07:01:21','2026-10-09 07:01:21','A.D MAVLETIM (MOLD & PRODUCTION) LTD.'),(105,'2026-10-09 07:01:21','2026-10-09 07:01:21','ADA-DRDO'),(106,'2026-10-09 07:01:21','2026-10-09 07:01:21','ADITYA  PRECITECH PVT LTD'),(107,'2026-10-09 07:01:21','2026-10-09 07:01:21','ADITYA PRECITECH LIMITED'),(108,'2026-10-09 07:01:21','2026-10-09 07:01:21','ADOR POWERTRON LIMITED'),(109,'2026-10-09 07:01:21','2026-10-09 07:01:21','ALPHA DESIGN TECHNNOLOGIES'),(110,'2026-10-09 07:01:21','2026-10-09 07:01:21','AMIGOO'),(111,'2026-10-09 07:01:21','2026-10-09 07:01:21','AMIGOO AEROSPACE SOLUTIONS PRIVATE LIMITED'),(112,'2026-10-09 07:01:21','2026-10-09 07:01:21','ANSCER ROBOTICS'),(113,'2026-10-09 07:01:21','2026-10-09 07:01:21','ANSCER ROBOTICS PRIVATE LIMITED'),(114,'2026-10-09 07:01:21','2026-10-09 07:01:21','ANSCER ROBOTICS PVT. LTD'),(115,'2026-10-09 07:01:21','2026-10-09 07:01:21','ARNIR COMMUNICATION LIMITED'),(116,'2026-10-09 07:01:21','2026-10-09 07:01:21','ARNIR COMMUNICATION LTD'),(117,'2026-10-09 07:01:21','2026-10-09 07:01:21','AVISION'),(118,'2026-10-09 07:01:21','2026-10-09 07:01:21','AVISION SYSTEM PRIVATE LIMITED'),(119,'2026-10-09 07:01:21','2026-10-09 07:01:21','AVPL International Pvt. Ltd'),(120,'2026-10-09 07:01:21','2026-10-09 07:01:21','Addictronz India Private Limited'),(121,'2026-10-09 07:01:21','2026-10-09 07:01:21','Addysa Enterprises'),(122,'2026-10-09 07:01:21','2026-10-09 07:01:21','Admati Agencies'),(123,'2026-10-09 07:01:21','2026-10-09 07:01:21','AdvanceTech Controls Pvt Ltd'),(124,'2026-10-09 07:01:21','2026-10-09 07:01:21','Aeronautical Development Agency - DRDO'),(125,'2026-10-09 07:01:21','2026-10-09 07:01:21','Aeronautical Development Establishment'),(126,'2026-10-09 07:01:21','2026-10-09 07:01:21','Ai Airport Services Limited'),(127,'2026-10-09 07:01:21','2026-10-09 07:01:21','Aimtron Electronics Limited'),(128,'2026-10-09 07:01:21','2026-10-09 07:01:21','Aimtron Technologies'),(129,'2026-10-09 07:01:21','2026-10-09 07:01:21','Amara Raja Electronics Limited'),(130,'2026-10-09 07:01:21','2026-10-09 07:01:21','Anthony Roth & Sons Ltd'),(131,'2026-10-09 07:01:21','2026-10-09 07:01:21','Armoured Vehicles Nigam Limited'),(132,'2026-10-09 07:01:21','2026-10-09 07:01:21','Armoured Vehicles Nigam Limited-AVADI'),(133,'2026-10-09 07:01:21','2026-10-09 07:01:21','Asteria Aerospace Limited'),(134,'2026-10-09 07:01:21','2026-10-09 07:01:21','Astra Microwave Products Ltd'),(135,'2026-10-09 07:01:21','2026-10-09 07:01:21','Auma India Private Limited'),(136,'2026-10-09 07:01:21','2026-10-09 07:01:21','Avench Systems Pvt Ltd'),(137,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEAMTRAIL'),(138,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - BANGALORE'),(139,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - BANGALORE - BTV'),(140,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - BANGALORE - EM'),(141,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - BANGALORE - MCE'),(142,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - BANGALORE - MR'),(143,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - BANGALORE - NCS'),(144,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - BANGALORE - NS1'),(145,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - CHENNAI'),(146,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - GHAZIABAD'),(147,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - KOTDWAR'),(148,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEL - PANCHKULA'),(149,'2026-10-09 07:01:21','2026-10-09 07:01:21','BEML Limited'),(150,'2026-10-09 07:01:21','2026-10-09 07:01:21','BHARAT EARTH MOVERS LIMITED (BEML)'),(151,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARAT ELECTRONICS LIMITED-BANGALORE'),(152,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARAT ELECTRONICS LIMITED-CHENNAI'),(153,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARAT ELECTRONICS LIMITED-GHAZIABAD'),(154,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARAT ELECTRONICS LIMITED-PANCHKULA'),(155,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARAT ELECTRONICS LTD-KOTDWARA'),(156,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARAT ELECTRONICS LTD-Machilipatnam'),(157,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH DYNAMICS LIMITED'),(158,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECRONICS LIMITED CHENNAI'),(159,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECTRONIC LIMITED - PANCHKULA'),(160,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECTRONICS LIMITED-BANGALORE'),(161,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECTRONICS LIMITED-CHENNAI'),(162,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECTRONICS LIMITED-GHAZIABAD'),(163,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECTRONICS LIMITED-HYDERABAD'),(164,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECTRONICS LIMITED-KOTDWAR'),(165,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECTRONICS LIMITED-MUMBAI'),(166,'2026-10-09 07:01:22','2026-10-09 07:01:22','BHARATH ELECTRONICS LIMITED-PUNE'),(167,'2026-10-09 07:01:22','2026-10-09 07:01:22','BLUE WORLD TECHNOLOGIES'),(168,'2026-10-09 07:01:22','2026-10-09 07:01:22','BPL MEDICAL TECHNOLOGIES PVT. LTD.'),(169,'2026-10-09 07:01:22','2026-10-09 07:01:22','BPL Medical Technologies Private Limited'),(170,'2026-10-09 07:01:22','2026-10-09 07:01:22','Bharat Dynamics Limited'),(171,'2026-10-09 07:01:22','2026-10-09 07:01:22','Brahmos Aerospace'),(172,'2026-10-09 07:01:22','2026-10-09 07:01:22','Brahmos Aerospace -Hyderabad'),(173,'2026-10-09 07:01:22','2026-10-09 07:01:22','CAFVD'),(174,'2026-10-09 07:01:22','2026-10-09 07:01:22','CAPGEMINI'),(175,'2026-10-09 07:01:22','2026-10-09 07:01:22','CCD INDUS'),(176,'2026-10-09 07:01:22','2026-10-09 07:01:22','CEDRATEC INDIA'),(177,'2026-10-09 07:01:22','2026-10-09 07:01:22','CENTUM ELECTRONICS LIMITED'),(178,'2026-10-09 07:01:22','2026-10-09 07:01:22','CENTUM ELECTRONICS LTD'),(179,'2026-10-09 07:01:22','2026-10-09 07:01:22','CENTUM EMS'),(180,'2026-10-09 07:01:22','2026-10-09 07:01:22','CENTUM T&S'),(181,'2026-10-09 07:01:22','2026-10-09 07:01:22','CENTUM T&S PRIVATE LIMITED'),(182,'2026-10-09 07:01:22','2026-10-09 07:01:22','CHIRANTH INNOVATION'),(183,'2026-10-09 07:01:22','2026-10-09 07:01:22','CIFLUX Electronic Pvt Ltd'),(184,'2026-10-09 07:01:22','2026-10-09 07:01:22','CONTINUOUS LINE TECHNOLOGY LTD'),(185,'2026-10-09 07:01:22','2026-10-09 07:01:22','CRESCENDO WORLDWIDE PVT.LTD'),(186,'2026-10-09 07:01:22','2026-10-09 07:01:22','CUSTIV'),(187,'2026-10-09 07:01:22','2026-10-09 07:01:22','Cable Corp'),(188,'2026-10-09 07:01:22','2026-10-09 07:01:22','Cafe Coffee Day-Indus'),(189,'2026-10-09 07:01:22','2026-10-09 07:01:22','Capgemini Technology Services India Ltd'),(190,'2026-10-09 07:01:22','2026-10-09 07:01:22','Consultant'),(191,'2026-10-09 07:01:22','2026-10-09 07:01:22','CoreEL Technologies'),(192,'2026-10-09 07:01:22','2026-10-09 07:01:22','Cyient DLM Limited'),(193,'2026-10-09 07:01:22','2026-10-09 07:01:22','DECCAN CHARTERS'),(194,'2026-10-09 07:01:22','2026-10-09 07:01:22','DEFSYS INTEGRATED SYSTEMS'),(195,'2026-10-09 07:01:22','2026-10-09 07:01:22','DEHAVILLAND AIRCRAFT OF CANADA LTD'),(196,'2026-10-09 07:01:22','2026-10-09 07:01:22','DIGITAL INSTRUMENTS & CONTROL SYSTEMS'),(197,'2026-10-09 07:01:22','2026-10-09 07:01:22','DRDL'),(198,'2026-10-09 07:01:22','2026-10-09 07:01:22','DRDO-ARDE'),(199,'2026-10-09 07:01:22','2026-10-09 07:01:22','DVID-I TECHSYS'),(200,'2026-10-09 07:01:22','2026-10-09 07:01:22','Data Patterns (India) Limited'),(201,'2026-10-09 07:01:22','2026-10-09 07:01:22','Diaspro Intech Pvt.ltd'),(202,'2026-10-09 07:01:22','2026-10-09 07:01:22','Digital Electronics');
/*!40000 ALTER TABLE `core_customer` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_division`
--

DROP TABLE IF EXISTS `core_division`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_division` (
  `id` int DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `name` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_division`
--

LOCK TABLES `core_division` WRITE;
/*!40000 ALTER TABLE `core_division` DISABLE KEYS */;
INSERT INTO `core_division` VALUES (44,'2026-10-09 07:01:24','2026-10-09 07:01:24','ANTENNA'),(45,'2026-10-09 07:01:24','2026-10-09 07:01:24','ANTHENA'),(46,'2026-10-09 07:01:24','2026-10-09 07:01:24','ARDC'),(47,'2026-10-09 07:01:24','2026-10-09 07:01:24','AVADI'),(48,'2026-10-09 07:01:24','2026-10-09 07:01:24','BENGALURU'),(49,'2026-10-09 07:01:24','2026-10-09 07:01:24','BTV'),(50,'2026-10-09 07:01:24','2026-10-09 07:01:24','CHENNAI'),(51,'2026-10-09 07:01:24','2026-10-09 07:01:24','COIMBATORE'),(52,'2026-10-09 07:01:24','2026-10-09 07:01:24','DEHRADUN'),(53,'2026-10-09 07:01:24','2026-10-09 07:01:24','EM'),(54,'2026-10-09 07:01:24','2026-10-09 07:01:24','GHAZIABAD'),(55,'2026-10-09 07:01:24','2026-10-09 07:01:24','Hosur'),(56,'2026-10-09 07:01:24','2026-10-09 07:01:24','HYDERABAD'),(57,'2026-10-09 07:01:24','2026-10-09 07:01:24','Israel'),(58,'2026-10-09 07:01:24','2026-10-09 07:01:24','Kanpur'),(59,'2026-10-09 07:01:24','2026-10-09 07:01:24','KOLAR'),(60,'2026-10-09 07:01:24','2026-10-09 07:01:24','KOTDWAR'),(61,'2026-10-09 07:01:24','2026-10-09 07:01:24','Land Systems (EW-LS)'),(62,'2026-10-09 07:01:24','2026-10-09 07:01:24','LCA-Tejas'),(63,'2026-10-09 07:01:24','2026-10-09 07:01:24','LUCKNOW'),(64,'2026-10-09 07:01:24','2026-10-09 07:01:24','Machilipatnam'),(65,'2026-10-09 07:01:24','2026-10-09 07:01:24','MCE'),(66,'2026-10-09 07:01:24','2026-10-09 07:01:24','Moradabad'),(67,'2026-10-09 07:01:24','2026-10-09 07:01:24','MR'),(68,'2026-10-09 07:01:24','2026-10-09 07:01:24','MS'),(69,'2026-10-09 07:01:24','2026-10-09 07:01:24','MUMBAI'),(70,'2026-10-09 07:01:24','2026-10-09 07:01:24','Mysore'),(71,'2026-10-09 07:01:24','2026-10-09 07:01:24','N/A'),(72,'2026-10-09 07:01:24','2026-10-09 07:01:24','NASIK'),(73,'2026-10-09 07:01:24','2026-10-09 07:01:24','NCS'),(74,'2026-10-09 07:01:24','2026-10-09 07:01:24','NM4'),(75,'2026-10-09 07:01:24','2026-10-09 07:01:24','NP'),(76,'2026-10-09 07:01:24','2026-10-09 07:01:24','NS1'),(77,'2026-10-09 07:01:24','2026-10-09 07:01:24','NS2'),(78,'2026-10-09 07:01:24','2026-10-09 07:01:24','PALAKKAD'),(79,'2026-10-09 07:01:24','2026-10-09 07:01:24','PANCHKULA'),(80,'2026-10-09 07:01:24','2026-10-09 07:01:24','PDIC'),(81,'2026-10-09 07:01:24','2026-10-09 07:01:24','PUNE'),(82,'2026-10-09 07:01:24','2026-10-09 07:01:24','RADAR'),(83,'2026-10-09 07:01:24','2026-10-09 07:01:24','RADAR PLANT'),(84,'2026-10-09 07:01:24','2026-10-09 07:01:24','RAIGAD'),(85,'2026-10-09 07:01:24','2026-10-09 07:01:24','SCCS'),(86,'2026-10-09 07:01:24','2026-10-09 07:01:24','Talegaon'),(87,'2026-10-09 07:01:24','2026-10-09 07:01:24','Tamil Nadu'),(88,'2026-10-09 07:01:24','2026-10-09 07:01:24','Thiruvananthapuram'),(89,'2026-10-09 07:01:24','2026-10-09 07:01:24','TUMKUR'),(90,'2026-10-09 07:01:24','2026-10-09 07:01:24','UAE'),(91,'2026-10-09 07:01:24','2026-10-09 07:01:24','UK'),(92,'2026-10-09 07:01:24','2026-10-09 07:01:24','USA'),(93,'2026-10-09 07:01:24','2026-10-09 07:01:24','Vadodara');
/*!40000 ALTER TABLE `core_division` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_fg`
--

DROP TABLE IF EXISTS `core_fg`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_fg` (
  `id` int DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `fg_type` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_fg`
--

LOCK TABLES `core_fg` WRITE;
/*!40000 ALTER TABLE `core_fg` DISABLE KEYS */;
INSERT INTO `core_fg` VALUES (3,'2026-10-09 07:01:21','2026-10-09 07:01:21','Cabinet'),(4,'2026-10-09 07:01:21','2026-10-09 07:01:21','Cable Harness');
/*!40000 ALTER TABLE `core_fg` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_mail`
--

DROP TABLE IF EXISTS `core_mail`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_mail` (
  `id` int DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `email` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_mail`
--

LOCK TABLES `core_mail` WRITE;
/*!40000 ALTER TABLE `core_mail` DISABLE KEYS */;
INSERT INTO `core_mail` VALUES (22,'2026-10-09 07:01:24','2026-10-09 07:01:24','anushree@idamtat.in'),(23,'2026-10-09 07:01:24','2026-10-09 07:01:24','arun@trasccon.com'),(24,'2026-10-09 07:01:24','2026-10-09 07:01:24','ashwin.sk@trasccon.com'),(25,'2026-10-09 07:01:24','2026-10-09 07:01:24','babu.a@trasccon.com'),(26,'2026-10-09 07:01:24','2026-10-09 07:01:24','chandrashekar.r@trasccon.com'),(27,'2026-10-09 07:01:24','2026-10-09 07:01:24','customersupport@trasccon.com'),(28,'2026-10-09 07:01:24','2026-10-09 07:01:24','deekshith@trasccon.com'),(29,'2026-10-09 07:01:24','2026-10-09 07:01:24','gopal@trasccon.com'),(30,'2026-10-09 07:01:24','2026-10-09 07:01:24','harish@trasccon.com'),(31,'2026-10-09 07:01:24','2026-10-09 07:01:24','kupendra@trasccon.com'),(32,'2026-10-09 07:01:24','2026-10-09 07:01:24','manoj.kumar@trasccon.com'),(33,'2026-10-09 07:01:24','2026-10-09 07:01:24','mgopal27012001@gmail.com'),(34,'2026-10-09 07:01:24','2026-10-09 07:01:24','nishanth.k@trasccon.com'),(35,'2026-10-09 07:01:24','2026-10-09 07:01:24','prajwal@trasccon.com'),(36,'2026-10-09 07:01:24','2026-10-09 07:01:24','ramalingam@trasccon.com'),(37,'2026-10-09 07:01:25','2026-10-09 07:01:25','rudrappa.mirekar@trasccon.com'),(38,'2026-10-09 07:01:25','2026-10-09 07:01:25','sai@trasccon.com'),(39,'2026-10-09 07:01:25','2026-10-09 07:01:25','sales.pune@trasccon.com'),(40,'2026-10-09 07:01:25','2026-10-09 07:01:25','sridhar@trasccon.com'),(41,'2026-10-09 07:01:25','2026-10-09 07:01:25','vishnu@trasccon.com'),(42,'2026-10-09 07:01:25','2026-10-09 07:01:25','vishwanath.mosale@trasccon.com');
/*!40000 ALTER TABLE `core_mail` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_rfq`
--

DROP TABLE IF EXISTS `core_rfq`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_rfq` (
  `id` int DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `name` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_rfq`
--

LOCK TABLES `core_rfq` WRITE;
/*!40000 ALTER TABLE `core_rfq` DISABLE KEYS */;
INSERT INTO `core_rfq` VALUES (8,'2026-10-09 07:01:21','2026-10-09 07:01:21','BUDGETARY'),(9,'2026-10-09 07:01:21','2026-10-09 07:01:21','Boughtout'),(10,'2026-10-09 07:01:21','2026-10-09 07:01:21','Development'),(11,'2026-10-09 07:01:21','2026-10-09 07:01:21','Hybrid'),(12,'2026-10-09 07:01:21','2026-10-09 07:01:21','Labour'),(13,'2026-10-09 07:01:21','2026-10-09 07:01:21','Mechanical'),(14,'2026-10-09 07:01:21','2026-10-09 07:01:21','Trading');
/*!40000 ALTER TABLE `core_rfq` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_sbu`
--

DROP TABLE IF EXISTS `core_sbu`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_sbu` (
  `id` int DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `name` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_sbu`
--

LOCK TABLES `core_sbu` WRITE;
/*!40000 ALTER TABLE `core_sbu` DISABLE KEYS */;
INSERT INTO `core_sbu` VALUES (5,'2026-10-09 07:01:21','2026-10-09 07:01:21','A'),(6,'2026-10-09 07:01:21','2026-10-09 07:01:21','B'),(7,'2026-10-09 07:01:21','2026-10-09 07:01:21','C'),(8,'2026-10-09 07:01:21','2026-10-09 07:01:21','E');
/*!40000 ALTER TABLE `core_sbu` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_user`
--

DROP TABLE IF EXISTS `core_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_user` (
  `id` int DEFAULT NULL,
  `password` varchar(128) DEFAULT NULL,
  `last_login` varchar(50) DEFAULT NULL,
  `is_superuser` int DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `username` varchar(50) DEFAULT NULL,
  `name` varchar(50) DEFAULT NULL,
  `role` varchar(50) DEFAULT NULL,
  `is_active` int DEFAULT NULL,
  `is_staff` int DEFAULT NULL,
  `date_joined` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_user`
--

LOCK TABLES `core_user` WRITE;
/*!40000 ALTER TABLE `core_user` DISABLE KEYS */;
INSERT INTO `core_user` VALUES (1,'pbkdf2_sha256$1200000$SGBQJPjgvLd4Kiq8nDUXK4$NNSSE8u/xfnjVV5cHpVr7QSyqsrGEqZaos7eF43Fdps=','',1,'2026-10-05 06:33:01','2026-10-09 07:01:27','superadmin','Super Admin','SUPERADMIN',1,1,'2026-10-05 06:33:01'),(2,'pbkdf2_sha256$1200000$BWBEDdMGFJpVjoYCKz2nwG$KLuSQTpclixxwYAe5D+pkEBXj2w6Rz9DdfeKfVX5b8k=','',0,'2026-10-05 06:33:02','2026-10-09 07:01:27','admin','Admin User','ADMIN',1,1,'2026-10-05 06:33:02'),(3,'pbkdf2_sha256$1200000$6GQZ39HI7OOfDO5n9laBtY$r7L6VOh9KmxMmnx25wiilkEuu9ChgAhXc6XJJeccb08=','',0,'2026-10-05 06:33:02','2026-10-09 07:01:28','rfqtracker','RFQ Tracker User','RFQ_TRACKER',1,0,'2026-10-05 06:33:02'),(4,'pbkdf2_sha256$1200000$DwHA5gQNShN1bfzxjkHSv8$vhJZLQc6IWvZ99GEWKZ+1fIGHOzYXrftS1MQRmITGUA=','',0,'2026-10-05 06:33:02','2026-10-09 07:01:28','salesrep','Sales Representative','SALES_REP',1,0,'2026-10-05 06:33:02'),(30,'pbkdf2_sha256$1200000$SYcuydiKzzzDGd4j7QqGzg$rUfsNl4PkoSozcpxzhMBPCS8YnrbeJP5Duw+o9vaFXc=','',0,'2026-10-09 07:01:25','2026-10-09 07:01:25','a_babu','A Babu','SALES_REP',1,0,'2026-10-09 07:01:25'),(31,'pbkdf2_sha256$1200000$bf3AuYy885uKkgNQUlrRjO$HxLdOS+UW3ztbgBQwHkXBarSuCnSngh2k6xdxYkAm9k=','',0,'2026-10-09 07:01:25','2026-10-09 07:01:25','abhishek','Abhishek','SALES_REP',1,0,'2026-10-09 07:01:25'),(32,'pbkdf2_sha256$1200000$WNE2YcBWlCYXKIuCp4r9WG$l3ihZ0NQ5HKvwlqzza2lTOQV4ukcw3vmBADW4eRc8DU=','',0,'2026-10-09 07:01:25','2026-10-09 07:01:25','arun','Arun','SALES_REP',1,0,'2026-10-09 07:01:25'),(33,'pbkdf2_sha256$1200000$XI1RuyjcZlkotFsauUBxWB$XQr80jaz65M6OnC3pQA4t4QTenecncEqDsf62sBzB6k=','',0,'2026-10-09 07:01:25','2026-10-09 07:01:25','ashwin','Ashwin','SALES_REP',1,0,'2026-10-09 07:01:25'),(34,'pbkdf2_sha256$1200000$uOWEGi0obPofYLOf9cyg46$JeYv+RhTG5ap8PSGG4d2AnmrxWddUM7Lva7njK5/YmM=','',0,'2026-10-09 07:01:25','2026-10-09 07:01:25','bala_sai','Bala Sai','SALES_REP',1,0,'2026-10-09 07:01:25'),(35,'pbkdf2_sha256$1200000$b6llqzsE8SLIiBRYFDUjjy$WEPN1eGYuo0I2JtWbWUikeMvukOUujOFWgScvuOFnYU=','',0,'2026-10-09 07:01:25','2026-10-09 07:01:25','chandrashekar','Chandrashekar','SALES_REP',1,0,'2026-10-09 07:01:25'),(36,'pbkdf2_sha256$1200000$4StbIZlTY1Dyge4hdSO8Ye$VUFcejHYAOqmZdWDg7lv+MQ0aUJWIY+kaLQYl/1k0ig=','',0,'2026-10-09 07:01:26','2026-10-09 07:01:26','harish','Harish','SALES_REP',1,0,'2026-10-09 07:01:26'),(37,'pbkdf2_sha256$1200000$2kGRRKS0UG6inrYu1Fa6G3$UQphSvvR5in5BhDjdOTSmtgJsgBhEH/El+KTFzNMAYM=','',0,'2026-10-09 07:01:26','2026-10-09 07:01:26','kupendra','Kupendra','SALES_REP',1,0,'2026-10-09 07:01:26'),(38,'pbkdf2_sha256$1200000$QGvx2y7rf5DAfIaNg5SC8w$ZHI5uC6tGOKQDeoJGqHYyAs0XwOOIy/cO5aQHz4IH6c=','',0,'2026-10-09 07:01:26','2026-10-09 07:01:26','manjunath_yk','Manjunath YK','SALES_REP',1,0,'2026-10-09 07:01:26'),(39,'pbkdf2_sha256$1200000$upXQPbUC9BPneBk37gl7wo$/qjkhJp54SerkMBDHWbmT0dCpA5N/o+m1v/mdE9Mong=','',0,'2026-10-09 07:01:26','2026-10-09 07:01:26','manoj_kumar','Manoj Kumar','SALES_REP',1,0,'2026-10-09 07:01:26'),(40,'pbkdf2_sha256$1200000$pDDrs0qMwGnlysm5xxgKxv$DYPZbhZ3i7YhUU41W0ADiEsdAl3vB0Y+A66gzOMUc9M=','',0,'2026-10-09 07:01:26','2026-10-09 07:01:26','navya','Navya','SALES_REP',1,0,'2026-10-09 07:01:26'),(41,'pbkdf2_sha256$1200000$KCqMzIdPv7LX44gBHNgccx$zNA4JhcpDxRuz7p5soTtn4plwyFWEpgUpnNnq10ZQuU=','',0,'2026-10-09 07:01:26','2026-10-09 07:01:26','nizanthan','Nizanthan','SALES_REP',1,0,'2026-10-09 07:01:26'),(42,'pbkdf2_sha256$1200000$Y3d6yfViB18AIIGeVJh2QO$PksimlAuef3xqRlxW9rnPDyQLkw7PSwvEWcxTCzUwAo=','',0,'2026-10-09 07:01:27','2026-10-09 07:01:27','ponnanna','Ponnanna','SALES_REP',1,0,'2026-10-09 07:01:27'),(43,'pbkdf2_sha256$1200000$UqHP85bHap25TH2yNzJnxm$54xFUF+YlaggqWRVJe8w9modPeri2FsFdowWQcW3oEo=','',0,'2026-10-09 07:01:27','2026-10-09 07:01:27','rudrappa','Rudrappa','SALES_REP',1,0,'2026-10-09 07:01:27'),(44,'pbkdf2_sha256$1200000$E02QhqRzIQj3EuuuwNn63C$RuzlJCan4f4kJDY8VpZtW0SJgQnpkE9dfNssgV+zqz8=','',0,'2026-10-09 07:01:27','2026-10-09 07:01:27','suhaas','Suhaas','SALES_REP',1,0,'2026-10-09 07:01:27'),(45,'pbkdf2_sha256$1200000$Enq2phki6Z0RlCkfRTQPpi$RE7fZZIQAlGPb/NTZAQDyNbVG6gX2CxzNQsEz2X98rI=','',0,'2026-10-09 07:01:27','2026-10-09 07:01:27','surender_singh','Surender Singh','SALES_REP',1,0,'2026-10-09 07:01:27'),(46,'pbkdf2_sha256$1200000$WOTlrRjHkpVwi5DVgSkwB2$DzhGVGp3+WczjwT/6LNcp5xhj4P85HYHxqCAKoFCfxU=','',0,'2026-10-09 07:01:28','2026-10-09 07:01:28','deekshith','Deekshith','RFQ_TRACKER',1,0,'2026-10-09 07:01:28'),(47,'pbkdf2_sha256$1200000$or6cQgE4mfua7rOvAJ9moz$bvYrF3Lor+2cvK2/5BxnJrIyW8tFCkJjrxsPqkK4GvY=','',0,'2026-10-09 07:01:28','2026-10-09 07:01:28','nikitha','Nikitha','RFQ_TRACKER',1,0,'2026-10-09 07:01:28'),(48,'pbkdf2_sha256$1200000$hwXnB3qtJNZonfF3mLq76R$6cn8KlquVs0vduTptxzvsQhcXHzaiIOPbWTtzpOcKws=','',0,'2026-10-09 07:01:28','2026-10-09 07:01:28','divya','Divya','RFQ_TRACKER',1,0,'2026-10-09 07:01:28');
/*!40000 ALTER TABLE `core_user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_user_groups`
--

DROP TABLE IF EXISTS `core_user_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_user_groups` (
  `id` varchar(50) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL,
  `group_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_user_groups`
--

LOCK TABLES `core_user_groups` WRITE;
/*!40000 ALTER TABLE `core_user_groups` DISABLE KEYS */;
/*!40000 ALTER TABLE `core_user_groups` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_user_user_permissions`
--

DROP TABLE IF EXISTS `core_user_user_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_user_user_permissions` (
  `id` varchar(50) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL,
  `permission_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_user_user_permissions`
--

LOCK TABLES `core_user_user_permissions` WRITE;
/*!40000 ALTER TABLE `core_user_user_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `core_user_user_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_admin_log`
--

DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` varchar(50) DEFAULT NULL,
  `action_time` varchar(50) DEFAULT NULL,
  `object_id` varchar(50) DEFAULT NULL,
  `object_repr` varchar(50) DEFAULT NULL,
  `action_flag` varchar(50) DEFAULT NULL,
  `change_message` varchar(50) DEFAULT NULL,
  `content_type_id` varchar(50) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_admin_log`
--

LOCK TABLES `django_admin_log` WRITE;
/*!40000 ALTER TABLE `django_admin_log` DISABLE KEYS */;
/*!40000 ALTER TABLE `django_admin_log` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_content_type`
--

DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int DEFAULT NULL,
  `app_label` varchar(50) DEFAULT NULL,
  `model` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_content_type`
--

LOCK TABLES `django_content_type` WRITE;
/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES (1,'admin','logentry'),(2,'auth','group'),(3,'auth','permission'),(4,'contenttypes','contenttype'),(6,'core','activity'),(7,'core','customer'),(8,'core','division'),(9,'core','emailcampaign'),(10,'core','emaillog'),(11,'core','emailtemplate'),(12,'core','enquiry'),(13,'core','enquiryauditlog'),(14,'core','enquiryfgdetail'),(15,'core','exportjob'),(16,'core','fg'),(24,'core','importjob'),(17,'core','mail'),(18,'core','notification'),(19,'core','rfq'),(20,'core','sbu'),(21,'core','user'),(5,'sessions','session'),(22,'token_blacklist','blacklistedtoken'),(23,'token_blacklist','outstandingtoken');
/*!40000 ALTER TABLE `django_content_type` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_migrations`
--

DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` int DEFAULT NULL,
  `app` varchar(50) DEFAULT NULL,
  `name` varchar(128) DEFAULT NULL,
  `applied` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_migrations`
--

LOCK TABLES `django_migrations` WRITE;
/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES (1,'contenttypes','0001_initial','2026-09-29 08:21:35'),(2,'contenttypes','0002_remove_content_type_name','2026-09-29 08:21:36'),(3,'auth','0001_initial','2026-09-29 08:21:36'),(4,'auth','0002_alter_permission_name_max_length','2026-09-29 08:21:36'),(5,'auth','0003_alter_user_email_max_length','2026-09-29 08:21:36'),(6,'auth','0004_alter_user_username_opts','2026-09-29 08:21:36'),(7,'auth','0005_alter_user_last_login_null','2026-09-29 08:21:36'),(8,'auth','0006_require_contenttypes_0002','2026-09-29 08:21:36'),(9,'auth','0007_alter_validators_add_error_messages','2026-09-29 08:21:36'),(10,'auth','0008_alter_user_username_max_length','2026-09-29 08:21:36'),(11,'auth','0009_alter_user_last_name_max_length','2026-09-29 08:21:36'),(12,'auth','0010_alter_group_name_max_length','2026-09-29 08:21:36'),(13,'auth','0011_update_proxy_permissions','2026-09-29 08:21:36'),(14,'auth','0012_alter_user_first_name_max_length','2026-09-29 08:21:36'),(15,'core','0001_initial','2026-09-29 08:21:37'),(16,'admin','0001_initial','2026-09-29 08:21:37'),(17,'admin','0002_logentry_remove_auto_add','2026-09-29 08:21:37'),(18,'admin','0003_logentry_add_action_flag_choices','2026-09-29 08:21:37'),(19,'core','0002_alter_user_role','2026-09-29 08:21:37'),(20,'core','0003_customer_division_fg_mail_rfq_sbu','2026-09-29 08:21:37'),(21,'core','0004_enquiry_enquiryfgdetail','2026-09-29 08:21:38'),(22,'core','0005_enquiry_clarification_from_cs_and_more','2026-09-29 08:21:39'),(23,'core','0006_enquiry_actual_date_of_engg_enquiry_engg_remarks_and_more','2026-09-29 08:21:39'),(24,'core','0007_enquiry_actual_date_of_costing_and_more','2026-09-29 08:21:40'),(25,'core','0008_enquiry_actual_date_of_sales_enquiry_sales_remarks','2026-09-29 08:21:40'),(26,'core','0009_performance_indexes','2026-09-29 08:21:40'),(27,'core','0010_remove_enquiry_enq_created_at_desc_idx_and_more','2026-09-29 08:21:40'),(28,'core','0011_enquiry_lost_value_enquiry_open_l1_date_and_more','2026-09-29 08:21:41'),(29,'core','0012_alter_enquiry_project_name_alter_enquiry_rfq_no_and_more','2026-09-29 08:21:42'),(30,'core','0013_enquiry_po_document_enquiry_rfq_document','2026-09-29 08:21:42'),(31,'core','0014_enquiry_check_quote_value_non_negative_and_more','2026-09-29 08:21:43'),(32,'core','0015_activity','2026-09-29 08:21:43'),(33,'core','0016_restore_performance_indexes','2026-09-29 08:21:43'),(34,'core','0017_protect_enquiry_references','2026-09-29 08:21:43'),(35,'core','0018_exportjob','2026-09-29 08:21:44'),(36,'core','0019_notification','2026-09-29 08:21:44'),(37,'core','0020_create_email_log','2026-09-29 08:21:44'),(38,'core','0021_add_rfq_aging_fields','2026-09-29 08:21:44'),(39,'core','0022_populate_aging_fields','2026-09-29 08:21:44'),(40,'core','0023_remove_enquiry_check_quote_value_non_negative_and_more','2026-09-29 08:21:45'),(41,'core','0024_rename_core_enquir_status_b0cce9_idx_enq_stat_rep_date_idx_and_more','2026-09-29 08:21:46'),(42,'core','0025_enquiryfgdetail_l1_value_and_more','2026-09-29 08:21:47'),(43,'core','0026_emailtemplate_emaillog_completed_at_and_more','2026-09-29 08:21:49'),(44,'core','0027_emailcampaign_attachment_path','2026-09-29 08:21:49'),(45,'sessions','0001_initial','2026-09-29 08:21:49'),(46,'core','0028_increase_rfq_no_max_length','2026-09-29 08:24:21'),(59,'core','0029_importjob','2026-10-05 06:53:42'),(60,'core','0030_activity_act_enq_created_idx_and_more','2026-10-09 07:35:52'),(NULL,'token_blacklist','0001_initial','2026-10-12 06:11:58.281430'),(NULL,'token_blacklist','0002_outstandingtoken_jti_hex','2026-10-12 06:11:58.328376'),(NULL,'token_blacklist','0003_auto_20171017_2007','2026-10-12 06:11:58.363607'),(NULL,'token_blacklist','0004_auto_20171017_2013','2026-10-12 06:11:58.400815'),(NULL,'token_blacklist','0005_remove_outstandingtoken_jti','2026-10-12 06:11:58.439071'),(NULL,'token_blacklist','0006_auto_20171017_2113','2026-10-12 06:11:58.478349'),(NULL,'token_blacklist','0007_auto_20171017_2214','2026-10-12 06:11:58.515076'),(NULL,'token_blacklist','0008_migrate_to_bigautofield','2026-10-12 06:11:58.548840'),(NULL,'token_blacklist','0010_fix_migrate_to_bigautofield','2026-10-12 06:11:58.585686'),(NULL,'token_blacklist','0011_linearizes_history','2026-10-12 06:11:58.863788'),(NULL,'token_blacklist','0012_alter_outstandingtoken_user','2026-10-12 06:11:58.902728'),(NULL,'token_blacklist','0013_alter_blacklistedtoken_options_and_more','2026-10-12 06:11:58.936453');
/*!40000 ALTER TABLE `django_migrations` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_session`
--

DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(50) DEFAULT NULL,
  `session_data` varchar(50) DEFAULT NULL,
  `expire_date` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_session`
--

LOCK TABLES `django_session` WRITE;
/*!40000 ALTER TABLE `django_session` DISABLE KEYS */;
/*!40000 ALTER TABLE `django_session` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `email_campaigns`
--

DROP TABLE IF EXISTS `email_campaigns`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `email_campaigns` (
  `id` varchar(50) DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `name` varchar(50) DEFAULT NULL,
  `subject` varchar(50) DEFAULT NULL,
  `body_html` varchar(50) DEFAULT NULL,
  `body_text` varchar(50) DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `total_recipients` varchar(50) DEFAULT NULL,
  `sent_count` varchar(50) DEFAULT NULL,
  `failed_count` varchar(50) DEFAULT NULL,
  `scheduled_at` varchar(50) DEFAULT NULL,
  `started_at` varchar(50) DEFAULT NULL,
  `completed_at` varchar(50) DEFAULT NULL,
  `batch_id` varchar(50) DEFAULT NULL,
  `created_by_id` varchar(50) DEFAULT NULL,
  `template_id` varchar(50) DEFAULT NULL,
  `attachment_path` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `email_campaigns`
--

LOCK TABLES `email_campaigns` WRITE;
/*!40000 ALTER TABLE `email_campaigns` DISABLE KEYS */;
/*!40000 ALTER TABLE `email_campaigns` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `email_logs`
--

DROP TABLE IF EXISTS `email_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `email_logs` (
  `id` varchar(50) DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `recipient_email` varchar(50) DEFAULT NULL,
  `subject` varchar(50) DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `batch_id` varchar(50) DEFAULT NULL,
  `queued_at` varchar(50) DEFAULT NULL,
  `sent_at` varchar(50) DEFAULT NULL,
  `retry_count` varchar(50) DEFAULT NULL,
  `failure_reason` varchar(50) DEFAULT NULL,
  `smtp_response` varchar(50) DEFAULT NULL,
  `triggered_by_id` varchar(50) DEFAULT NULL,
  `completed_at` varchar(50) DEFAULT NULL,
  `ip_address` varchar(50) DEFAULT NULL,
  `is_transient_failure` varchar(50) DEFAULT NULL,
  `processing_duration_ms` varchar(50) DEFAULT NULL,
  `provider_message_id` varchar(50) DEFAULT NULL,
  `started_at` varchar(50) DEFAULT NULL,
  `template_name` varchar(50) DEFAULT NULL,
  `worker_id` varchar(50) DEFAULT NULL,
  `campaign_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `email_logs`
--

LOCK TABLES `email_logs` WRITE;
/*!40000 ALTER TABLE `email_logs` DISABLE KEYS */;
/*!40000 ALTER TABLE `email_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `email_templates`
--

DROP TABLE IF EXISTS `email_templates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `email_templates` (
  `id` varchar(50) DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `name` varchar(50) DEFAULT NULL,
  `subject_template` varchar(50) DEFAULT NULL,
  `body_html_template` varchar(50) DEFAULT NULL,
  `body_text_template` varchar(50) DEFAULT NULL,
  `variables_schema` varchar(50) DEFAULT NULL,
  `is_active` varchar(50) DEFAULT NULL,
  `created_by_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `email_templates`
--

LOCK TABLES `email_templates` WRITE;
/*!40000 ALTER TABLE `email_templates` DISABLE KEYS */;
/*!40000 ALTER TABLE `email_templates` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `enquiries`
--

DROP TABLE IF EXISTS `enquiries`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `enquiries` (
  `id` int DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `project_number` varchar(50) DEFAULT NULL,
  `rfq_date` varchar(50) DEFAULT NULL,
  `rfq_no` varchar(128) DEFAULT NULL,
  `project_name` varchar(50) DEFAULT NULL,
  `rfq_due_date` varchar(50) DEFAULT NULL,
  `rfq_due_time` varchar(50) DEFAULT NULL,
  `rfq_assign_date` varchar(50) DEFAULT NULL,
  `customer_id` int DEFAULT NULL,
  `division_id` int DEFAULT NULL,
  `fg_type_id` int DEFAULT NULL,
  `rfq_type_id` int DEFAULT NULL,
  `sales_rep_id` int DEFAULT NULL,
  `sbu_id` int DEFAULT NULL,
  `clarification_from_cs` varchar(50) DEFAULT NULL,
  `clarification_to_cs` varchar(50) DEFAULT NULL,
  `ed_of_costing` varchar(50) DEFAULT NULL,
  `ed_of_engg` varchar(50) DEFAULT NULL,
  `ed_of_sales` varchar(50) DEFAULT NULL,
  `remarks` varchar(128) DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `actual_date_of_engg` varchar(50) DEFAULT NULL,
  `engg_remarks` varchar(50) DEFAULT NULL,
  `actual_date_of_costing` varchar(50) DEFAULT NULL,
  `costing_remarks` varchar(50) DEFAULT NULL,
  `actual_date_of_sales` varchar(50) DEFAULT NULL,
  `sales_remarks` varchar(50) DEFAULT NULL,
  `lost_value` double DEFAULT NULL,
  `open_l1_date` varchar(50) DEFAULT NULL,
  `open_l1_value` double DEFAULT NULL,
  `po_no` varchar(128) DEFAULT NULL,
  `po_receipt_date` varchar(50) DEFAULT NULL,
  `po_value` double DEFAULT NULL,
  `quote_date` varchar(50) DEFAULT NULL,
  `quote_value` double DEFAULT NULL,
  `po_document` varchar(50) DEFAULT NULL,
  `rfq_document` varchar(50) DEFAULT NULL,
  `enquiry_aging` int DEFAULT NULL,
  `quote_submission_aging` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `enquiries`
--

LOCK TABLES `enquiries` WRITE;
/*!40000 ALTER TABLE `enquiries` DISABLE KEYS */;
INSERT INTO `enquiries` VALUES (39,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2376','2024-08-08','7000460168','TISPL-2376','2024-08-13','10:30:00','2024-08-12',160,73,4,9,36,6,'','','','','','Quoted','Won','2024-08-09','','2024-08-12','','','',43200,'',108204,'4000486223','2024-10-08',106044,'2024-08-16',153588,'','',8,''),(40,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2377','2024-08-09','7000461191','TISPL-2377','2024-08-17','13:00:00','2024-08-12',160,73,4,9,36,6,'','','','','','Quoted','Lost','2024-08-10','','2024-08-12','','','',488937.69,'',NULL,'','',NULL,'2024-08-16',488937.69,'','',7,''),(41,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2215','2024-06-10','7000461223','TISPL-2215','2024-08-16','10:30:00','2024-08-12',160,67,4,9,36,6,'','','','','','we are not-L1','Lost','2024-07-17','','2024-08-03','','','',413396.08,'',NULL,'','',NULL,'2024-08-16',413396.08,'','',67,''),(42,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2382','2024-08-12','7000461733','TISPL-2382','2024-08-19','23:00:00','2024-08-12',162,71,3,9,36,6,'','','2024-08-30','2024-08-12','','Quoted','Won','2024-08-12','','2024-08-31','','','',NULL,'',1020000,'4300033606','2024-09-30',1020000,'2024-08-23',1020000,'','',11,''),(43,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2278','2024-07-02','7000451013','N/A','2024-07-08','13:10:00','2024-07-02',160,73,4,9,36,6,'','','','','','Quoted','Lost','2024-07-10','','2024-07-14','','','',996291,'',NULL,'','',NULL,'2024-07-08',996291,'','',6,''),(44,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2279','2024-07-02','7000450870','N/A','2024-07-27','13:10:00','2024-07-02',160,65,4,9,36,6,'','','2024-08-26','2024-07-02','','Quoted','Won','2024-08-05','','2024-08-27','','','',NULL,'',536403,'4000489158','2024-10-24',536403,'2024-08-30',1437839,'','',59,''),(45,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2280','2024-07-02','7000451927','N/A','2024-07-08','13:10:00','2024-07-02',160,73,4,9,36,6,'','','2024-07-07','2024-07-02','','Enquiry date 02-07-24 (L1 is N/A)','Lost','2024-07-05','','2024-07-19','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(46,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2282','2024-07-02','7000451271','N/A','2024-07-08','14:00:00','2024-07-02',160,53,3,9,36,6,'','','2024-07-10','2024-07-02','','Bid deleted (customer)','Regretted','2024-07-02','','2024-07-10','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(47,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2283','2024-07-02','7000451696','N/A','2024-07-05','10:05:00','2024-07-02',160,67,4,9,36,6,'','','2024-07-06','2024-07-02','','Awaited Clarification','Regretted','2024-07-05','','2024-07-16','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(48,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2285','2024-07-03','RFQ/TASL/SCM/RMS/EM26','N/A','2024-07-10','18:00:00','2024-07-03',350,71,4,9,36,6,'','','2024-07-06','2024-07-02','','Quoted','Quote Submitted','2024-07-03','','2024-07-15','','','',NULL,'',NULL,'','',NULL,'2024-07-15',NULL,'','',12,''),(49,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2286','2024-07-03','7000450891','N/A','2024-07-12','13:10:00','2024-07-03',160,65,4,9,36,6,'','','2024-07-08','2024-07-03','','Quoted','Won','2024-07-06','','2024-07-13','','','',NULL,'',NULL,'4000476307','2024-08-21',263824,'2024-07-23',263824,'','',20,''),(50,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2287','2024-07-03','7000450872','N/A','2024-07-10','13:10:00','2024-07-03',160,65,4,9,36,6,'','','2024-08-06','2024-08-03','','Not feasibility','Regretted','2024-07-03','','2024-08-19','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(51,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2288','2024-07-03','Request for budgetary quotation','N/A','2024-07-10','18:00:00','2024-07-03',160,53,4,9,36,6,'','','2024-08-09','2024-08-03','','Budgetary','Lost','2024-08-08','','2024-08-19','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(52,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2290','2024-07-04','7000452721','N/A','2024-07-13','11:00:00','2024-07-04',160,49,4,9,36,6,'','','2024-07-12','2024-07-04','','Quoted','Open - L1','2024-07-11','','2024-07-19','','','',NULL,'',2670140,'','',NULL,'2024-07-17',2670140,'','',13,''),(53,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2291','2024-07-04','7000452737','N/A','2024-07-13','11:00:00','2024-07-04',160,49,4,9,36,6,'','','2024-07-11','2024-07-04','','Quoted','Won','2024-07-08','','2024-07-12','','','',NULL,'',3029600,'4300033515 , 4300033516','',3029600,'2024-10-17',3081176,'','',105,''),(54,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2292','2024-07-04','7000452695','N/A','2024-07-10','14:00:00','2024-07-04',160,49,3,9,36,6,'','','2024-07-11','2024-07-04','','Quoted','Won','2024-07-11','','2024-07-12','','','',NULL,'',NULL,'4300033521,4300033522','2024-09-06',8324950,'2024-10-17',8463727,'','',105,''),(55,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2295','2024-07-05','7000451015','N/A','2024-07-08','13:10:00','2024-07-05',160,73,3,9,36,6,'','','2024-08-12','2024-07-04','','L1 details are not available','Lost','2024-07-11','','2024-08-19','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(56,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2296','2024-07-05','7000453051','N/A','2024-07-11','10:05:00','2024-07-05',160,67,4,9,36,6,'','','2024-08-22','2024-08-05','','Clarification not received from customer','Regretted','2024-08-05','','2024-08-23','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(57,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2298','2024-07-05','7000450818','N/A','2024-07-16','13:10:00','2024-07-05',160,73,4,9,36,6,'','','2024-07-18','2024-07-05','','Bid deleted','Regretted','2024-07-10','','2024-08-29','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(58,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2301','2024-07-09','7000453461','N/A','2024-07-15','10:00:00','2024-07-09',160,75,4,9,36,6,'','','2024-08-16','2024-07-09','','L1 details are not available from (customer)','Regretted','2024-07-09','','2024-08-18','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(59,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2303','2024-07-10','7000454003','N/A','2024-07-18','17:00:00','2024-07-10',160,71,4,9,36,6,'','','2024-07-16','2024-07-10','','Quoted','Won','2024-07-10','','2024-07-17','','','',1603390.57,'',588271,'4000474635','2024-07-29',588271,'2024-07-17',2197603.87,'','',7,''),(60,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2304','2024-07-10','7000453918','N/A','2024-07-20','14:00:00','2024-07-10',160,76,3,9,36,6,'','','2024-07-17','2024-07-10','','Quoted','Won','2024-07-10','','2024-07-23','','','',NULL,'',2744256,'4000475760','2024-08-21',2744256,'2024-07-23',357924,'','',13,''),(61,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2307','2024-07-10','7000454071','N/A','2024-07-17','10:05:00','2024-07-10',160,67,4,9,36,6,'','','2024-07-18','2024-07-10','','Sales to quote/Exstention not received from customer','Regretted','2024-07-10','','2024-07-25','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(62,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2311','2024-07-12','7000454439','N/A','2024-08-23','17:00:00','2024-07-12',160,71,3,9,36,6,'','','2024-08-18','2024-07-12','','Quoted','Lost','2024-07-12','','2024-08-26','','','',12159470,'',NULL,'','',NULL,'2024-08-26',12159470,'','',45,''),(63,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2312','2024-07-12','7000454524','N/A','2024-08-09','17:00:00','2024-07-12',160,71,4,9,36,6,'','','2025-02-12','2025-02-04','','po received','Won','2025-02-04','','2025-02-12','','','',NULL,'',NULL,'4000481846','2024-09-11',634912,'2024-08-28',2539648,'','',47,''),(64,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2315','2024-07-15','7000454994','N/A','2024-07-23','14:00:00','2024-07-15',160,49,4,9,36,6,'','','2024-07-19','2024-07-15','','Quoted','Lost','2024-07-15','','2024-08-24','','','',32200,'',NULL,'','',NULL,'2024-07-23',32200,'','',8,''),(65,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2320','2024-07-17','7000465558','N/A','2024-09-04','14:00:00','2024-07-17',160,76,3,9,36,6,'','','2024-09-06','2024-07-17','','Quoted','Won','2024-09-04','','2024-09-09','','','',NULL,'',356565,'4300033790','2024-10-25',167589,'2024-08-07',356571.17,'','',21,''),(66,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2321','2024-07-17','RFQ110724 - RFQ for Cable - Urgent  -Trascon','N/A','2024-07-19','18:00:00','2024-07-17',350,71,4,9,36,6,'','','2024-07-19','2024-07-17','','Quoted','Quote Submitted','2024-07-17','','2024-07-19','','','',NULL,'',NULL,'','',NULL,'2024-07-22',NULL,'','',5,''),(67,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2322','2024-07-18','7000455726','N/A','2024-07-23','10:05:00','2024-07-18',160,67,3,9,36,6,'','','2024-07-23','2024-07-18','','FIM quantity and RFQ material consumption quantity is not matching','Regretted','2024-07-18','','2024-07-23','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(68,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2323','2024-07-18','7000455725','N/A','2024-07-23','10:05:00','2024-07-18',160,67,3,9,36,6,'','','2024-07-22','2024-07-18','','FIM quantity and RFQ material consumption quantity is not matching','Regretted','2024-07-20','','2024-07-23','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(69,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2325','2024-07-18','7000455589','N/A','2024-07-24','10:05:00','2024-07-18',160,67,4,9,36,6,'','','2024-07-23','2024-07-18','','Not fiesable only PCB Assembly','Regretted','2024-07-18','','2024-07-24','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(70,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2326','2024-07-18','7000456249','N/A','2024-07-25','14:00:00','2024-07-18',160,76,3,9,36,6,'','','2024-07-25','2024-07-18','','Quoted','Won','2024-07-24','','2024-07-31','','','',NULL,'',768000,'4300033553','2024-09-28',768000,'2024-08-01',768000,'','',14,''),(71,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2327','2024-07-19','7000469311','N/A','2024-09-20','14:00:00','2024-07-19',160,76,3,9,36,6,'','','2024-09-19','2024-09-10','','Quoted','Won','2024-09-13','','2024-09-19','','','',1050750,'',12086415,'4300033983','2024-12-16',12955020,'2024-10-01',13137165,'','',74,''),(72,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2329','2024-07-19','Request for budgetary quotation','N/A','2024-07-25','18:00:00','2024-07-19',160,73,4,9,36,6,'','','2024-07-23','2024-07-19','','Budgetary','Lost','2024-07-20','','2024-07-23','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(73,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2330','2024-07-19','Request for budgetary quotation','N/A','2024-07-25','18:00:00','2024-07-19',160,73,4,9,36,6,'','','2024-07-23','2024-07-19','','Budgetary','Lost','2024-08-20','','2024-07-23','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(74,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2331','2024-07-19','Request for budgetary quotation','N/A','2024-07-25','18:00:00','2024-07-19',160,73,4,9,36,6,'','','2024-07-23','2024-07-19','','Budgetary','Lost','2024-07-20','','2024-07-23','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(75,'2026-10-09 07:01:28','2026-10-09 07:01:28','TISPL-2341','2024-07-22','7000456924','N/A','2024-08-02','13:10:00','2024-07-22',160,73,4,9,36,6,'','','2024-07-23','2024-07-22','','L1 details are not available from (customer)','Lost','2024-07-22','','2024-08-24','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(76,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2343','2024-07-23','RFQ/TASL/SCM/RMS/BD-P bidding purpose','N/A','2024-07-30','18:00:00','2024-07-23',350,71,4,9,36,6,'','','2024-08-28','2024-07-23','','Quoted','Quote Submitted','2024-07-25','','2024-08-29','','','',NULL,'',NULL,'','',NULL,'2024-08-29',NULL,'','',37,''),(77,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2346','2024-07-23','7000457011','N/A','2024-08-02','13:10:00','2024-07-23',160,73,4,9,36,6,'','','2024-07-27','2024-07-23','','L1 details are not available from (customer)','Lost','2024-07-25','','2024-07-30','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(78,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2347','2024-07-23','7000456987','N/A','2024-08-02','13:10:00','2024-07-23',160,73,4,9,36,6,'','','2024-07-27','2024-07-23','','L1 details are not available from (customer)','Lost','2024-08-25','','2024-08-02','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(79,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2348','2024-07-23','7000457293','N/A','2024-07-30','10:05:00','2024-07-23',160,67,3,9,36,6,'','','2024-07-27','2024-07-23','','Bid withdrawn (Customer)','Regretted','2024-07-26','','2024-07-27','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(80,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2349','2024-07-24','7000457533','N/A','2024-08-02','14:00:00','2024-07-24',160,76,3,12,36,6,'','','2024-07-29','2024-07-24','','Awaited Clarification','Regretted','2024-07-24','','2024-08-01','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(81,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2350','2024-07-25','7000457633','N/A','2024-08-01','13:10:00','2024-07-25',160,73,4,9,36,6,'','','2024-07-25','2024-07-25','','Bid withdrawn from customer','Regretted','2024-07-25','','2024-07-25','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(82,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2352','2024-07-26','7000457694','N/A','2024-08-02','13:10:00','2024-07-26',160,73,4,9,36,6,'','','2024-07-28','2024-07-26','','L1 details are not available from (customer)','Lost','2024-07-27','','2024-08-02','','','',NULL,'',NULL,'','',NULL,'2024-08-30',NULL,'','',35,''),(83,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2354','2024-07-27','7000458211','N/A','2024-09-06','13:15:00','2024-07-27',160,73,4,9,36,6,'','','2024-08-16','2024-07-29','','Not feasibility','Regretted','2024-08-09','','2024-09-05','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(84,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2356','2024-07-29','7000458420','N/A','2024-08-08','14:00:00','2024-07-29',160,76,3,9,36,6,'','','2024-08-21','2024-07-29','','Clarification not received from customer','Regretted','2024-08-03','','2024-08-22','','','',NULL,'',NULL,'','',NULL,'2024-08-22',NULL,'','',24,''),(85,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2357','2024-07-29','7000458425','N/A','2024-08-08','14:00:00','2024-07-29',160,76,3,9,36,6,'','','2024-08-21','2024-07-29','','L1 details are not available from (customer)','Lost','2024-08-05','','2024-08-22','','','',NULL,'',NULL,'','',NULL,'2024-08-22',NULL,'','',24,''),(86,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2358','2024-07-29','7000458436','N/A','2024-08-08','14:00:00','2024-07-29',160,76,3,9,36,6,'','','2024-08-13','2024-07-27','','Re work /Clarification/Bid is deleted','Regretted','2024-08-09','','2024-08-13','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(87,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2372','2024-08-07','RFQ/TASL/SCM/RMS/ EM50','N/A','2024-08-14','18:00:00','2024-08-07',350,71,4,9,36,6,'','','2024-08-12','2024-08-07','','Quoted','Quote Submitted','2024-08-08','','2024-08-12','','','',NULL,'',NULL,'','',NULL,'2024-08-26',14532,'','',19,''),(88,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2380','2024-08-12','FW: RFQ/C295/Linklooms/Trasccon!','N/A','2024-08-19','18:00:00','2024-08-12',350,71,4,9,36,6,'','','2024-08-29','2024-08-12','','Quoted','Quote Submitted','2024-08-12','','2024-08-29','','','',NULL,'',NULL,'','',NULL,'2024-09-04',NULL,'','',23,''),(89,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2383','2024-08-12','7000461780','N/A','2024-10-04','15:00:00','2024-08-12',158,71,4,9,36,6,'','','2024-10-16','2024-08-12','','Bid  withdrawn from customer','Regretted','2024-08-13','','2024-10-16','','','',NULL,'',NULL,'','',NULL,'2025-04-18',NULL,'','',249,''),(90,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2384','2024-08-13','7000461584','TISPL-2384','2024-08-19','14:00:00','2024-08-14',160,76,4,9,36,6,'','','2024-08-23','2024-08-13','','Quoted','Won','2024-08-13','','2024-08-24','','','',216539.66,'',653565.55,'4000483999','2024-10-25',992744,'2024-08-26',870105.21,'','',13,''),(91,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2386','2024-08-13','7000461978','TISPL-2386','2024-09-06','13:10:00','2024-08-14',160,73,4,9,36,6,'','','2024-08-29','2024-08-13','','Quoted','Lost','2024-08-16','','2024-08-30','','','',936614.54,'',NULL,'','',NULL,'2024-08-23',936614.54,'','',10,''),(92,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2387','2024-08-13','7000461896','TISPL-2387','2024-08-20','23:00:00','2024-08-14',162,71,4,9,36,6,'','','2024-08-17','2024-08-13','','Quoted','Lost','2024-08-16','','2024-08-17','','','',19484.66,'',NULL,'','',NULL,'2024-08-27',19484.66,'','',14,''),(93,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2385','2024-08-13','FW: TE00312','TISPL-2385','2024-08-20','18:00:00','2024-08-14',361,71,4,9,44,8,'','','2024-08-17','2024-08-13','','TBD- Commercials','On Hold','2024-08-13','','2024-08-20','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(94,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2281','2024-07-02','DeHavilland DHC-515 Request for Quotation (RFQ) - Trasccon','TISPL-2281','2024-07-10','18:00:00','2024-07-02',195,71,4,9,44,8,'','','2024-09-11','2024-08-02','','Awaited Clarification','On Hold','2024-08-20','','2024-09-18','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(95,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2284','2024-07-03','Internal & External Cable requirement','TISPL-2284','2024-07-10','18:00:00','2024-07-03',357,71,4,9,32,8,'','','2024-08-06','2024-07-02','','Quoted','Quote Submitted','2024-07-05','','2024-07-14','','','',NULL,'',NULL,'','',NULL,'2024-08-03',NULL,'','',31,''),(96,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2289','2024-07-04','Cable with 7 core spiral cable','TISPL-2289','2024-07-11','18:00:00','2024-07-04',115,71,4,9,32,5,'','','2024-08-08','2024-08-03','','Quoted','Quote Submitted','2024-08-04','','2024-08-09','','','',NULL,'',NULL,'','',NULL,'2024-07-15',NULL,'','',11,''),(97,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2293','2024-07-04','RFQ - 20200967200','TISPL-2293','2024-07-11','18:00:00','2024-07-04',220,71,4,9,32,5,'','','2024-07-08','2024-07-04','','Quoted','Won','2024-07-04','','2024-07-08','','','',NULL,'',NULL,'PO24001210','2024-07-15',56313.84,'2024-07-01',56313.84,'','',0,''),(98,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2299','2024-07-08','RFP - Shover Galim','TISPL-2299','2024-07-15','18:00:00','2024-07-08',247,71,4,9,32,5,'','','2024-07-09','2024-07-08','','Quoted','Quote Submitted','2024-07-09','','2024-07-16','','','',NULL,'',NULL,'','',NULL,'2024-09-04',NULL,'','',58,''),(99,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2305','2024-07-10','RFQ : Centum E & S ||','TISPL-2305','2024-07-17','18:00:00','2024-07-10',178,71,4,9,32,8,'','','2024-07-13','2024-07-10','','Quoted','Quote Submitted','2024-07-10','','2024-07-15','','','',NULL,'',NULL,'','',NULL,'2024-07-22',NULL,'','',12,''),(100,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2306','2024-07-10','RFQ : Centum E & S ||','TISPL-2306','2024-07-17','18:00:00','2024-07-10',178,71,4,9,32,8,'','','2024-11-26','2024-11-22','','PO recieved','Won','2024-11-22','','2024-11-29','','','',NULL,'',NULL,'','2025-03-21',39200,'2024-12-11',10231.64,'','',154,''),(101,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2308','2024-07-11','PTL conversions','TISPL-2308','2024-07-18','18:00:00','2024-07-11',115,71,4,9,32,8,'','','2024-07-19','2024-07-11','','PO recieved','Won','2024-07-11','','2024-07-20','','','',NULL,'',NULL,'','2024-09-10',702893.8,'',NULL,'','',NULL,''),(102,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2310','2024-07-11','PTL conversions','TISPL-2310','2024-12-18','18:00:00','2024-07-11',115,71,4,9,32,8,'','','2024-12-12','2024-12-11','','Quoted','Quote Submitted','2024-12-11','','2024-12-14','','','',NULL,'',NULL,'','',NULL,'2024-12-17',NULL,'','',159,''),(103,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2313','2024-07-12','RFI & RFQ-9METER CABLE HARNESS(25 SETS)','TISPL-2313','2024-07-20','18:00:00','2024-07-12',317,71,4,12,32,8,'','','2024-08-21','2024-07-13','','Awaited Clarification','On Hold','2024-07-13','','2024-08-24','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(104,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2318','2024-07-16','Bluebird - RFQ','TISPL-2318','2024-07-23','18:00:00','2024-07-16',115,71,4,9,32,8,'','','2024-11-23','2024-07-15','','Quoted','Won','2024-07-15','','2024-11-23','','','',NULL,'',NULL,'','2024-10-09',113544,'2024-11-06',390266,'','',113,''),(105,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2319','2024-07-16','SFO RFQ - CARRIER - CWH - TRASCCON','TISPL-2319','2024-07-23','18:00:00','2024-07-16',332,71,4,9,32,8,'','','2024-08-08','2024-07-16','','New data pack will be shared','On Hold','2024-07-16','','2024-08-14','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(106,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2328','2024-07-19','RFQ : CE-005421 - Thales - AVS - T & S','TISPL-2328','2024-07-26','18:00:00','2024-07-16',178,71,4,9,32,8,'','','2025-01-31','2025-01-21','','Quoted','Quote Submitted','2025-01-21','','2025-01-31','','','',NULL,'',NULL,'','',NULL,'2024-08-23',3554862,'','',35,''),(107,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2332','2024-07-20','Fwd:ÿRFQ - M','TISPL-2332','2024-07-27','18:00:00','2024-07-20',182,71,4,9,44,8,'','','2024-07-23','2024-07-19','','Trading Recevied','Regretted','2024-07-20','','2024-07-23','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(108,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2334','2024-07-22','ZIV AV TECHNOLOGIES- order number PO220314','TISPL-2334','2024-07-29','18:00:00','2024-07-22',386,71,4,9,32,8,'','','2024-07-25','2024-07-22','','Sales to confirm/ Regretted By Sales (10-08-2024)','Regretted','2024-07-23','','2024-07-26','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(109,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2335','2024-07-22','RFQ : DMRC and CMRL','TISPL-2335','2024-07-29','18:00:00','2024-07-22',178,71,4,12,32,8,'','','2024-07-25','2024-07-22','','Quoted','Won','2024-07-24','','2024-08-03','','','',NULL,'',NULL,'ESO240020,ESO240022,ESO240026','2024-08-26',53940,'2024-07-27',14500,'','',5,''),(110,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2336','2024-07-22','FW: Reg. Quotation','TISPL-2336','2024-07-29','18:00:00','2024-07-22',118,71,3,9,43,8,'','','2024-07-23','2024-07-22','','Quoted','Quote Submitted','2024-07-22','','2024-08-03','','','',NULL,'',NULL,'','',NULL,'2024-09-04',NULL,'','',44,''),(111,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2337','2024-07-22','FW: RFQ-0724#02','TISPL-2337','2024-07-29','18:00:00','2024-07-22',243,71,4,9,44,8,'','','2024-07-25','2024-07-22','','Quoted','Quote Submitted','2024-07-23','','2024-07-26','','','',NULL,'',NULL,'','',NULL,'2024-07-30',NULL,'','',8,''),(112,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2338','2024-07-22','Planned orders- Trasccon Interconnection System P L','TISPL-2338','2024-07-29','18:00:00','2024-07-22',178,71,4,9,32,8,'','','2024-07-27','2024-07-22','','Quoted','Won','2024-07-25','','2024-08-02','','','',NULL,'',NULL,'ERM244076-ERM244789-ERM245259-ERM245829-ERM245504-ERM244674-ERM245033','2024-11-06',5898225.43,'2024-08-03',22481,'','',12,''),(113,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2345','2024-07-23','FW: RFQ - M','TISPL-2345','2024-07-23','18:00:00','2024-07-23',182,71,4,9,44,8,'','','2024-07-26','2024-07-23','','Clarification/LOA requried','On Hold','2024-07-24','','2024-07-27','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(114,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2351','2024-07-26','CE-005282 Adetel REM -QMS-QUO-905| Trasscon','TISPL-2351','2024-08-02','18:00:00','2024-07-26',178,71,4,9,32,8,'','','2024-07-28','2024-07-26','','Quoted','Quote Submitted','2024-07-26','','2024-08-01','','','',NULL,'',NULL,'','',NULL,'2024-09-10',7120,'','',46,''),(115,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2353','2024-07-26','CE-005428 - Thales AVS- IFE -\'ODC - ESU, Rack','TISPL-2353','2024-08-02','18:00:00','2024-07-26',178,71,4,9,32,8,'','','2024-08-01','2024-07-26','','Awaited Clarification','On Hold','2024-07-26','','2024-08-02','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(116,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2355','2024-07-27','RE: Plasan','TISPL-2355','2024-08-03','18:00:00','2024-07-27',115,71,4,9,32,5,'','','2024-07-29','2024-07-27','','Quoted','Won','2024-07-29','','2024-08-03','','','',NULL,'',NULL,'IPOA.24000531','2024-09-12',696883.77,'2024-08-10',696883.77,'','',14,''),(117,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2359','2024-07-29','RFQ : LAM research- 4','TISPL-2359','2024-08-05','18:00:00','2024-07-29',178,71,4,12,32,8,'','','','2024-07-29','','Quoted','Won','2024-07-29','','2024-08-03','','','',NULL,'',NULL,'ESO240035','2024-11-18',7743,'2024-08-10',1020,'','',12,''),(118,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2360','2024-08-01','RFQ','TISPL-2360','2024-08-08','18:00:00','2024-08-01',361,71,4,9,44,8,'','','2024-08-08','2024-08-01','','Hold-Confirm by Rudrappa sir','Regretted','2024-08-01','','2024-08-16','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(119,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2361','2024-08-01','RE: Reg. Quotation','TISPL-2361','2024-08-08','18:00:00','2024-08-01',118,71,3,9,43,8,'','','2024-08-06','2024-08-01','','Due to customer requirement Change','On Hold','2024-08-03','','2024-08-16','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(120,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2362','2024-08-01','Harnesses for ReWalk 7 modification','TISPL-2362','2024-08-08','18:00:00','2024-08-01',115,71,4,12,32,5,'','','','2024-08-01','','PO recieved','Won','2024-08-03','','2024-08-03','','','',NULL,'',NULL,'','',377567,'2024-08-10',1369500,'','',9,''),(121,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2363','2024-08-05','CE-005293_1962-Centum E&S-CMR - TRASCCON','TISPL-2363','2024-08-08','18:00:00','2024-08-05',178,71,4,9,32,8,'','','2024-08-08','2024-08-06','','Quoted','Won','2024-08-07','','2024-08-09','','','',NULL,'',NULL,'ENO240171-ENR240313','2024-09-13',328108.36,'2024-08-10',285951.36,'','',5,''),(122,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2366','2024-08-06','SFO BDI5893 RFQ: 9023/ALTEN Global  BIDDING ALM NAME PLATE/Trasccon','TISPL-2366','2024-08-13','18:00:00','2024-08-06',332,71,4,9,32,8,'','','2024-09-05','2024-08-06','','Regretted- LOA required/Clarification','Regretted','2024-08-07','','2024-09-05','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(123,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2368','2024-08-07','Quote for HARNESS - ABHYAS UAV system','TISPL-2368','2024-08-13','18:00:00','2024-08-07',275,71,4,9,44,8,'','','2024-09-03','2024-07-19','','Awaited Clarification','On Hold','2024-07-19','','2024-09-03','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(124,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2369','2024-08-07','QUOTATION REQUIRED FROM TRANSCCON','TISPL-2369','2024-08-13','18:00:00','2024-08-07',294,71,4,12,32,8,'','','2024-08-14','2024-08-07','','Quoted','Won','2024-08-07','','2024-08-14','','','',NULL,'',NULL,'5200000344,4800002526','2024-09-03',19102.5,'2024-08-20',19102.5,'','',13,''),(125,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2378','2025-02-22','FW: CE-005433-Centum E&S-Siemens-LCD','TISPL-2378','2025-03-29','18:00:00','2024-08-10',178,71,4,9,32,8,'','','2025-04-01','2025-03-25','','Quoted','Quote Submitted','2025-03-25','','2025-04-01','','','',NULL,'',NULL,'','',NULL,'2025-04-05',276119,'','',42,''),(126,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2379','2024-08-12','FW: 90A-20-0227-00 Solo8 C Inner Harness (RX/TX Mode)','TISPL-2379','2024-08-19','18:00:00','2024-08-12',115,71,4,9,32,5,'','','2024-08-19','2024-08-11','','Quoted','Won','2024-08-13','','2024-08-20','','','',NULL,'',NULL,'IPOA.24000584','2024-10-14',434297.5,'2024-08-23',829266.28,'','',11,''),(127,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2381','2024-08-12','FTK - Consolidated','TISPL-2381','2024-08-19','18:00:00','2024-08-12',220,71,4,12,32,5,'','','2024-08-15','2024-08-14','','Quoted','Won','2024-08-14','','2024-08-15','','','',NULL,'',NULL,'PO24001424,PO24001425,PO24001426,PO24001423','2024-08-27',145582,'2024-08-20',145582,'','',8,''),(128,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2388','2024-08-13','Reg, ATS ER (RFQ -ASPL|PR|24-25|101,102 ,103 & 107) Harness','.','2024-08-20','06:00:00','2024-08-14',118,71,4,9,43,8,'','','2024-08-21','2024-07-13','','Quoted','Quote Submitted','2024-07-13','','2024-08-26','','','',NULL,'',NULL,'','',NULL,'2024-08-26',NULL,'','',13,''),(129,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2389','2024-08-13','Reg, RFP For LCC Station Data & Power System.','.','2024-08-20','06:00:00','2024-08-14',118,71,4,9,43,8,'','','2024-10-09','2024-07-04','','PO recieved','Won','2024-10-08','','2024-10-09','','','',NULL,'',NULL,'ASPLIPOI24-2510285','2024-11-20',3328230,'',NULL,'','',NULL,''),(130,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2390','2024-08-14','7000462230','.','2024-10-18','12:00:00','2024-08-14',158,71,4,9,36,6,'','','2024-10-04','2024-08-14','','PO received','Won','2024-08-14','','2024-10-18','','','',57748602.87,'',4170411.45,'4000508453','2025-02-28',20515572,'2024-10-19',61919066,'','',66,''),(131,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2391','2024-08-14','7000462265','.','2024-08-21','23:00:00','2024-08-14',160,53,3,9,36,6,'','','2024-08-21','2024-08-14','','Bid deleted (customer)','Lost','2024-08-14','','2024-08-21','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,''),(132,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2392','2024-08-14','7000462260','.','2024-08-22','23:00:00','2024-08-14',162,71,4,9,36,6,'','','2024-08-17','2024-08-13','','Quoted','Lost','2024-08-16','','2024-08-17','','','',24313.89,'',NULL,'','',NULL,'2024-08-17',24313.89,'','',3,''),(133,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2393','2024-08-14','7000488998','.','2024-12-10','23:00:00','2024-08-14',162,71,3,9,36,6,'','','2024-12-04','2024-12-03','','Bid Withdrawn (customer)','Regretted','2024-12-04','','2024-12-04','','','',NULL,'',NULL,'','',NULL,'2024-12-06',516237,'','',114,''),(134,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2394','2024-08-16','7000462286','.','2024-08-21','10:00:00','2024-08-16',160,67,4,9,36,6,'','','2024-08-20','2024-08-16','','Quoted','Lost','2024-08-17','','2024-08-21','','','',37144.52,'',NULL,'','',NULL,'2024-08-28',37144.52,'','',12,''),(135,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2395','2024-08-16','7000461864','.','2024-09-09','16:00:00','2024-08-16',158,71,4,9,36,6,'','','2024-09-05','2024-08-16','','Quoted','Lost','2024-08-16','','2024-09-06','','','',83538876,'',NULL,'','',NULL,'2024-09-09',83538876,'','',24,''),(136,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2396','2024-08-19','RFQ - Bluebird 71A-20-0088-00','.','2024-08-26','18:00:00','2024-08-19',115,71,4,9,32,5,'','','2024-08-20','2024-08-19','','Quoted','Quote Submitted','2024-08-19','','2024-08-21','','','',NULL,'',NULL,'','',NULL,'2024-08-23',NULL,'','',4,''),(137,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2397','2024-08-20','RFQ200824 - RFQ for Cable - Urgent  - Trasccon','.','2024-08-26','18:00:00','2024-08-20',350,71,4,9,36,6,'','','2024-08-30','2024-08-20','','Quoted','Quote Submitted','2024-08-20','','2024-08-29','','','',NULL,'',NULL,'','',NULL,'2024-09-04',NULL,'','',15,''),(138,'2026-10-09 07:01:29','2026-10-09 07:01:29','TISPL-2398','2024-08-20','RFQ - Commm','.','2024-08-27','18:00:00','2024-08-20',182,71,4,9,44,8,'','','2024-08-27','2024-08-20','','Complete PCB nothing in our scope','Regretted','2024-08-20','','2024-08-27','','','',NULL,'',NULL,'','',NULL,'',NULL,'','',NULL,'');
/*!40000 ALTER TABLE `enquiries` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `enquiry_activities`
--

DROP TABLE IF EXISTS `enquiry_activities`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `enquiry_activities` (
  `id` varchar(50) DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `activity_type` varchar(50) DEFAULT NULL,
  `description` varchar(50) DEFAULT NULL,
  `enquiry_id` varchar(50) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `enquiry_activities`
--

LOCK TABLES `enquiry_activities` WRITE;
/*!40000 ALTER TABLE `enquiry_activities` DISABLE KEYS */;
/*!40000 ALTER TABLE `enquiry_activities` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `enquiry_audit_logs`
--

DROP TABLE IF EXISTS `enquiry_audit_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `enquiry_audit_logs` (
  `id` varchar(50) DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `field_name` varchar(50) DEFAULT NULL,
  `old_value` varchar(50) DEFAULT NULL,
  `new_value` varchar(50) DEFAULT NULL,
  `enquiry_id` varchar(50) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `enquiry_audit_logs`
--

LOCK TABLES `enquiry_audit_logs` WRITE;
/*!40000 ALTER TABLE `enquiry_audit_logs` DISABLE KEYS */;
/*!40000 ALTER TABLE `enquiry_audit_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `enquiry_fg_details`
--

DROP TABLE IF EXISTS `enquiry_fg_details`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `enquiry_fg_details` (
  `id` int DEFAULT NULL,
  `fg_part_no` varchar(50) DEFAULT NULL,
  `description` varchar(64) DEFAULT NULL,
  `qty` int DEFAULT NULL,
  `enquiry_id` int DEFAULT NULL,
  `l1_value` varchar(50) DEFAULT NULL,
  `transcon_value` double DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `enquiry_fg_details`
--

LOCK TABLES `enquiry_fg_details` WRITE;
/*!40000 ALTER TABLE `enquiry_fg_details` DISABLE KEYS */;
INSERT INTO `enquiry_fg_details` VALUES (101,'116011577468','CABLE ASSY- BTY TO V1 CARD',12,39,'',NULL),(102,'116011577371','CABLE ASSY- FILLGUN TO V1 CARD',12,39,'',NULL),(103,'116011493563','Power Adapter for SCP/LCP',12,39,'',NULL),(104,'116001566874','CABLE ASSY - FGPD',45,40,'',NULL),(105,'112006083524','AQC Cable Assembly QRSAM',5,41,'',NULL),(106,'112190838745','STM-1 TO ETHERNET INTERFACE BOX',6,42,'',NULL),(107,'116011617335','DIGITAL(SL.ETC (R1) - STARS V) - Y CABLE',40,43,'',39851640),(108,'110005610038','ANTENNA CABLE ASSY',42,44,'',NULL),(109,'110005544078','INTRACOM CABLE (2.7M)',41,44,'',NULL),(110,'110001768838','RF IN CABLE ASSY',41,44,'',NULL),(111,'110005158891','RF CABLE ASSY (JB TO CP)-1.7m',42,44,'',NULL),(112,'110005158503','CONTROL CABLE ASSY (RT TO JB)-1.3m',41,44,'',NULL),(113,'110005158794','CONTROL CABLE ASSY (JB TO CP)-1.8m',41,44,'',NULL),(114,'110005158697','RF CABLE ASSY (RT TO JB)-1.3m',42,44,'',NULL),(115,'116011585228','POWER I/P TO DIODE BANK - SPARE BAT CHRG',41,45,'',NULL),(116,'116011616850','CA DC INPUT- PDB TO SB1/SB4',41,45,'',NULL),(117,'116011617238','DIGITAL CABLE (SL.ETC (R2) - STARS V)',41,45,'',NULL),(118,'116011617044','DIGITAL CABLE (M.ETC (R2) - STARS V)',41,45,'',NULL),(119,'116011585131','DC INPUT SPARE BAT CUT-OFF & COP TO PDB',41,45,'',NULL),(120,'116011617141','DIGITAL (M.ETC (R1) - STARS V) - Y CABLE',41,45,'',NULL),(121,'111001253249','FA / ASW CONSOLE',5,46,'',NULL),(122,'111001253443','FA / FDU-R CABINET',5,46,'',NULL),(123,'111001252473','FA / FDU-T CABINET',5,46,'',NULL),(124,'111001117740','FA / MASTER CONTROL PANEL',5,46,'',NULL),(125,'112060360844','FA / JUNCTION BOX -1',5,46,'',NULL),(126,'112060360941','FA / JUNCTION BOX -2',5,46,'',NULL),(127,'112060361232','FA / JUNCTION BOX -3',5,46,'',NULL),(128,'112006073145','RTGU QRSAM Cable Assembly',4,47,'',NULL),(129,'102100007970','EXTERNAL DC POWER SUPPLY TO CONTROLLER RACK CABLE ASSY||NA||NA',3,48,'',NULL),(130,'110005429715','BUZZER ASSY',176,49,'',NULL),(131,'110005489952','RF CABLE W19(DCPLR J3-RP CP3)',16,50,'',NULL),(132,'14-01-xx','3 PIN 2.54mm PITCH CONNECTOR ASSEMBLIES',1,51,'',NULL),(133,'14-02-xx','2 PIN 2.54mm PITCH CONNECTOR ASSEMBLIES',1,51,'',NULL),(134,'14-04-xx','4 PIN 2.54mm PITCH CONNECTOR ASSEMBLIES',1,51,'',NULL),(135,'14-05-xx','5 PIN 2.54mm PITCH CONNECTOR ASSEMBLIES',1,51,'',NULL),(136,'14-09-xx','10 PIN 2.54mm FRC ASSEMBLIES',1,51,'',NULL),(137,'14-17-xx','TEMPERATURE INTERFACE',1,51,'',NULL),(138,'14-21-xx','ISOLATED POWER SUPPLY',1,51,'',NULL),(139,'14-26-xx','4 PIN 2.54mm PITCH CONNECTOR ASSEMBLIES',1,51,'',NULL),(140,'14-27-xx','3 PIN - 2 PIN 2.54 mm SWITCH CONNECTOR',1,51,'',NULL),(141,'14-28-xx','THERMO COUPLE AND FLOW SENSOR',1,51,'',NULL),(142,'14-33-xx','DOOR FEEDBACK BLOOD PUMP',1,51,'',NULL),(143,'14-38-xx','2 PIN 3.5mm CABLE ASSEMBLIES',1,51,'',NULL),(144,'14-51-xx','CONDUCTIVITY SENSOR INTERFACE',1,51,'',NULL),(145,'14-54-xx','8 PIN 2.54mm PITCH CONNECTOR ASSEMBLIES',1,51,'',NULL),(146,'14-56-xx','THERMO COUPLE AND FLOW SENSOR',1,51,'',NULL),(147,'112190831761','GATEWAY SWITCH-SDN',44,52,'',NULL),(148,'112188889045','EQUIPPED SERVER RACK',28,53,'',NULL),(149,'112190831858','ETHERNET EDGE SWITCH 26Port',167,54,'',NULL),(150,'116011617432','DC INPUT - VEH BAT(+) & BMS(-) TO COP',40,55,'',NULL),(151,'112005653814','CABLE FORM 1 (RF MODULE-1)',18,56,'',NULL),(152,'110001761175','CABLE ASSY(ALC/FIL)',42,57,'',NULL),(153,'110001766704','CABLE ASSY PSH/PA-W1',42,57,'',NULL),(154,'110001618585','CABLE IF/AUDIO (W-3)',42,57,'',NULL),(155,'110001753997','CABLE ASSY(ALC/PA)',42,57,'',NULL),(156,'110001744103','RF CABLE ASSY',42,57,'',NULL),(157,'110001766801','CABLE ASSY PSH/PA-W2',42,57,'',NULL),(158,'110001761272','CABLE ASSY(PA/FIL).',42,57,'',NULL),(159,'110001684448','POWER CABLE ASSY',41,57,'',NULL),(160,'995748835949','New Cable assembly set for RxT17',5,58,'',NULL),(161,'141004511720','RF PLUMBING-R (CABLE ASSY)',1,59,'',NULL),(162,'143032401771','INTERCONNECTION CABLES',1,59,'',NULL),(163,'111001660261','Mains Control Unit -500W HF',7,60,'',NULL),(164,'112180398538','MAINS CONTROL UNIT',10,60,'',NULL),(165,'111010190344','MAINS CONTROL UNIT',7,60,'',NULL),(166,'112005886226','CDU LAN CABLE ASSY',5,61,'',NULL),(167,'143032041901','PDP (Radar Room-MEA 2)',1,62,'',NULL),(168,'143030836967','WIRED FRAME ASSY.',4,63,'',NULL),(169,'143030836967','WIRED FRAME ASSY',4,63,'',NULL),(170,'171000613143','DC POWER SUPPLY CABLE',50,64,'',NULL),(171,'112180162440','ETHERNET EDGE SWITCH-24P',9,65,'',NULL),(172,'112185107403','ETHERNET EDGE SWITCH-48PORT',7,65,'',NULL),(173,'102100009242','PLATFORM ALNS CABLE ASSY.',64,66,'',NULL),(174,'102100009243','PLATFORM ALNS POWER CABLE ASSY.',64,66,'',NULL),(175,'102100008027','PLATFORM SIGNAL /LINK CABLE ASSY.',16,66,'',NULL),(176,'112005783115','CA-RF RFIF TO ANTENNA PANEL TXD',2,67,'',NULL),(177,'112005783018','CA-RF RFIF TO ANTENNA PANEL',2,68,'',NULL),(178,'112319375482','HYB AC-DC ADPT & BAT CGR ANALOG PCB ASSY',119,69,'',NULL),(179,'112190838745','STM-1 TO ETHERNET INTERFACE BOX',6,70,'',NULL),(180,'112180162925','EXTERNAL HARDWARE FOR SYNCHRO',15,71,'',NULL),(181,'112187903816','ETHERNET EDGE SWITCH VSP-26PORT',45,71,'',NULL),(182,'112188852282','GATEWAY SWITCH VSP-A',33,71,'',NULL),(183,'112188852379','ETHERNET EDGE SWITCH(F) VSP-24PORT',33,71,'',NULL),(184,'116001566874','CABLE ASSY - FGPD',1056,72,'',NULL),(185,'116001628566','CABLE ASSY-CCMD DATA',942,73,'',NULL),(186,'116001566680','CABLE ASSY- FILLGUN DATA',452,74,'',NULL),(187,'116001566680','CABLE ASSY- FILLGUN DATA',534,75,'',NULL),(188,'102010012461','DIMMERSTATE - TEST JIG CABLE HARNESS||NA||NA',1,76,'',NULL),(189,'102010012558','DC POWER SUPPLY - TEST JIG CABLE HARNESS||NA||NA',1,76,'',NULL),(190,'102010012655','TEST JIG - PCIFM AC POWER CABLE HARNESS||NA||NA',1,76,'',NULL),(191,'102010028563','TEST JIG - PCIFM DC POWER CABLE HARNESS||NA||NA',1,76,'',NULL),(192,'102010012946','PCIFM - TEST JIG AC LOAD CABLE HARNESS||NA||NA',1,76,'',NULL),(193,'102010013043','PCIFM - TEST JIG DC LOAD I CABLE HARNESS||NA||NA',1,76,'',NULL),(194,'102010013140','PCIFM - TEST JIG DC LOAD II CABLE HARNESS||NA||NA',1,76,'',NULL),(195,'102010013237','PCIFM - AC LOAD BANK CABLE HARNESS||NA||NA',1,76,'',NULL),(196,'102010013334','PCIFM - DC LOAD BANK CABLE HARNESS||NA||NA',1,76,'',NULL),(197,'102010013528','TEST JIG - VSM CH I DC POWER CABLE HARNESS||NA||NA',1,76,'',NULL),(198,'102010013625','TEST JIG - VSM CH II DC POWER CABLE HARNESS||NA||NA',1,76,'',NULL),(199,'102010013722','VSM CH I - TEST JIGÿ DC POWER CABLE HARNESS||NA||NA',1,76,'',NULL),(200,'102010013819','VSM CH II - TEST JIG LOAD CABLE HARNESS||NA||NA',1,76,'',NULL);
/*!40000 ALTER TABLE `enquiry_fg_details` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `export_jobs`
--

DROP TABLE IF EXISTS `export_jobs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `export_jobs` (
  `id` varchar(50) DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `progress` varchar(50) DEFAULT NULL,
  `file_path` varchar(50) DEFAULT NULL,
  `total_records` varchar(50) DEFAULT NULL,
  `exported_records` varchar(50) DEFAULT NULL,
  `error_message` varchar(50) DEFAULT NULL,
  `started_at` varchar(50) DEFAULT NULL,
  `completed_at` varchar(50) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `export_jobs`
--

LOCK TABLES `export_jobs` WRITE;
/*!40000 ALTER TABLE `export_jobs` DISABLE KEYS */;
/*!40000 ALTER TABLE `export_jobs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `import_jobs`
--

DROP TABLE IF EXISTS `import_jobs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `import_jobs` (
  `id` varchar(50) DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `entity_type` varchar(50) DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `file_name` varchar(50) DEFAULT NULL,
  `file_path` varchar(50) DEFAULT NULL,
  `file_format` varchar(50) DEFAULT NULL,
  `total_rows` varchar(50) DEFAULT NULL,
  `processed_rows` varchar(50) DEFAULT NULL,
  `success_count` varchar(50) DEFAULT NULL,
  `error_count` varchar(50) DEFAULT NULL,
  `error_log` varchar(50) DEFAULT NULL,
  `started_at` varchar(50) DEFAULT NULL,
  `completed_at` varchar(50) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `import_jobs`
--

LOCK TABLES `import_jobs` WRITE;
/*!40000 ALTER TABLE `import_jobs` DISABLE KEYS */;
/*!40000 ALTER TABLE `import_jobs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `token_blacklist_blacklistedtoken`
--

DROP TABLE IF EXISTS `token_blacklist_blacklistedtoken`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `token_blacklist_blacklistedtoken` (
  `id` int NOT NULL AUTO_INCREMENT,
  `blacklisted_at` datetime(6) NOT NULL,
  `token_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_id` (`token_id`),
  CONSTRAINT `token_blacklist_blac_token_id_3cc7fe56_fk_token_bla` FOREIGN KEY (`token_id`) REFERENCES `token_blacklist_outstandingtoken` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `token_blacklist_blacklistedtoken`
--

LOCK TABLES `token_blacklist_blacklistedtoken` WRITE;
/*!40000 ALTER TABLE `token_blacklist_blacklistedtoken` DISABLE KEYS */;
INSERT INTO `token_blacklist_blacklistedtoken` VALUES (1,'2026-10-10 10:13:18.167641',1);
/*!40000 ALTER TABLE `token_blacklist_blacklistedtoken` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `token_blacklist_outstandingtoken`
--

DROP TABLE IF EXISTS `token_blacklist_outstandingtoken`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `token_blacklist_outstandingtoken` (
  `id` int NOT NULL AUTO_INCREMENT,
  `jti` char(32) NOT NULL,
  `token` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `expires_at` datetime(6) NOT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `jti` (`jti`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `token_blacklist_outstandingtoken`
--

LOCK TABLES `token_blacklist_outstandingtoken` WRITE;
/*!40000 ALTER TABLE `token_blacklist_outstandingtoken` DISABLE KEYS */;
INSERT INTO `token_blacklist_outstandingtoken` VALUES (1,'8058468f7c7e40dab0af749544091527','eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6MTc5MjA2NzE1MywiaWF0IjoxNzkxNDYyMzUzLCJqdGkiOiI4MDU4NDY4ZjdjN2U0MGRhYjBhZjc0OTU0NDA5MTUyNyIsInVzZXJfaWQiOiIyIiwicm9sZSI6IkFETUlOIn0.9iHecq2KACr62k0aoiWYVYy3QV1NiMnfIuSt8lv4uJY','2026-10-10 10:13:18.142669','2026-10-15 12:25:53.000000',2),(2,'296914e73ce646968ca3f981115e3668','eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6MTc5MjIzMTk5OCwiaWF0IjoxNzkxNjI3MTk4LCJqdGkiOiIyOTY5MTRlNzNjZTY0Njk2OGNhM2Y5ODExMTVlMzY2OCIsInVzZXJfaWQiOiIyIiwicm9sZSI6IkFETUlOIn0._XT9v2kbHneAN2fmgtfmf7AxdpnRLkj0gK7Rwdcjo0c','2026-10-10 10:13:18.142669','2026-10-17 10:13:18.000000',2),(3,'111e66c5430c43eb8f07d3e06c41524a','eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6MTc5MjIzNDA5MywiaWF0IjoxNzkxNjI5MjkzLCJqdGkiOiIxMTFlNjZjNTQzMGM0M2ViOGYwN2QzZTA2YzQxNTI0YSIsInVzZXJfaWQiOiIzIn0.hH2gXjlZvrj-Kq4osh-Iy-MiBofzS6RMe1GUMQ7ia6o','2026-10-10 10:48:13.703514','2026-10-17 10:48:13.000000',3),(4,'3c118a01043946b39ad039759774462c','eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6MTc5MjM4NjQxMSwiaWF0IjoxNzkxNzgxNjExLCJqdGkiOiIzYzExOGEwMTA0Mzk0NmIzOWFkMDM5NzU5Nzc0NDYyYyIsInVzZXJfaWQiOiIxIn0.ko8WmvgQDOj6eYY_n-LffUiWp_RCUZ_sK_rSok33F_I','2026-10-12 05:06:51.804231','2026-10-19 05:06:51.000000',1);
/*!40000 ALTER TABLE `token_blacklist_outstandingtoken` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user_notifications`
--

DROP TABLE IF EXISTS `user_notifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user_notifications` (
  `id` varchar(50) DEFAULT NULL,
  `created_at` varchar(50) DEFAULT NULL,
  `updated_at` varchar(50) DEFAULT NULL,
  `message` varchar(50) DEFAULT NULL,
  `is_read` varchar(50) DEFAULT NULL,
  `notification_type` varchar(50) DEFAULT NULL,
  `user_id` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user_notifications`
--

LOCK TABLES `user_notifications` WRITE;
/*!40000 ALTER TABLE `user_notifications` DISABLE KEYS */;
/*!40000 ALTER TABLE `user_notifications` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-10-12 11:45:55
