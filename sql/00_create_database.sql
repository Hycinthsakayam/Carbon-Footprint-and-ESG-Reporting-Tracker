/* =====================================================================
   Carbon Footprint and ESG Reporting Tracker
   Script 00 - Create the database (T-SQL / Microsoft SQL Server)
   Run this first (in SSMS: open the file and press Execute).
   ===================================================================== */
USE master;
GO

IF DB_ID(N'CarbonESGDB') IS NULL
BEGIN
    CREATE DATABASE CarbonESGDB;
END
GO

PRINT 'Database CarbonESGDB is ready.';
GO
