from flask import Flask, request, render_template, redirect, url_for, session, jsonify
import os
from werkzeug.security import generate_password_hash, check_password_hash
from jobs1 import recommend_jobs
import pandas as pd
from database import create_db_connection, init_db
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Flask secret key for sessions
app.secret_key = os.getenv('SECRET_KEY', 'your_secret_key')

@app.route('/')
@app.route('/welcome')
def welcome():
    return render_template('welcome.html')

@app.route('/choice')
def choice():
    return render_template('choice.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        # Ensure all fields are provided
        if not username or not password:
            return render_template('login.html', error='missing_fields')

        conn = create_db_connection()
        if conn:
            try:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT password, name, email, experience, designation, skills FROM userinfo WHERE username = %s", (username,))
                user = cur.fetchone()
                if user is None:
                    return render_template('login.html', error='username_not_found')
                elif not check_password_hash(user['password'], password):
                    return render_template('login.html', error='incorrect_password')
                else:
                    session['username'] = username  # Store username in session
                    # Pass user details to viewprofile.html
                    return redirect(url_for('view_profile', username=username))
            finally:
                cur.close()
                conn.close()

    return render_template('login.html')

@app.route('/logout')
def logout():
    # Clear the user session
    session.clear()
    # Redirect to login page
    return redirect(url_for('welcome'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        name = request.form.get('name', '')
        email = request.form.get('email', '')
        experience_str = request.form.get('experience', '0')
        designation = request.form.get('designation', '')
        skills = request.form.get('skills', '')
        
        # Validate required fields
        if not username or not password or not name or not email:
            return render_template('signup.html', error="missing_fields")
        
        # Convert experience to integer
        try:
            experience = int(experience_str) if experience_str.isdigit() else 0
        except (ValueError, AttributeError):
            experience = 0

        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        conn = create_db_connection()
        if conn:
            try:
                cur = conn.cursor(dictionary=True)
                # Check if username exists
                cur.execute("SELECT id FROM userinfo WHERE username = %s", (username,))
                if cur.fetchone():
                    return render_template('signup.html', error="username_exists")
                # Insert new user if username does not exist
                cur.execute("""
                    INSERT INTO userinfo (username, password, name, email, experience, designation, skills)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (username, hashed_password, name, email, experience, designation, skills))
                conn.commit()
                user_id = cur.lastrowid
                session['user_id'] = user_id
                session['username'] = username  # Store username in session
                return redirect(url_for('view_profile', username=username))
            except Exception as e:
                print(f"Error signing up: {e}")
            finally:
                cur.close()
                conn.close()
    return render_template('signup.html')


@app.route('/view_profile/<username>')
def view_profile(username):
    conn = create_db_connection()
    if conn:
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT username, name, email, experience, designation, skills FROM userinfo WHERE username = %s", (username,))
            user_details = cur.fetchone()
            if user_details:
                return render_template('viewprofile.html', 
                                     username=user_details['username'], 
                                     name=user_details['name'], 
                                     email=user_details['email'], 
                                     experience=user_details['experience'], 
                                     designation=user_details['designation'], 
                                     skills=user_details['skills'])
            else:
                # Handle case where user details are not found
                return redirect(url_for('signup'))
        finally:
            cur.close()
            conn.close()

@app.route('/recommend_jobs')
def recommend_jobs_route():
    username = session.get('username')
    if not username:
        return redirect(url_for('login'))

    skills = request.args.get('skills', '').strip()
    designation = request.args.get('designation', '').strip()
    experience = request.args.get('experience', '0').strip()
    
    # Validate inputs
    if not skills or not designation:
        return render_template('recommendations.html', 
                             recommendations=[{"message": "Please provide both skills and designation."}], 
                             username=username)
    
    try:
        experience = int(experience) if experience.isdigit() else 0
    except (ValueError, AttributeError):
        experience = 0

    recommendations = recommend_jobs(skills, designation, experience)

    conn = create_db_connection()
    if conn and recommendations:
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT id FROM userinfo WHERE username = %s", (username,))
            user_id_row = cur.fetchone()
            user_id = user_id_row['id'] if user_id_row else None

            for job in recommendations:
                company_id = job.get('company id')
                job_id_raw = job.get('job id')
                
                # Skip if essential fields are missing
                if not company_id or not job_id_raw:
                    continue
                
                # Convert job_id to integer safely
                try:
                    job_id = int(job_id_raw)
                except (ValueError, TypeError):
                    print(f"Invalid job_id: {job_id_raw}, skipping...")
                    continue
                
                # Convert company_id to integer if needed
                try:
                    company_id = int(company_id) if not isinstance(company_id, int) else company_id
                except (ValueError, TypeError):
                    print(f"Invalid company_id: {company_id}, skipping...")
                    continue
                
                if company_id:
                    try:
                        cur.execute("SELECT company, domain FROM companies WHERE company_id = %s", (company_id,))
                        company_info = cur.fetchone()
                        if company_info:
                            job['Company'] = company_info['company']
                            job['Domain'] = company_info['domain']
                    except Exception as e:
                        print(f"Database query failed due to: {e}")

                if user_id and company_id:
                    cur.execute("""
                        SELECT rec_id FROM recommendations
                        WHERE user_id = %s AND job_id = %s AND company_id = %s;
                    """, (user_id, job_id, company_id))
                    if not cur.fetchone():
                        try:
                            cur.execute("""
                                INSERT INTO recommendations (user_id, job_id, company_id)
                                VALUES (%s, %s, %s);
                            """, (user_id, job_id, company_id))
                        except Exception as e:
                            print(f"Failed to insert recommendation due to: {e}")

            conn.commit()
        except Exception as e:
            print(f"Error processing recommendations: {e}")
        finally:
            cur.close()
            conn.close()

    if not recommendations:
        recommendations = [{"message": "No recommendations found!"}]

    return render_template('recommendations.html', recommendations=recommendations, username=username)

@app.route('/recruiter_login', methods=['GET', 'POST'])
def recruiter_login():
    if request.method == 'POST':
        company_id_str = request.form.get('companyid')
        company_password = request.form.get('companypassword')

        # Ensure all fields are provided
        if not company_id_str or not company_password:
            return render_template('recruiter_login.html', error='missing_fields')

        # Convert company_id to integer
        try:
            company_id = int(company_id_str)
        except (ValueError, TypeError):
            return render_template('recruiter_login.html', error='invalid_company_id')

        conn = create_db_connection()
        if conn:
            try:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT company_pwd, company, domain FROM companies WHERE company_id = %s", (company_id,))
                company_info = cur.fetchone()
                if company_info is None:
                    # Alert if the company ID does not exist
                    return render_template('recruiter_login.html', error='id_not_found')
                elif company_password != company_info['company_pwd']:
                    # Alert if the password is incorrect for the given company ID
                    return render_template('recruiter_login.html', error='incorrect_password')
                else:
                    # Assuming you want to store the company ID in the session like the username in the user login
                    session['company_id'] = company_id
                    session['company'] = company_info['company']  # Storing company name
                    session['domain'] = company_info['domain']  # Storing domain
                    # Redirect to recruiter's dashboard or appropriate page after successful login
                    return redirect(url_for('dashboard'))
            finally:
                cur.close()
                conn.close()
    return render_template('recruiter_login.html')

@app.route('/dashboard')
def dashboard():
    # Fetch company name and domain from session
    company = session.get('company')
    domain = session.get('domain')
    return render_template('dashboard.html', company=company, domain=domain)

@app.route('/job_postings')
def job_postings():
    company = session.get('company')
    company_id = session.get('company_id')
    if not company_id:
        # Redirect to login or display an error message
        return redirect(url_for('recruiter_login'))

    try:
        # Read the CSV file with proper path handling
        csv_path = 'jobs_info.csv'
        if not os.path.exists(csv_path):
            csv_path = os.path.join(os.path.dirname(__file__), 'jobs_info.csv')
        
        if not os.path.exists(csv_path):
            return render_template('job_postings.html', jobs=[], company=company, error="Jobs data file not found.")
        
        df = pd.read_csv(csv_path)
        
        # Convert company_id to integer for comparison
        try:
            company_id_int = int(company_id)
        except (ValueError, TypeError):
            return render_template('job_postings.html', jobs=[], company=company, error="Invalid company ID.")

        # Filter the DataFrame for the specific company id
        filtered_jobs = df[df['company id'] == company_id_int]

        # Convert filtered jobs to a list of dictionaries to easily iterate over in the template
        jobs_list = filtered_jobs.to_dict('records') if len(filtered_jobs) > 0 else []
        
        return render_template('job_postings.html', jobs=jobs_list, company=company)
    except Exception as e:
        print(f"Error loading job postings: {e}")
        return render_template('job_postings.html', jobs=[], company=company, error=f"Error loading jobs: {str(e)}")

@app.route('/candidates')
def candidates():
    company_id = session.get('company_id')  # Ensure company_id is stored in session
    if not company_id:
        return redirect(url_for('recruiter_login'))  # Redirect if not logged in

    conn = create_db_connection()
    if conn:
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT u.id, u.name, u.email, u.experience, u.designation, u.skills, r.job_id
                FROM recommendations r
                JOIN userinfo u ON r.user_id = u.id
                WHERE r.company_id = %s;
            """, (company_id,))
            candidates_info = cur.fetchall()
            return render_template('candidates.html', candidates_info=candidates_info)
        except Exception as e:
            print(f"Error fetching candidates due to: {e}")
            return render_template('candidates.html', error="Failed to fetch candidates.")
        finally:
            if cur is not None:
                cur.close()
            conn.close()
    else:
        return render_template('candidates.html', error="Failed to connect to database.")

if __name__ == '__main__':
    import sys
    
    # Initialize database tables
    try:
        print("Initializing Database...")
        init_db()
        print("✓ Database initialized successfully")
    except Exception as e:
        print(f"Warning: Database setup encountered an error: {e}")
        print("The application will continue, but database features may be limited.")
    
    # Determine port (default 5000, but allow override via environment variable)
    import socket
    
    def is_port_in_use(port):
        """Check if a port is already in use."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('127.0.0.1', port)) == 0
    
    default_port = int(os.environ.get('PORT', 5000))
    
    if default_port == 5000 and is_port_in_use(5000):
        print("⚠️  Port 5000 is already in use.")
        print("   Using port 5001 instead...")
        port = 5001
        if is_port_in_use(5001):
            print("⚠️  Port 5001 is also in use. Trying port 8080...")
            port = 8080
    else:
        port = default_port
    
    print("\n" + "="*50)
    print("Starting JobFinder Flask Application...")
    print("="*50)
    print(f"🌐 Server will start on: http://127.0.0.1:{port}")
    print(f"🌐 Also accessible at: http://localhost:{port}")
    print("="*50)
    print("\nPress Ctrl+C to stop the server\n")
    
    try:
        app.run(host='127.0.0.1', port=port, debug=True, use_reloader=False)
    except OSError as e:
        print(f"❌ Error starting server on port {port}: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)