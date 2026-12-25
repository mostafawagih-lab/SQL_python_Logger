-- ============================================================
-- GLI plant - MS SQL views (run in SSMS)
-- ============================================================
USE gli_plant;
GO

-- 0) Helper: seconds -> HH:MM:SS (also above 24 hours)
CREATE OR ALTER FUNCTION dbo.fn_hms (@s BIGINT)
RETURNS VARCHAR(12)
AS
BEGIN
  RETURN CONCAT(FORMAT(@s / 3600, '00'), ':',
                FORMAT((@s % 3600) / 60, '00'), ':',
                FORMAT(@s % 60, '00'));
END;
GO

-- 1) Every stop with its duration
CREATE OR ALTER VIEW v_downtime AS
SELECT d.id, m.color, d.reason,
       CONVERT(VARCHAR(19), d.started_at, 120) AS start_time,
       CONVERT(VARCHAR(19), d.ended_at, 120) AS end_time,
       dbo.fn_hms(t.seconds) AS duration
FROM downtime d
JOIN machines m ON m.id = d.machine_id
CROSS APPLY (SELECT DATEDIFF_BIG(MILLISECOND, d.started_at, COALESCE(d.ended_at, SYSDATETIME())) / 1000 AS seconds) t;
GO

-- 2) Total downtime per machine and reason
CREATE OR ALTER VIEW v_downtime_total AS
SELECT m.color, d.reason,
       COUNT(*) AS stops,
       SUM(t.seconds) AS total_seconds,
       dbo.fn_hms(SUM(t.seconds)) AS total_time,
       dbo.fn_hms(AVG(t.seconds)) AS average_time
FROM downtime d
JOIN machines m ON m.id = d.machine_id
CROSS APPLY (SELECT DATEDIFF_BIG(MILLISECOND, d.started_at, COALESCE(d.ended_at, SYSDATETIME())) / 1000 AS seconds) t
GROUP BY m.color, d.reason;
GO

-- 3) Downtime per day and machine (a stop counts on the day it started)
CREATE OR ALTER VIEW v_downtime_daily AS
SELECT CAST(d.started_at AS DATE) AS day, m.color,
       COUNT(*) AS stops,
       SUM(t.seconds) AS total_seconds,
       dbo.fn_hms(SUM(t.seconds)) AS total_time,
       SUM(CASE WHEN d.ended_at IS NULL THEN 1 ELSE 0 END) AS open_stops
FROM downtime d
JOIN machines m ON m.id = d.machine_id
CROSS APPLY (SELECT DATEDIFF_BIG(MILLISECOND, d.started_at, COALESCE(d.ended_at, SYSDATETIME())) / 1000 AS seconds) t
GROUP BY CAST(d.started_at AS DATE), m.color;
GO

-- 4) Production per day and color
CREATE OR ALTER VIEW v_production_daily AS
SELECT CAST(p.ts AS DATE) AS day, m.color,
       SUM(CASE WHEN p.part_type = 'LID'  THEN p.qty ELSE 0 END) AS lids,
       SUM(CASE WHEN p.part_type = 'BASE' THEN p.qty ELSE 0 END) AS bases
FROM production p
JOIN machines m ON m.id = p.machine_id
GROUP BY CAST(p.ts AS DATE), m.color;
GO
