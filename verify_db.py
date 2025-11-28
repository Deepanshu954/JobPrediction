from database import init_db, create_db_connection

print("Verifying database setup...")
try:
    init_db()
    conn = create_db_connection()
    if conn:
        print("Connection successful!")
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")
        tables = [table[0] for table in cursor.fetchall()]
        print(f"Tables found: {tables}")
        
        expected_tables = {'userinfo', 'companies', 'recommendations'}
        if expected_tables.issubset(set(tables)):
            print("All expected tables are present.")
        else:
            print(f"Missing tables: {expected_tables - set(tables)}")
            
        cursor.close()
        conn.close()
    else:
        print("Failed to connect to database.")
except Exception as e:
    print(f"Verification failed: {e}")
