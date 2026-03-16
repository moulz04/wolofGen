import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def setup_db():
    try:
        # Connect to default postgres DB
        conn = psycopg2.connect(
            dbname='postgres',
            user='postgres',
            password='passer',
            host='localhost'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        # Check if DB exists
        cur.execute("SELECT 1 FROM pg_database WHERE datname = 'wolofsub'")
        exists = cur.fetchone()
        
        if not exists:
            cur.execute("CREATE DATABASE wolofsub")
            print("Database 'wolofsub' created successfully.")
        else:
            print("Database 'wolofsub' already exists.")
            
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error during DB setup: {e}")

if __name__ == "__main__":
    setup_db()
