-- ============================================================
-- GLI plant - MySQL tables (run once as root)
-- ============================================================
CREATE DATABASE IF NOT EXISTS gli_plant CHARACTER SET utf8mb4;
USE gli_plant;

-- 1) The three machines
CREATE TABLE machines (
  id    TINYINT UNSIGNED PRIMARY KEY,
  color VARCHAR(10) NOT NULL UNIQUE
);
INSERT INTO machines (id, color) VALUES (1, 'Metal'), (2, 'Blue'), (3, 'Green');

-- 2) Production: one row per piece
CREATE TABLE production (
  id         BIGINT AUTO_INCREMENT PRIMARY KEY,
  ts         DATETIME(3) NOT NULL,
  machine_id TINYINT UNSIGNED NOT NULL,
  part_type  VARCHAR(4) NOT NULL,
  qty        INT NOT NULL,
  CONSTRAINT fk_production_machine FOREIGN KEY (machine_id) REFERENCES machines(id),
  CONSTRAINT ck_production_part CHECK (part_type IN ('RAW', 'LID', 'BASE'))
);

-- 3) Machine errors: one row per error, cleared_at = NULL while it is active
CREATE TABLE machine_errors (
  id          BIGINT AUTO_INCREMENT PRIMARY KEY,
  machine_id  TINYINT UNSIGNED NOT NULL,
  part_type   VARCHAR(4) NULL,
  cause       VARCHAR(100) NULL,             -- written by hand after the check
  occurred_at DATETIME(3) NOT NULL,
  cleared_at  DATETIME(3) NULL,
  CONSTRAINT fk_errors_machine FOREIGN KEY (machine_id) REFERENCES machines(id),
  CONSTRAINT ck_errors_part CHECK (part_type IN ('LID', 'BASE')),
  CONSTRAINT ck_errors_time CHECK (cleared_at >= occurred_at)
);

-- 4) Downtime: one row per stop, ended_at = NULL while the machine is stopped
CREATE TABLE downtime (
  id         BIGINT AUTO_INCREMENT PRIMARY KEY,
  machine_id TINYINT UNSIGNED NOT NULL,
  reason     VARCHAR(20) NOT NULL,
  error_id   BIGINT NULL,                    -- filled when reason = ERROR
  started_at DATETIME(3) NOT NULL,
  ended_at   DATETIME(3) NULL,
  CONSTRAINT fk_downtime_machine FOREIGN KEY (machine_id) REFERENCES machines(id),
  CONSTRAINT fk_downtime_error FOREIGN KEY (error_id) REFERENCES machine_errors(id),
  CONSTRAINT ck_downtime_reason CHECK (reason IN ('ERROR', 'MANUAL', 'STORE_FULL', 'PLANT_STOP')),
  CONSTRAINT ck_downtime_time CHECK (ended_at >= started_at)
);

-- 5) User for the Python program: no DELETE, no table changes
-- CREATE USER 'plant_logger'@'localhost' IDENTIFIED BY '<your password>';
-- GRANT SELECT, INSERT, UPDATE ON gli_plant.* TO 'plant_logger'@'localhost';
