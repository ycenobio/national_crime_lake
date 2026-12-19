/*M!999999\- enable the sandbox mode */ 

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*M!100616 SET @OLD_NOTE_VERBOSITY=@@NOTE_VERBOSITY, NOTE_VERBOSITY=0 */;
DROP TABLE IF EXISTS `access_audit_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `access_audit_log` (
  `audit_id` bigint(20) NOT NULL AUTO_INCREMENT,
  `event_time` timestamp NULL DEFAULT current_timestamp(),
  `username` varchar(64) NOT NULL DEFAULT 'anonymous',
  `client_ip` varchar(45) NOT NULL,
  `user_agent` varchar(255) DEFAULT NULL,
  `device_type` varchar(20) DEFAULT NULL,
  `http_method` varchar(10) NOT NULL,
  `endpoint` varchar(255) NOT NULL,
  `query_params` text DEFAULT NULL,
  `rows_returned` int(11) DEFAULT NULL,
  `response_status` int(11) DEFAULT NULL,
  PRIMARY KEY (`audit_id`),
  KEY `idx_audit_time` (`event_time`),
  KEY `idx_audit_user` (`username`),
  KEY `idx_audit_ip` (`client_ip`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `incidents`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `incidents` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `city` varchar(50) NOT NULL,
  `state_code` char(2) NOT NULL,
  `source_incident_id` varchar(64) NOT NULL,
  `date_occ` date DEFAULT NULL,
  `time_occ` time DEFAULT NULL,
  `district_or_area` varchar(100) DEFAULT NULL,
  `crime_code` varchar(32) DEFAULT NULL,
  `crime_category` varchar(255) DEFAULT NULL,
  `premise_desc` varchar(255) DEFAULT NULL,
  `weapon_desc` varchar(255) DEFAULT NULL,
  `status_desc` varchar(100) DEFAULT NULL,
  `location_address` varchar(255) DEFAULT NULL,
  `lat` decimal(10,6) DEFAULT NULL,
  `lon` decimal(10,6) DEFAULT NULL,
  `ingested_at` timestamp NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_city_incident` (`city`,`source_incident_id`),
  KEY `idx_city_date` (`city`,`date_occ`),
  KEY `idx_city_category` (`city`,`crime_category`(100)),
  KEY `idx_district` (`city`,`district_or_area`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `missing_persons`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `missing_persons` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `source_agency` varchar(64) NOT NULL,
  `external_case_id` varchar(128) NOT NULL,
  `full_name` varchar(255) NOT NULL,
  `jurisdiction` varchar(128) DEFAULT NULL,
  `state_code` varchar(16) DEFAULT NULL,
  `date_missing` date DEFAULT NULL,
  `sex` varchar(32) DEFAULT NULL,
  `race` varchar(64) DEFAULT NULL,
  `hair_eyes` varchar(128) DEFAULT NULL,
  `status` varchar(32) NOT NULL DEFAULT 'ACTIVE',
  `bulletin_url` varchar(512) DEFAULT NULL,
  `summary` text DEFAULT NULL,
  `last_verified_at` timestamp NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_agency_case` (`source_agency`,`external_case_id`),
  KEY `idx_state_status` (`state_code`,`status`),
  KEY `idx_name` (`full_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*M!100616 SET NOTE_VERBOSITY=@OLD_NOTE_VERBOSITY */;


CREATE TABLE IF NOT EXISTS `crime_incidents` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `source_agency` varchar(64) NOT NULL,
  `external_incident_id` varchar(128) NOT NULL,
  `city` varchar(128) NOT NULL,
  `state_code` varchar(16) NOT NULL,
  `occurred_at` datetime DEFAULT NULL,
  `reported_at` datetime DEFAULT NULL,
  `crime_category` varchar(128) NOT NULL,
  `crime_description` varchar(255) NOT NULL,
  `location_area` varchar(128) DEFAULT NULL,
  `latitude` decimal(10,7) DEFAULT NULL,
  `longitude` decimal(10,7) DEFAULT NULL,
  `status` varchar(64) DEFAULT 'OPEN',
  `ingested_at` timestamp NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_agency_incident` (`source_agency`,`external_incident_id`),
  KEY `idx_city_category` (`city`,`crime_category`),
  KEY `idx_occurred_at` (`occurred_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
