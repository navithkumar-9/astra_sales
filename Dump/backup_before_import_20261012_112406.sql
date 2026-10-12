-- MySQL dump 10.13  Distrib 8.4.11, for Linux (x86_64)
--
-- Host: 127.0.0.1    Database: astra_sales
-- ------------------------------------------------------
-- Server version	8.4.11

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
-- Table structure for table `auth_group_permissions`
--

DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `group_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group_permissions`
--

LOCK TABLES `auth_group_permissions` WRITE;
/*!40000 ALTER TABLE `auth_group_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=97 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_permission`
--

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',3,'add_permission'),(6,'Can change permission',3,'change_permission'),(7,'Can delete permission',3,'delete_permission'),(8,'Can view permission',3,'view_permission'),(9,'Can add group',2,'add_group'),(10,'Can change group',2,'change_group'),(11,'Can delete group',2,'delete_group'),(12,'Can view group',2,'view_group'),(13,'Can add content type',4,'add_contenttype'),(14,'Can change content type',4,'change_contenttype'),(15,'Can delete content type',4,'delete_contenttype'),(16,'Can view content type',4,'view_contenttype'),(17,'Can add session',5,'add_session'),(18,'Can change session',5,'change_session'),(19,'Can delete session',5,'delete_session'),(20,'Can view session',5,'view_session'),(21,'Can add user',21,'add_user'),(22,'Can change user',21,'change_user'),(23,'Can delete user',21,'delete_user'),(24,'Can view user',21,'view_user'),(25,'Can add customer',7,'add_customer'),(26,'Can change customer',7,'change_customer'),(27,'Can delete customer',7,'delete_customer'),(28,'Can view customer',7,'view_customer'),(29,'Can add division',8,'add_division'),(30,'Can change division',8,'change_division'),(31,'Can delete division',8,'delete_division'),(32,'Can view division',8,'view_division'),(33,'Can add fg',16,'add_fg'),(34,'Can change fg',16,'change_fg'),(35,'Can delete fg',16,'delete_fg'),(36,'Can view fg',16,'view_fg'),(37,'Can add mail',17,'add_mail'),(38,'Can change mail',17,'change_mail'),(39,'Can delete mail',17,'delete_mail'),(40,'Can view mail',17,'view_mail'),(41,'Can add rfq',19,'add_rfq'),(42,'Can change rfq',19,'change_rfq'),(43,'Can delete rfq',19,'delete_rfq'),(44,'Can view rfq',19,'view_rfq'),(45,'Can add sbu',20,'add_sbu'),(46,'Can change sbu',20,'change_sbu'),(47,'Can delete sbu',20,'delete_sbu'),(48,'Can view sbu',20,'view_sbu'),(49,'Can add enquiry',12,'add_enquiry'),(50,'Can change enquiry',12,'change_enquiry'),(51,'Can delete enquiry',12,'delete_enquiry'),(52,'Can view enquiry',12,'view_enquiry'),(53,'Can add enquiry fg detail',14,'add_enquiryfgdetail'),(54,'Can change enquiry fg detail',14,'change_enquiryfgdetail'),(55,'Can delete enquiry fg detail',14,'delete_enquiryfgdetail'),(56,'Can view enquiry fg detail',14,'view_enquiryfgdetail'),(57,'Can add enquiry audit log',13,'add_enquiryauditlog'),(58,'Can change enquiry audit log',13,'change_enquiryauditlog'),(59,'Can delete enquiry audit log',13,'delete_enquiryauditlog'),(60,'Can view enquiry audit log',13,'view_enquiryauditlog'),(61,'Can add activity',6,'add_activity'),(62,'Can change activity',6,'change_activity'),(63,'Can delete activity',6,'delete_activity'),(64,'Can view activity',6,'view_activity'),(65,'Can add export job',15,'add_exportjob'),(66,'Can change export job',15,'change_exportjob'),(67,'Can delete export job',15,'delete_exportjob'),(68,'Can view export job',15,'view_exportjob'),(69,'Can add notification',18,'add_notification'),(70,'Can change notification',18,'change_notification'),(71,'Can delete notification',18,'delete_notification'),(72,'Can view notification',18,'view_notification'),(73,'Can add email log',10,'add_emaillog'),(74,'Can change email log',10,'change_emaillog'),(75,'Can delete email log',10,'delete_emaillog'),(76,'Can view email log',10,'view_emaillog'),(77,'Can add email template',11,'add_emailtemplate'),(78,'Can change email template',11,'change_emailtemplate'),(79,'Can delete email template',11,'delete_emailtemplate'),(80,'Can view email template',11,'view_emailtemplate'),(81,'Can add email campaign',9,'add_emailcampaign'),(82,'Can change email campaign',9,'change_emailcampaign'),(83,'Can delete email campaign',9,'delete_emailcampaign'),(84,'Can view email campaign',9,'view_emailcampaign'),(85,'Can add import job',22,'add_importjob'),(86,'Can change import job',22,'change_importjob'),(87,'Can delete import job',22,'delete_importjob'),(88,'Can view import job',22,'view_importjob'),(89,'Can add Blacklisted Token',23,'add_blacklistedtoken'),(90,'Can change Blacklisted Token',23,'change_blacklistedtoken'),(91,'Can delete Blacklisted Token',23,'delete_blacklistedtoken'),(92,'Can view Blacklisted Token',23,'view_blacklistedtoken'),(93,'Can add Outstanding Token',24,'add_outstandingtoken'),(94,'Can change Outstanding Token',24,'change_outstandingtoken'),(95,'Can delete Outstanding Token',24,'delete_outstandingtoken'),(96,'Can view Outstanding Token',24,'view_outstandingtoken');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_customer`
--

DROP TABLE IF EXISTS `core_customer`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_customer` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `name` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_customer`
--

LOCK TABLES `core_customer` WRITE;
/*!40000 ALTER TABLE `core_customer` DISABLE KEYS */;
INSERT INTO `core_customer` VALUES (1,'2026-10-09 12:08:44.895438','2026-10-09 12:08:44.895471','HAL - Bangalore');
/*!40000 ALTER TABLE `core_customer` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_division`
--

DROP TABLE IF EXISTS `core_division`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_division` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `name` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_division`
--

LOCK TABLES `core_division` WRITE;
/*!40000 ALTER TABLE `core_division` DISABLE KEYS */;
INSERT INTO `core_division` VALUES (1,'2026-10-09 12:08:44.910301','2026-10-09 12:08:44.910360','AVIONICS');
/*!40000 ALTER TABLE `core_division` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_fg`
--

DROP TABLE IF EXISTS `core_fg`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_fg` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `fg_type` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `fg_type` (`fg_type`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_fg`
--

LOCK TABLES `core_fg` WRITE;
/*!40000 ALTER TABLE `core_fg` DISABLE KEYS */;
INSERT INTO `core_fg` VALUES (1,'2026-10-09 12:08:44.922096','2026-10-09 12:08:44.922145','RADAR UNIT');
/*!40000 ALTER TABLE `core_fg` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_mail`
--

DROP TABLE IF EXISTS `core_mail`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_mail` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `email` varchar(254) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_mail`
--

LOCK TABLES `core_mail` WRITE;
/*!40000 ALTER TABLE `core_mail` DISABLE KEYS */;
/*!40000 ALTER TABLE `core_mail` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_rfq`
--

DROP TABLE IF EXISTS `core_rfq`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_rfq` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `name` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_rfq`
--

LOCK TABLES `core_rfq` WRITE;
/*!40000 ALTER TABLE `core_rfq` DISABLE KEYS */;
INSERT INTO `core_rfq` VALUES (1,'2026-10-09 12:08:44.916358','2026-10-09 12:08:44.916393','FIRM');
/*!40000 ALTER TABLE `core_rfq` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_sbu`
--

DROP TABLE IF EXISTS `core_sbu`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_sbu` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `name` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_sbu`
--

LOCK TABLES `core_sbu` WRITE;
/*!40000 ALTER TABLE `core_sbu` DISABLE KEYS */;
INSERT INTO `core_sbu` VALUES (1,'2026-10-09 12:08:44.903321','2026-10-09 12:08:44.903393','AEROSPACE');
/*!40000 ALTER TABLE `core_sbu` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_user`
--

DROP TABLE IF EXISTS `core_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_user` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `username` varchar(150) NOT NULL,
  `name` varchar(255) NOT NULL,
  `role` varchar(50) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`),
  KEY `user_role_joined_idx` (`role`,`date_joined` DESC)
) ENGINE=InnoDB AUTO_INCREMENT=82 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_user`
--

LOCK TABLES `core_user` WRITE;
/*!40000 ALTER TABLE `core_user` DISABLE KEYS */;
INSERT INTO `core_user` VALUES (12,'pbkdf2_sha256$1200000$aqkyqljbxopgCi2GcdGSLR$RoI2ppDc2uD3NSf3MOhBovd07Q7v/rcln+lVtXeFKdg=',NULL,1,'2026-09-29 08:38:57.299705','2026-10-05 05:37:02.163066','superadmin','Super Admin','SUPERADMIN',1,1,'2026-09-29 08:38:57.299541'),(13,'pbkdf2_sha256$1200000$Sfot7zCVjUbZuGKcTdRZ6J$LTGxjFNsw2GZTXQJX97OOUnFaochWCGl+Su4Mg0kiu4=',NULL,0,'2026-09-29 08:38:57.460309','2026-10-05 05:37:02.332632','admin','Admin User','ADMIN',1,1,'2026-09-29 08:38:57.460119'),(14,'pbkdf2_sha256$1200000$j5435VrCpZl93FNHEIfbV3$J9xRzoSPBTgqtnS2wFybX7ZVOREJDHrF8HrscqyX8Tg=',NULL,0,'2026-09-29 08:38:57.661377','2026-10-05 05:37:02.493246','rfqtracker','RFQ Tracker User','RFQ_TRACKER',1,0,'2026-09-29 08:38:57.661192'),(15,'pbkdf2_sha256$1200000$TwdknEwZbG72fUxQbJ5TtM$JOJp1dSihth9Q870hUjpR0UooMt/xc3XWfZ24wpc3TY=',NULL,0,'2026-09-29 08:38:57.827018','2026-10-05 05:37:02.656242','salesrep','Sales Representative','SALES_REP',1,0,'2026-09-29 08:38:57.826677'),(80,'',NULL,0,'2026-10-09 12:08:44.881116','2026-10-09 12:08:44.881142','verify_admin','','ADMIN',1,1,'2026-10-09 12:08:44.880892'),(81,'',NULL,0,'2026-10-09 12:08:44.890349','2026-10-09 12:08:44.890375','verify_rep','','SALES_REP',1,0,'2026-10-09 12:08:44.890151');
/*!40000 ALTER TABLE `core_user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_user_groups`
--

DROP TABLE IF EXISTS `core_user_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_user_groups` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `group_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_user_groups_user_id_group_id_c82fcad1_uniq` (`user_id`,`group_id`),
  KEY `core_user_groups_group_id_fe8c697f_fk_auth_group_id` (`group_id`),
  CONSTRAINT `core_user_groups_group_id_fe8c697f_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `core_user_groups_user_id_70b4d9b8_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_user_user_permissions_user_id_permission_id_73ea0daa_uniq` (`user_id`,`permission_id`),
  KEY `core_user_user_permi_permission_id_35ccf601_fk_auth_perm` (`permission_id`),
  CONSTRAINT `core_user_user_permi_permission_id_35ccf601_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `core_user_user_permissions_user_id_085123d3_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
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
  `id` int NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint unsigned NOT NULL,
  `change_message` longtext NOT NULL,
  `content_type_id` int DEFAULT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_core_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `django_admin_log_chk_1` CHECK ((`action_flag` >= 0))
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
  `id` int NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_content_type`
--

LOCK TABLES `django_content_type` WRITE;
/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES (1,'admin','logentry'),(2,'auth','group'),(3,'auth','permission'),(4,'contenttypes','contenttype'),(6,'core','activity'),(7,'core','customer'),(8,'core','division'),(9,'core','emailcampaign'),(10,'core','emaillog'),(11,'core','emailtemplate'),(12,'core','enquiry'),(13,'core','enquiryauditlog'),(14,'core','enquiryfgdetail'),(15,'core','exportjob'),(16,'core','fg'),(22,'core','importjob'),(17,'core','mail'),(18,'core','notification'),(19,'core','rfq'),(20,'core','sbu'),(21,'core','user'),(5,'sessions','session'),(23,'token_blacklist','blacklistedtoken'),(24,'token_blacklist','outstandingtoken');
/*!40000 ALTER TABLE `django_content_type` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_migrations`
--

DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=60 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_migrations`
--

LOCK TABLES `django_migrations` WRITE;
/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES (1,'contenttypes','0001_initial','2026-09-29 08:21:35.876124'),(2,'contenttypes','0002_remove_content_type_name','2026-09-29 08:21:36.023634'),(3,'auth','0001_initial','2026-09-29 08:21:36.452273'),(4,'auth','0002_alter_permission_name_max_length','2026-09-29 08:21:36.558190'),(5,'auth','0003_alter_user_email_max_length','2026-09-29 08:21:36.569259'),(6,'auth','0004_alter_user_username_opts','2026-09-29 08:21:36.582255'),(7,'auth','0005_alter_user_last_login_null','2026-09-29 08:21:36.595585'),(8,'auth','0006_require_contenttypes_0002','2026-09-29 08:21:36.602105'),(9,'auth','0007_alter_validators_add_error_messages','2026-09-29 08:21:36.614965'),(10,'auth','0008_alter_user_username_max_length','2026-09-29 08:21:36.628013'),(11,'auth','0009_alter_user_last_name_max_length','2026-09-29 08:21:36.642097'),(12,'auth','0010_alter_group_name_max_length','2026-09-29 08:21:36.676290'),(13,'auth','0011_update_proxy_permissions','2026-09-29 08:21:36.694595'),(14,'auth','0012_alter_user_first_name_max_length','2026-09-29 08:21:36.710146'),(15,'core','0001_initial','2026-09-29 08:21:37.295574'),(16,'admin','0001_initial','2026-09-29 08:21:37.552089'),(17,'admin','0002_logentry_remove_auto_add','2026-09-29 08:21:37.566936'),(18,'admin','0003_logentry_add_action_flag_choices','2026-09-29 08:21:37.582874'),(19,'core','0002_alter_user_role','2026-09-29 08:21:37.595246'),(20,'core','0003_customer_division_fg_mail_rfq_sbu','2026-09-29 08:21:37.851058'),(21,'core','0004_enquiry_enquiryfgdetail','2026-09-29 08:21:38.792443'),(22,'core','0005_enquiry_clarification_from_cs_and_more','2026-09-29 08:21:39.698797'),(23,'core','0006_enquiry_actual_date_of_engg_enquiry_engg_remarks_and_more','2026-09-29 08:21:39.975287'),(24,'core','0007_enquiry_actual_date_of_costing_and_more','2026-09-29 08:21:40.220453'),(25,'core','0008_enquiry_actual_date_of_sales_enquiry_sales_remarks','2026-09-29 08:21:40.479250'),(26,'core','0009_performance_indexes','2026-09-29 08:21:40.646776'),(27,'core','0010_remove_enquiry_enq_created_at_desc_idx_and_more','2026-09-29 08:21:40.747108'),(28,'core','0011_enquiry_lost_value_enquiry_open_l1_date_and_more','2026-09-29 08:21:41.813558'),(29,'core','0012_alter_enquiry_project_name_alter_enquiry_rfq_no_and_more','2026-09-29 08:21:42.225099'),(30,'core','0013_enquiry_po_document_enquiry_rfq_document','2026-09-29 08:21:42.534433'),(31,'core','0014_enquiry_check_quote_value_non_negative_and_more','2026-09-29 08:21:43.322606'),(32,'core','0015_activity','2026-09-29 08:21:43.532569'),(33,'core','0016_restore_performance_indexes','2026-09-29 08:21:43.792880'),(34,'core','0017_protect_enquiry_references','2026-09-29 08:21:43.865344'),(35,'core','0018_exportjob','2026-09-29 08:21:44.001035'),(36,'core','0019_notification','2026-09-29 08:21:44.141228'),(37,'core','0020_create_email_log','2026-09-29 08:21:44.455860'),(38,'core','0021_add_rfq_aging_fields','2026-09-29 08:21:44.934926'),(39,'core','0022_populate_aging_fields','2026-09-29 08:21:44.962265'),(40,'core','0023_remove_enquiry_check_quote_value_non_negative_and_more','2026-09-29 08:21:45.473511'),(41,'core','0024_rename_core_enquir_status_b0cce9_idx_enq_stat_rep_date_idx_and_more','2026-09-29 08:21:46.897549'),(42,'core','0025_enquiryfgdetail_l1_value_and_more','2026-09-29 08:21:47.096399'),(43,'core','0026_emailtemplate_emaillog_completed_at_and_more','2026-09-29 08:21:49.406507'),(44,'core','0027_emailcampaign_attachment_path','2026-09-29 08:21:49.586577'),(45,'sessions','0001_initial','2026-09-29 08:21:49.677774'),(46,'core','0028_increase_rfq_no_max_length','2026-09-29 08:24:21.305746'),(47,'core','0029_importjob','2026-10-05 10:21:14.935528'),(48,'token_blacklist','0001_initial','2026-10-09 12:36:51.608670'),(49,'token_blacklist','0002_outstandingtoken_jti_hex','2026-10-09 12:36:51.680156'),(50,'token_blacklist','0003_auto_20171017_2007','2026-10-09 12:36:51.703759'),(51,'token_blacklist','0004_auto_20171017_2013','2026-10-09 12:36:51.774718'),(52,'token_blacklist','0005_remove_outstandingtoken_jti','2026-10-09 12:36:51.840089'),(53,'token_blacklist','0006_auto_20171017_2113','2026-10-09 12:36:51.881543'),(54,'token_blacklist','0007_auto_20171017_2214','2026-10-09 12:36:52.076415'),(55,'token_blacklist','0008_migrate_to_bigautofield','2026-10-09 12:36:52.306651'),(56,'token_blacklist','0010_fix_migrate_to_bigautofield','2026-10-09 12:36:52.330992'),(57,'token_blacklist','0011_linearizes_history','2026-10-09 12:36:52.333635'),(58,'token_blacklist','0012_alter_outstandingtoken_user','2026-10-09 12:36:52.345137'),(59,'token_blacklist','0013_alter_blacklistedtoken_options_and_more','2026-10-09 12:36:52.360070');
/*!40000 ALTER TABLE `django_migrations` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_session`
--

DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `name` varchar(255) NOT NULL,
  `subject` varchar(500) NOT NULL,
  `body_html` longtext NOT NULL,
  `body_text` longtext NOT NULL,
  `status` varchar(20) NOT NULL,
  `total_recipients` int unsigned NOT NULL,
  `sent_count` int unsigned NOT NULL,
  `failed_count` int unsigned NOT NULL,
  `scheduled_at` datetime(6) DEFAULT NULL,
  `started_at` datetime(6) DEFAULT NULL,
  `completed_at` datetime(6) DEFAULT NULL,
  `batch_id` varchar(64) NOT NULL,
  `created_by_id` bigint DEFAULT NULL,
  `template_id` bigint DEFAULT NULL,
  `attachment_path` varchar(500) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `email_campaigns_template_id_fde1c227_fk_email_templates_id` (`template_id`),
  KEY `campaign_status_created_idx` (`status`,`created_at`),
  KEY `campaign_sched_status_idx` (`scheduled_at`,`status`),
  KEY `email_campaigns_created_by_id_2f325c1b_fk_core_user_id` (`created_by_id`),
  KEY `email_campaigns_name_98956a61` (`name`),
  KEY `email_campaigns_status_230a79bf` (`status`),
  KEY `email_campaigns_scheduled_at_4b7bf433` (`scheduled_at`),
  KEY `email_campaigns_batch_id_d210e32e` (`batch_id`),
  CONSTRAINT `email_campaigns_created_by_id_2f325c1b_fk_core_user_id` FOREIGN KEY (`created_by_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `email_campaigns_template_id_fde1c227_fk_email_templates_id` FOREIGN KEY (`template_id`) REFERENCES `email_templates` (`id`),
  CONSTRAINT `email_campaigns_chk_1` CHECK ((`total_recipients` >= 0)),
  CONSTRAINT `email_campaigns_chk_2` CHECK ((`sent_count` >= 0)),
  CONSTRAINT `email_campaigns_chk_3` CHECK ((`failed_count` >= 0))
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `recipient_email` varchar(254) NOT NULL,
  `subject` varchar(500) NOT NULL,
  `status` varchar(20) NOT NULL,
  `batch_id` varchar(64) NOT NULL,
  `queued_at` datetime(6) NOT NULL,
  `sent_at` datetime(6) DEFAULT NULL,
  `retry_count` int unsigned NOT NULL,
  `failure_reason` longtext NOT NULL,
  `smtp_response` longtext NOT NULL,
  `triggered_by_id` bigint DEFAULT NULL,
  `completed_at` datetime(6) DEFAULT NULL,
  `ip_address` char(39) DEFAULT NULL,
  `is_transient_failure` tinyint(1) NOT NULL,
  `processing_duration_ms` int unsigned DEFAULT NULL,
  `provider_message_id` varchar(255) NOT NULL,
  `started_at` datetime(6) DEFAULT NULL,
  `template_name` varchar(200) NOT NULL,
  `worker_id` varchar(100) NOT NULL,
  `campaign_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `email_logs_triggered_by_id_3fc392ef_fk_core_user_id` (`triggered_by_id`),
  KEY `email_logs_recipient_email_3ddf12ce` (`recipient_email`),
  KEY `email_logs_status_177520e7` (`status`),
  KEY `email_logs_batch_id_80e82141` (`batch_id`),
  KEY `emaillog_batch_status_idx` (`batch_id`,`status`),
  KEY `emaillog_queued_idx` (`queued_at` DESC),
  KEY `email_logs_queued_at_5fcc55ba` (`queued_at`),
  KEY `emaillog_status_created_idx` (`status`,`created_at`),
  KEY `emaillog_campaign_status_idx` (`campaign_id`,`status`),
  KEY `emaillog_recip_status_idx` (`recipient_email`,`status`),
  KEY `email_logs_provider_message_id_0d6d2605` (`provider_message_id`),
  CONSTRAINT `email_logs_campaign_id_5d5e8a0f_fk_email_campaigns_id` FOREIGN KEY (`campaign_id`) REFERENCES `email_campaigns` (`id`),
  CONSTRAINT `email_logs_triggered_by_id_3fc392ef_fk_core_user_id` FOREIGN KEY (`triggered_by_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `email_logs_chk_1` CHECK ((`retry_count` >= 0)),
  CONSTRAINT `email_logs_chk_2` CHECK ((`processing_duration_ms` >= 0))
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `name` varchar(200) NOT NULL,
  `subject_template` varchar(500) NOT NULL,
  `body_html_template` longtext NOT NULL,
  `body_text_template` longtext NOT NULL,
  `variables_schema` json NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_by_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`),
  KEY `email_templates_created_by_id_084dd699_fk_core_user_id` (`created_by_id`),
  KEY `email_templates_is_active_c34ce42c` (`is_active`),
  CONSTRAINT `email_templates_created_by_id_084dd699_fk_core_user_id` FOREIGN KEY (`created_by_id`) REFERENCES `core_user` (`id`)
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_number` varchar(50) NOT NULL,
  `rfq_date` date NOT NULL,
  `rfq_no` varchar(255) NOT NULL,
  `project_name` varchar(255) NOT NULL,
  `rfq_due_date` date NOT NULL,
  `rfq_due_time` time(6) NOT NULL,
  `rfq_assign_date` date NOT NULL,
  `customer_id` bigint NOT NULL,
  `division_id` bigint NOT NULL,
  `fg_type_id` bigint NOT NULL,
  `rfq_type_id` bigint NOT NULL,
  `sales_rep_id` bigint NOT NULL,
  `sbu_id` bigint NOT NULL,
  `clarification_from_cs` longtext NOT NULL,
  `clarification_to_cs` longtext NOT NULL,
  `ed_of_costing` date DEFAULT NULL,
  `ed_of_engg` date DEFAULT NULL,
  `ed_of_sales` date DEFAULT NULL,
  `remarks` longtext NOT NULL,
  `status` varchar(50) NOT NULL,
  `actual_date_of_engg` date DEFAULT NULL,
  `engg_remarks` longtext NOT NULL,
  `actual_date_of_costing` date DEFAULT NULL,
  `costing_remarks` longtext NOT NULL,
  `actual_date_of_sales` date DEFAULT NULL,
  `sales_remarks` longtext NOT NULL,
  `lost_value` decimal(15,2) DEFAULT NULL,
  `open_l1_date` date DEFAULT NULL,
  `open_l1_value` decimal(15,2) DEFAULT NULL,
  `po_no` varchar(100) NOT NULL,
  `po_receipt_date` date DEFAULT NULL,
  `po_value` decimal(15,2) DEFAULT NULL,
  `quote_date` date DEFAULT NULL,
  `quote_value` decimal(15,2) DEFAULT NULL,
  `po_document` varchar(100) DEFAULT NULL,
  `rfq_document` varchar(100) DEFAULT NULL,
  `enquiry_aging` int DEFAULT NULL,
  `quote_submission_aging` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `project_number` (`project_number`),
  KEY `enquiries_customer_id_f6232970_fk_core_customer_id` (`customer_id`),
  KEY `enquiries_division_id_4a75f5c9_fk_core_division_id` (`division_id`),
  KEY `enquiries_fg_type_id_45704877_fk_core_fg_id` (`fg_type_id`),
  KEY `enquiries_rfq_type_id_5833b193_fk_core_rfq_id` (`rfq_type_id`),
  KEY `enquiries_sbu_id_d7638358_fk_core_sbu_id` (`sbu_id`),
  KEY `enquiries_project_name_0085b99d` (`project_name`),
  KEY `enquiries_rfq_no_96b8575a` (`rfq_no`),
  KEY `enquiries_status_ec573068` (`status`),
  KEY `enquiries_enquiry_aging_b47d98df` (`enquiry_aging`),
  KEY `enquiries_quote_submission_aging_b714d4e0` (`quote_submission_aging`),
  KEY `enq_stat_rep_date_idx` (`status`,`sales_rep_id`,`rfq_date`),
  KEY `enq_rep_date_idx` (`sales_rep_id`,`rfq_date`),
  KEY `enq_stat_cust_date_idx` (`status`,`customer_id`,`rfq_date`),
  KEY `enq_created_at_desc_idx` (`created_at` DESC),
  KEY `enq_status_created_idx` (`status`,`created_at` DESC),
  KEY `enq_rfq_date_idx` (`rfq_date`),
  KEY `enq_rfq_due_date_idx` (`rfq_due_date`),
  KEY `enq_quote_date_idx` (`quote_date`),
  KEY `enq_stat_duedate_idx` (`status`,`rfq_due_date`),
  CONSTRAINT `enquiries_customer_id_f6232970_fk_core_customer_id` FOREIGN KEY (`customer_id`) REFERENCES `core_customer` (`id`),
  CONSTRAINT `enquiries_division_id_4a75f5c9_fk_core_division_id` FOREIGN KEY (`division_id`) REFERENCES `core_division` (`id`),
  CONSTRAINT `enquiries_fg_type_id_45704877_fk_core_fg_id` FOREIGN KEY (`fg_type_id`) REFERENCES `core_fg` (`id`),
  CONSTRAINT `enquiries_rfq_type_id_5833b193_fk_core_rfq_id` FOREIGN KEY (`rfq_type_id`) REFERENCES `core_rfq` (`id`),
  CONSTRAINT `enquiries_sales_rep_id_eb9b1e3a_fk_core_user_id` FOREIGN KEY (`sales_rep_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `enquiries_sbu_id_d7638358_fk_core_sbu_id` FOREIGN KEY (`sbu_id`) REFERENCES `core_sbu` (`id`),
  CONSTRAINT `check_lost_value_non_negative` CHECK ((`lost_value` >= 0)),
  CONSTRAINT `check_open_l1_value_non_negative` CHECK ((`open_l1_value` >= 0)),
  CONSTRAINT `check_po_value_non_negative` CHECK ((`po_value` >= 0)),
  CONSTRAINT `check_quote_value_non_negative` CHECK ((`quote_value` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `enquiries`
--

LOCK TABLES `enquiries` WRITE;
/*!40000 ALTER TABLE `enquiries` DISABLE KEYS */;
/*!40000 ALTER TABLE `enquiries` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `enquiry_activities`
--

DROP TABLE IF EXISTS `enquiry_activities`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `enquiry_activities` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `activity_type` varchar(20) NOT NULL,
  `description` longtext NOT NULL,
  `enquiry_id` bigint NOT NULL,
  `user_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `enquiry_activities_enquiry_id_8dd25dff_fk_enquiries_id` (`enquiry_id`),
  KEY `enquiry_activities_user_id_27f82049_fk_core_user_id` (`user_id`),
  CONSTRAINT `enquiry_activities_enquiry_id_8dd25dff_fk_enquiries_id` FOREIGN KEY (`enquiry_id`) REFERENCES `enquiries` (`id`),
  CONSTRAINT `enquiry_activities_user_id_27f82049_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `field_name` varchar(100) NOT NULL,
  `old_value` longtext,
  `new_value` longtext,
  `enquiry_id` bigint NOT NULL,
  `user_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `enquiry_audit_logs_enquiry_id_ac432c2f_fk_enquiries_id` (`enquiry_id`),
  KEY `enquiry_audit_logs_user_id_da83a062_fk_core_user_id` (`user_id`),
  CONSTRAINT `enquiry_audit_logs_enquiry_id_ac432c2f_fk_enquiries_id` FOREIGN KEY (`enquiry_id`) REFERENCES `enquiries` (`id`),
  CONSTRAINT `enquiry_audit_logs_user_id_da83a062_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `fg_part_no` varchar(100) NOT NULL,
  `description` longtext NOT NULL,
  `qty` int NOT NULL,
  `enquiry_id` bigint NOT NULL,
  `l1_value` decimal(15,2) DEFAULT NULL,
  `transcon_value` decimal(15,2) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `enquiry_fg_details_enquiry_id_153df9c3_fk_enquiries_id` (`enquiry_id`),
  CONSTRAINT `enquiry_fg_details_enquiry_id_153df9c3_fk_enquiries_id` FOREIGN KEY (`enquiry_id`) REFERENCES `enquiries` (`id`),
  CONSTRAINT `check_fg_qty_non_negative` CHECK ((`qty` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `enquiry_fg_details`
--

LOCK TABLES `enquiry_fg_details` WRITE;
/*!40000 ALTER TABLE `enquiry_fg_details` DISABLE KEYS */;
/*!40000 ALTER TABLE `enquiry_fg_details` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `export_jobs`
--

DROP TABLE IF EXISTS `export_jobs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `export_jobs` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `status` varchar(20) NOT NULL,
  `progress` int NOT NULL,
  `file_path` varchar(512) DEFAULT NULL,
  `total_records` int NOT NULL,
  `exported_records` int NOT NULL,
  `error_message` longtext,
  `started_at` datetime(6) DEFAULT NULL,
  `completed_at` datetime(6) DEFAULT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `export_jobs_user_id_241bed04_fk_core_user_id` (`user_id`),
  KEY `export_jobs_status_fa81b576` (`status`),
  CONSTRAINT `export_jobs_user_id_241bed04_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `entity_type` varchar(50) COLLATE utf8mb4_general_ci NOT NULL,
  `status` varchar(20) COLLATE utf8mb4_general_ci NOT NULL,
  `file_name` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  `file_path` varchar(512) COLLATE utf8mb4_general_ci NOT NULL,
  `file_format` varchar(10) COLLATE utf8mb4_general_ci NOT NULL,
  `total_rows` int NOT NULL,
  `processed_rows` int NOT NULL,
  `success_count` int NOT NULL,
  `error_count` int NOT NULL,
  `error_log` json NOT NULL,
  `started_at` datetime(6) DEFAULT NULL,
  `completed_at` datetime(6) DEFAULT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `import_jobs_user_id_d08f01f9_fk_core_user_id` (`user_id`),
  KEY `import_jobs_entity_type_7dab706a` (`entity_type`),
  KEY `import_jobs_status_0c381b04` (`status`),
  CONSTRAINT `import_jobs_user_id_d08f01f9_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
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
  `id` bigint NOT NULL AUTO_INCREMENT,
  `blacklisted_at` datetime(6) NOT NULL,
  `token_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_id` (`token_id`),
  CONSTRAINT `token_blacklist_blacklistedtoken_token_id_3cc7fe56_fk` FOREIGN KEY (`token_id`) REFERENCES `token_blacklist_outstandingtoken` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `token_blacklist_blacklistedtoken`
--

LOCK TABLES `token_blacklist_blacklistedtoken` WRITE;
/*!40000 ALTER TABLE `token_blacklist_blacklistedtoken` DISABLE KEYS */;
/*!40000 ALTER TABLE `token_blacklist_blacklistedtoken` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `token_blacklist_outstandingtoken`
--

DROP TABLE IF EXISTS `token_blacklist_outstandingtoken`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `token_blacklist_outstandingtoken` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `token` longtext COLLATE utf8mb4_general_ci NOT NULL,
  `created_at` datetime(6) DEFAULT NULL,
  `expires_at` datetime(6) NOT NULL,
  `user_id` bigint DEFAULT NULL,
  `jti` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_uniq` (`jti`),
  KEY `token_blacklist_outs_user_id_83bc629a_fk_core_user` (`user_id`),
  CONSTRAINT `token_blacklist_outs_user_id_83bc629a_fk_core_user` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `token_blacklist_outstandingtoken`
--

LOCK TABLES `token_blacklist_outstandingtoken` WRITE;
/*!40000 ALTER TABLE `token_blacklist_outstandingtoken` DISABLE KEYS */;
/*!40000 ALTER TABLE `token_blacklist_outstandingtoken` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user_notifications`
--

DROP TABLE IF EXISTS `user_notifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user_notifications` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `message` longtext NOT NULL,
  `is_read` tinyint(1) NOT NULL,
  `notification_type` varchar(50) NOT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `user_notifications_user_id_0ac00350_fk_core_user_id` (`user_id`),
  CONSTRAINT `user_notifications_user_id_0ac00350_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=33 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user_notifications`
--

LOCK TABLES `user_notifications` WRITE;
/*!40000 ALTER TABLE `user_notifications` DISABLE KEYS */;
INSERT INTO `user_notifications` VALUES (1,'2026-10-09 12:08:45.659843','2026-10-09 12:08:45.659943','🔔 Project TISPL-4001 has moved to stage \'Pending with Costing\'.',0,'STAGE_CHANGE',80),(2,'2026-10-09 12:08:45.659888','2026-10-09 12:08:45.659958','🔔 Project TISPL-4001 has moved to stage \'Pending with Costing\'.',0,'STAGE_CHANGE',12),(3,'2026-10-09 12:08:45.659907','2026-10-09 12:08:45.659972','🔔 Project TISPL-4001 has moved to stage \'Pending with Costing\'.',0,'STAGE_CHANGE',13),(4,'2026-10-09 12:08:45.659924','2026-10-09 12:08:45.659985','🔔 Project TISPL-4001 has moved to stage \'Pending with Costing\'.',0,'STAGE_CHANGE',14),(5,'2026-10-09 12:08:46.292885','2026-10-09 12:08:46.293020','🔔 Project TISPL-4001 has moved to stage \'Pending with Sales\'.',0,'STAGE_CHANGE',80),(6,'2026-10-09 12:08:46.292946','2026-10-09 12:08:46.293039','🔔 Project TISPL-4001 has moved to stage \'Pending with Sales\'.',0,'STAGE_CHANGE',81),(7,'2026-10-09 12:08:46.292972','2026-10-09 12:08:46.293057','🔔 Project TISPL-4001 has moved to stage \'Pending with Sales\'.',0,'STAGE_CHANGE',12),(8,'2026-10-09 12:08:46.292994','2026-10-09 12:08:46.293073','🔔 Project TISPL-4001 has moved to stage \'Pending with Sales\'.',0,'STAGE_CHANGE',13),(9,'2026-10-09 12:08:46.926795','2026-10-09 12:08:46.926871','🔔 Project TISPL-4001 has moved to stage \'Sales to Quote\'.',0,'STAGE_CHANGE',80),(10,'2026-10-09 12:08:46.926830','2026-10-09 12:08:46.926883','🔔 Project TISPL-4001 has moved to stage \'Sales to Quote\'.',0,'STAGE_CHANGE',81),(11,'2026-10-09 12:08:46.926845','2026-10-09 12:08:46.926894','🔔 Project TISPL-4001 has moved to stage \'Sales to Quote\'.',0,'STAGE_CHANGE',12),(12,'2026-10-09 12:08:46.926857','2026-10-09 12:08:46.926904','🔔 Project TISPL-4001 has moved to stage \'Sales to Quote\'.',0,'STAGE_CHANGE',13),(13,'2026-10-09 12:08:47.557822','2026-10-09 12:08:47.557929','🔔 Project TISPL-4001 has moved to stage \'Quote Submitted\'.',0,'STAGE_CHANGE',80),(14,'2026-10-09 12:08:47.557866','2026-10-09 12:08:47.557944','🔔 Project TISPL-4001 has moved to stage \'Quote Submitted\'.',0,'STAGE_CHANGE',81),(15,'2026-10-09 12:08:47.557884','2026-10-09 12:08:47.557957','🔔 Project TISPL-4001 has moved to stage \'Quote Submitted\'.',0,'STAGE_CHANGE',12),(16,'2026-10-09 12:08:47.557899','2026-10-09 12:08:47.557969','🔔 Project TISPL-4001 has moved to stage \'Quote Submitted\'.',0,'STAGE_CHANGE',13),(17,'2026-10-09 12:08:48.186354','2026-10-09 12:08:48.186430','🔔 Project TISPL-4001 has moved to stage \'Sales to Quote\'.',0,'STAGE_CHANGE',80),(18,'2026-10-09 12:08:48.186387','2026-10-09 12:08:48.186441','🔔 Project TISPL-4001 has moved to stage \'Sales to Quote\'.',0,'STAGE_CHANGE',81),(19,'2026-10-09 12:08:48.186402','2026-10-09 12:08:48.186452','🔔 Project TISPL-4001 has moved to stage \'Sales to Quote\'.',0,'STAGE_CHANGE',12),(20,'2026-10-09 12:08:48.186415','2026-10-09 12:08:48.186463','🔔 Project TISPL-4001 has moved to stage \'Sales to Quote\'.',0,'STAGE_CHANGE',13),(21,'2026-10-09 12:08:48.813797','2026-10-09 12:08:48.813871','🔔 Project TISPL-4001 has moved to stage \'Pending with Sales\'.',0,'STAGE_CHANGE',80),(22,'2026-10-09 12:08:48.813829','2026-10-09 12:08:48.813882','🔔 Project TISPL-4001 has moved to stage \'Pending with Sales\'.',0,'STAGE_CHANGE',81),(23,'2026-10-09 12:08:48.813844','2026-10-09 12:08:48.813892','🔔 Project TISPL-4001 has moved to stage \'Pending with Sales\'.',0,'STAGE_CHANGE',12),(24,'2026-10-09 12:08:48.813856','2026-10-09 12:08:48.813902','🔔 Project TISPL-4001 has moved to stage \'Pending with Sales\'.',0,'STAGE_CHANGE',13),(25,'2026-10-09 12:08:49.442216','2026-10-09 12:08:49.442316','🔔 Project TISPL-4001 has moved to stage \'Pending with Costing\'.',0,'STAGE_CHANGE',80),(26,'2026-10-09 12:08:49.442259','2026-10-09 12:08:49.442331','🔔 Project TISPL-4001 has moved to stage \'Pending with Costing\'.',0,'STAGE_CHANGE',12),(27,'2026-10-09 12:08:49.442278','2026-10-09 12:08:49.442369','🔔 Project TISPL-4001 has moved to stage \'Pending with Costing\'.',0,'STAGE_CHANGE',13),(28,'2026-10-09 12:08:49.442297','2026-10-09 12:08:49.442384','🔔 Project TISPL-4001 has moved to stage \'Pending with Costing\'.',0,'STAGE_CHANGE',14),(29,'2026-10-09 12:08:50.075091','2026-10-09 12:08:50.075204','🔔 Project TISPL-4001 has moved to stage \'Pending with Engg\'.',0,'STAGE_CHANGE',80),(30,'2026-10-09 12:08:50.075141','2026-10-09 12:08:50.075221','🔔 Project TISPL-4001 has moved to stage \'Pending with Engg\'.',0,'STAGE_CHANGE',12),(31,'2026-10-09 12:08:50.075164','2026-10-09 12:08:50.075236','🔔 Project TISPL-4001 has moved to stage \'Pending with Engg\'.',0,'STAGE_CHANGE',13),(32,'2026-10-09 12:08:50.075182','2026-10-09 12:08:50.075251','🔔 Project TISPL-4001 has moved to stage \'Pending with Engg\'.',0,'STAGE_CHANGE',14);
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

-- Dump completed on 2026-10-12 11:24:06
