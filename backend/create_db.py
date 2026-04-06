import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

try:
    con = psycopg2.connect(dbname='postgres', user='postgres', password='jeevan', host='localhost')
    con.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = con.cursor()
    cursor.execute('CREATE DATABASE docprocessor')
    print("Database 'docprocessor' created successfully!")
except psycopg2.errors.DuplicateDatabase:
    print("Database 'docprocessor' already exists.")
except Exception as e:
    print(f"Error: {e}")
finally:
    if 'cursor' in locals() and cursor:
        cursor.close()
    if 'con' in locals() and con:
        con.close()
