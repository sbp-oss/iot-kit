-- Run as administrator on Pi, in a separate schema. Existing iot_db untouched.
CREATE DATABASE IF NOT EXISTS iot_exam;
USE iot_exam;
CREATE TABLE IF NOT EXISTS hub_samples (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 timestamp DOUBLE NOT NULL, source VARCHAR(20) NOT NULL,
 payload LONGTEXT NOT NULL CHECK (JSON_VALID(payload)),
 INDEX (source,timestamp)
);
