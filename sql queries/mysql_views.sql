-- ============================================================
-- GLI plant - MySQL views (run as root)
-- ============================================================
USE gli_plant;

-- 1) Every stop with its duration
CREATE OR REPLACE VIEW v_downtime AS
SELECT d.id, m.color, d.reason,
       DATE_FORMAT(d.started_at, '%Y-%m-%d %H:%i:%s') AS start_time,
       DATE_FORMAT(d.ended_at, '%Y-%m-%d %H:%i:%s') AS end_time,
       TIME_FORMAT(SEC_TO_TIME(TIMESTAMPDIFF(SECOND, d.started_at, COALESCE(d.ended_at, NOW(3)))), '%H:%i:%s') AS duration
FROM downtime d
JOIN machines m ON m.id = d.machine_id;

-- 2) Total downtime per machine and reason
CREATE OR REPLACE VIEW v_downtime_total AS
SELECT m.color, d.reason,
       COUNT(*) AS stops,
       SUM(TIMESTAMPDIFF(SECOND, d.started_at, COALESCE(d.ended_at, NOW(3)))) AS total_seconds,
       TIME_FORMAT(SEC_TO_TIME(SUM(TIMESTAMPDIFF(SECOND, d.started_at, COALESCE(d.ended_at, NOW(3))))), '%H:%i:%s') AS total_time,
       TIME_FORMAT(SEC_TO_TIME(AVG(TIMESTAMPDIFF(SECOND, d.started_at, COALESCE(d.ended_at, NOW(3))))), '%H:%i:%s') AS average_time
FROM downtime d
JOIN machines m ON m.id = d.machine_id
GROUP BY m.color, d.reason;

-- 3) Downtime per day and machine (a stop counts on the day it started)
CREATE OR REPLACE VIEW v_downtime_daily AS
SELECT DATE(d.started_at) AS day, m.color,
       COUNT(*) AS stops,
       SUM(TIMESTAMPDIFF(SECOND, d.started_at, COALESCE(d.ended_at, NOW(3)))) AS total_seconds,
       TIME_FORMAT(SEC_TO_TIME(SUM(TIMESTAMPDIFF(SECOND, d.started_at, COALESCE(d.ended_at, NOW(3))))), '%H:%i:%s') AS total_time,
       SUM(d.ended_at IS NULL) AS open_stops
FROM downtime d
JOIN machines m ON m.id = d.machine_id
GROUP BY DATE(d.started_at), m.color;

-- 4) Production per day and color
CREATE OR REPLACE VIEW v_production_daily AS
SELECT DATE(p.ts) AS day, m.color,
       SUM(CASE WHEN p.part_type = 'LID'  THEN p.qty ELSE 0 END) AS lids,
       SUM(CASE WHEN p.part_type = 'BASE' THEN p.qty ELSE 0 END) AS bases
FROM production p
JOIN machines m ON m.id = p.machine_id
GROUP BY DATE(p.ts), m.color;
