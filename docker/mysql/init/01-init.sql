-- Quanshui Database Initialization Script
-- This script runs on first MySQL container startup.

CREATE DATABASE IF NOT EXISTS quanshui CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE quanshui;

-- Grant privileges (user is already created via MYSQL_USER env var)
GRANT ALL PRIVILEGES ON quanshui.* TO 'quanshui'@'%';
FLUSH PRIVILEGES;
