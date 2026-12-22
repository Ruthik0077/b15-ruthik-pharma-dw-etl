# ============================================================
# SCRIPT NAME        : db_connector.py
#
# OBJECTIVE          : Create MySQL connections and manage database transactions.
#
# INPUT              : config.ini or environment variables
#
# OUTPUT             : MySQL database connection
#
# LOG OUTPUT         : logs/<script>_YYYYMMDD_HHMMSS_microseconds.log
# CREATED BY         : Ruthik
# CREATED DATE       : 2026-12-21
# MODIFIED BY        : Ruthik
# ============================================================

# ============================================================
# PSEUDOCODE
# ============================================================
#
# START
#
# 1. Read connection settings.
#
# 2. Create the database and connection pool when requested.
#
# 3. Execute schema and seed scripts.
#
# 4. Commit or roll back each load.
#
# END
# ============================================================


"""MySQL connection, result and transaction helpers."""
import os
import re
import configparser
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
import mysql.connector
from mysql.connector.pooling import MySQLConnectionPool

ROOT=Path(__file__).resolve().parents[1]

# ============================================================
# STEP 1: NORMALIZE
# ============================================================

def normalize(value):
    if isinstance(value,datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value,date):
        return value.isoformat()
    return value

# ============================================================
# STEP 2: ROW
# ============================================================

class Row(tuple):
    def __new__(cls, values, columns):
        obj=super().__new__(cls, (normalize(v) for v in values))
        obj.columns=columns
        return obj
    def keys(self):
        return self.columns
    def __getitem__(self, key):
        return super().__getitem__(self.columns.index(key) if isinstance(key,str) else key)

# ============================================================
# STEP 3: RESULT
# ============================================================

class Result:
    def __init__(self, description, rows):
        self.description=description
        self.rows=rows
        self.index=0
    def fetchone(self):
        if self.index>=len(self.rows):
            return None
        row=self.rows[self.index]
        self.index+=1
        return row
    def fetchall(self):
        rows=self.rows[self.index:]
        self.index=len(self.rows)
        return rows
    def __iter__(self):
        return iter(self.fetchall())

# ============================================================
# STEP 4: DATABASE
# ============================================================

class Database:
    def __init__(self, connection, pool):
        self.connection=connection
        self.pool=pool
    def execute(self, sql, params=()):
        cursor=self.connection.cursor(buffered=True)
        try:
            cursor.execute(sql.replace("?","%s"),params)
            desc=cursor.description
            cols=[d[0] for d in desc] if desc else []
            return Result(desc,[Row(r,cols) for r in cursor.fetchall()] if desc else [])
        finally:
            cursor.close()
    def executemany(self,sql,params):
        cursor=self.connection.cursor()
        try:
            cursor.executemany(sql.replace("?","%s"),params)
        finally:
            cursor.close()
    def close(self):
        self.connection.close()
        self.pool=None

# ============================================================
# STEP 5: DATABASE NAME
# ============================================================

def database_name(name=None):
    config=read_config()
    name=name or os.environ.get("MYSQL_DATABASE",config.get("database","commercial_pharma_case"))
    if not re.fullmatch(r"[A-Za-z0-9_]{1,64}",name):
        raise ValueError("Invalid MySQL database name")
    return name

# ============================================================
# STEP 6: READ CONFIG
# ============================================================

def read_config():
    config=configparser.ConfigParser(interpolation=None)
    config.read(ROOT/"config.ini",encoding="utf8")
    return config["mysql"] if config.has_section("mysql") else {}

# ============================================================
# STEP 7: CONNECT
# ============================================================

def connect(name=None,create=False):
    name=database_name(name)
    config=read_config()
    user=os.environ.get("MYSQL_USER",config.get("user",""))
    if not user:
        raise ValueError("Set the MySQL user in config.ini or MYSQL_USER")
    options=dict(host=os.environ.get("MYSQL_HOST",config.get("host","127.0.0.1")),
                 port=int(os.environ.get("MYSQL_PORT",config.get("port","3306"))),
                 user=user,password=os.environ.get("MYSQL_PASSWORD",config.get("password","")),
                 autocommit=True,charset="utf8mb4")
    if create:
        server=mysql.connector.connect(**options)
        try:
            cur=server.cursor()
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
            cur.close()
        finally:
            server.close()
    pool=MySQLConnectionPool(pool_name="pharma_etl",pool_size=1,database=name,**options)
    return Database(pool.get_connection(),pool)

# ============================================================
# STEP 8: INITIALIZE
# ============================================================

def initialize(db):
    for filename in ("01_create_tables.sql","02_seed_control_and_defaults.sql"):
        for statement in (ROOT/"ddl"/filename).read_text(encoding="utf8").split(";"):
            if statement.strip():
                db.execute(statement)

# ============================================================
# STEP 9: TRANSACTION
# ============================================================

@contextmanager
def transaction(db):
    db.connection.start_transaction()
    try:
        yield
        db.connection.commit()
    except Exception:
        db.connection.rollback()
        raise
