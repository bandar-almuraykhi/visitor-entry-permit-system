-- Create Database
CREATE DATABASE IF NOT EXISTS visitor_permit_db
CHARACTER SET utf8mb4;

USE visitor_permit_db;

-- Drop Existing Tables in Dependency Order
DROP TABLE IF EXISTS entry_logs;
DROP TABLE IF EXISTS permit_reviews;
DROP TABLE IF EXISTS permits;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS roles;


-- 1. Roles Table
CREATE TABLE roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(30) NOT NULL UNIQUE
);


-- 2. Users Table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (role_id) REFERENCES roles(id)
);


-- 3. Permits Table
CREATE TABLE permits (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    national_id VARCHAR(30) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    company VARCHAR(100) NOT NULL,
    purpose TEXT NOT NULL,
    valid_from DATETIME NOT NULL,
    valid_to DATETIME NOT NULL,

    status ENUM(
        'PENDING',
        'APPROVED',
        'REJECTED',
        'USED',
        'EXPIRED'
    ) NOT NULL DEFAULT 'PENDING',

    permit_code VARCHAR(50) UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id),

    CHECK (valid_to > valid_from)
);


-- 4. Permit Reviews Table
CREATE TABLE permit_reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    permit_id INT NOT NULL UNIQUE,
    admin_id INT NOT NULL,
    decision ENUM('APPROVED', 'REJECTED') NOT NULL,
    rejection_reason TEXT,
    reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (permit_id) REFERENCES permits(id),
    FOREIGN KEY (admin_id) REFERENCES users(id),

    CHECK (
        decision = 'APPROVED'
        OR (
            rejection_reason IS NOT NULL
            AND CHAR_LENGTH(TRIM(rejection_reason)) > 0
        )
    )
);


-- 5. Entry Logs Table
CREATE TABLE entry_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    permit_id INT NOT NULL,
    entry_guard_id INT NOT NULL,
    exit_guard_id INT,
    entry_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    exit_time DATETIME,

    FOREIGN KEY (permit_id) REFERENCES permits(id),
    FOREIGN KEY (entry_guard_id) REFERENCES users(id),
    FOREIGN KEY (exit_guard_id) REFERENCES users(id),

    CHECK (exit_time IS NULL OR exit_time >= entry_time)
);


-- Insert Default User Roles
INSERT INTO roles (name)
VALUES
    ('visitor'),
    ('admin'),
    ('security_guard');


-- Create Indexes
CREATE INDEX idx_permits_status
ON permits(status);

CREATE INDEX idx_permits_user_validity
ON permits(user_id, status, valid_from, valid_to);

CREATE INDEX idx_entry_logs_entry_time
ON entry_logs(entry_time);