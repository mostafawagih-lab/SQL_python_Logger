import mysql.connector
import pyodbc

# ---------- MySQL settings ----------
MYSQL = {
    "host": "localhost",
    "port": 3306,
    "user": "plant_logger",
    "password": "******",
    "database": "gli_plant",
}

# ---------- MS SQL settings (Windows login, no password) ----------
MSSQL = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=gli_plant;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def connect_mysql():
    return mysql.connector.connect(**MYSQL)


def connect_mssql():
    return pyodbc.connect(MSSQL, timeout=5)
