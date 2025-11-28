import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

load_dotenv()

def create_db_connection():
    """Create and return a MySQL database connection."""
    try:
        connection = mysql.connector.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            user=os.getenv('DB_USER', 'root'),
            password=os.getenv('DB_PASSWORD', ''),
            database=os.getenv('DB_NAME', 'job_prediction')
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def create_server_connection():
    """Create connection to MySQL server (no database selected)."""
    try:
        connection = mysql.connector.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            user=os.getenv('DB_USER', 'root'),
            password=os.getenv('DB_PASSWORD', '')
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"Error connecting to MySQL Server: {e}")
        return None

def init_db():
    """Initialize the database and tables."""
    # First, create database if not exists
    conn = create_server_connection()
    if conn:
        try:
            cursor = conn.cursor()
            db_name = os.getenv('DB_NAME', 'job_prediction')
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
            print(f"Database '{db_name}' checked/created.")
        except Error as e:
            print(f"Error creating database: {e}")
        finally:
            cursor.close()
            conn.close()

    # Now connect to the database and create tables
    conn = create_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            # User Info Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS userinfo (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(255) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    experience INT NOT NULL,
                    designation VARCHAR(255) NOT NULL,
                    skills TEXT NOT NULL,
                    INDEX idx_username (username),
                    INDEX idx_email (email)
                )
            """)

            # Companies Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS companies (
                    company_id INT PRIMARY KEY,
                    company_pwd VARCHAR(255) NOT NULL,
                    company VARCHAR(255) NOT NULL,
                    domain VARCHAR(255) NOT NULL,
                    INDEX idx_company_id (company_id)
                )
            """)

            # Recommendations Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS recommendations (
                    rec_id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    job_id INT NOT NULL,
                    company_id INT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES userinfo(id),
                    FOREIGN KEY (company_id) REFERENCES companies(company_id),
                    INDEX idx_user_id (user_id),
                    INDEX idx_company_id (company_id)
                )
            """)
            
            conn.commit()
            print("Tables created successfully.")
            
            # Populate companies if empty
            cursor.execute("SELECT COUNT(*) FROM companies")
            if cursor.fetchone()[0] == 0:
                populate_companies(conn)
                
        except Error as e:
            print(f"Error initializing tables: {e}")
        finally:
            cursor.close()
            conn.close()

def populate_companies(conn):
    """Populate companies table with initial data."""
    companies_data = [
        (10001, 'tatacons', 'Tata Consultancy Services', 'tcs.com'),
        (10002, 'infosys', 'Infosys', 'infosys.com'),
        (10003, 'wipro', 'Wipro', 'wipro.com'),
        (10004, 'hcltech', 'Hcl Technologies', 'hcltech.com'),
        (10005, 'techmahi', 'Tech Mahindra', 'techmahindra.com'),
        (10006, 'mphasis', 'Mphasis', 'mphasis.com'),
        (10007, 'ltinfo', 'L&T Infotech', 'lntinfotech.com'),
        (10008, 'accenture', 'Accenture', 'accenture.com'),
        (10009, 'hexaware', 'Hexaware Technologies', 'hexaware.com'),
        (10010, 'cognizant', 'Cognizant', 'cognizant.com'),
        (10011, 'capgemini', 'Capgemini', 'capgemini.com'),
        (10012, 'rolta', 'Rolta', 'rolta.com'),
        (10013, '3iinfo', '3I Infotech', '3i-infotech.com'),
        (10014, 'itcinfo', 'Itc Infotech', 'itcinfotech.com'),
        (10015, 'sonata', 'Sonata Software', 'sonata-software.com'),
        (10016, 'oracle', 'Oracle', 'oracle.com'),
        (10017, 'amdocs', 'Amdocs', 'amdocs.com'),
        (10018, 'ibm', 'IBM', 'ibm.com'),
        (10019, 'amazon', 'Amazon', 'amazon.com'),
        (10020, 'persistent', 'Persistent Systems', 'persistent.com'),
        (10021, 'concentrix', 'Concentrix', 'concentrix.com'),
        (10022, 'mindtree', 'LTIMindtree', 'mindtree.com'),
        (10023, 'birlasoft', 'Birlasoft', 'birlasoft.com'),
        (10024, 'cybage', 'Cybage', 'cybage.com'),
        (10025, 'datamatics', 'Datamatics', 'datamatics.com'),
        (10026, 'zensar', 'Zensar Technologies', 'zensar.com'),
        (10027, 'hyperlink', 'Hyperlink InfoSystem', 'hyperlinkinfosystem.com'),
        (10028, 'cisco', 'Cisco', 'cisco.com'),
        (10029, 'deloitte', 'Deloitte', 'deloitte.com'),
        (10030, 'sap', 'SAP', 'sap.com'),
        (10031, 'atos', 'Atos', 'atos.net'),
        (10032, 'microsoft', 'Microsoft Corporation', 'microsoft.com'),
        (10033, 'godrej', 'Godrej Infotech', 'godrejinfotech.com'),
        (10034, 'thoughtworks', 'Thoughtworks', 'thoughtworks.com'),
        (10035, 'collabera', 'Collabera', 'collabera.com'),
        (10036, 'eclerx', 'eClerx', 'eclerx.com'),
        (10037, 'zohocorp', 'Zoho Corporation', 'zohocorp.com'),
        (10038, 'globant', 'Globant', 'globant.com'),
        (10039, 'epam', 'EPAM Systems', 'epam.com'),
        (10040, 'fueled', 'Fueled', 'fueled.com'),
        (10041, 'quesscorp', 'Quess Corp Limited', 'quesscorp.com'),
        (10042, 'trigyn', 'Trigyn Technologies', 'trigyn.com'),
        (10043, 'redington', 'Redington India Ltd', 'redingtongroup.com'),
        (10044, 'hp', 'HP', 'hp.com'),
        (10045, 'xerox', 'Xerox', 'xerox.com'),
        (10046, 'unisys', 'Unisys', 'unisys.com'),
        (10047, 'justdial', 'Just Dial Limited', 'justdial.com'),
        (10048, 'sifytech', 'Sify Technologies Limited', 'sifycorp.com'),
        (10049, 'microland', 'Microland Limited', 'microland.com'),
        (10050, 'kpit', 'Kpit', 'kpit.com'),
    ]
    
    cursor = conn.cursor()
    try:
        cursor.executemany("""
            INSERT INTO companies (company_id, company_pwd, company, domain)
            VALUES (%s, %s, %s, %s)
        """, companies_data)
        conn.commit()
        print(f"Populated {len(companies_data)} companies.")
    except Error as e:
        print(f"Error populating companies: {e}")
    finally:
        cursor.close()
