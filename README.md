# Job Prediction & Recommendation System

A Flask-based application that recommends jobs based on user skills, designation, and experience. It also allows recruiters to view eligible candidates.

## Features

- **User Module**:
  - Signup/Login
  - View Profile
  - Get Job Recommendations (Content-based filtering)
- **Recruiter Module**:
  - Company Login
  - View Job Postings
  - View Eligible Candidates
- **Database**: MySQL (migrated from SQLite)

## Prerequisites

- Python 3.8+
- MySQL Server

## Installation

1.  **Clone the repository** (if not already done).

2.  **Set up the environment**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    pip install -r requirements.txt
    ```

3.  **Configure Database**:
    - Ensure your MySQL server is running.
    - Create a `.env` file in the root directory (copy from `.env.example`):
      ```bash
      cp .env.example .env
      ```
    - Update `.env` with your MySQL credentials:
      ```
      DB_HOST=localhost
      DB_USER=root
      DB_PASSWORD=your_password
      DB_NAME=job_prediction
      ```

4.  **Initialize Database**:
    The application will automatically check and create the database and tables on the first run.
    You can also verify it manually:
    ```bash
    python3 verify_db.py
    ```

## Running the Application

```bash
python3 app.py
```

Access the application at `http://127.0.0.1:5000`.

## Project Structure

- `app.py`: Main Flask application.
- `database.py`: Database connection and initialization logic.
- `jobs1.py`: Recommendation engine logic.
- `templates/`: HTML templates.
- `static/`: Static assets (if any).
- `jobs_info.csv`: Dataset for jobs.

## Technologies Used

- **Backend**: Flask, Python
- **Database**: MySQL
- **Data Science**: Pandas, Scikit-learn (TF-IDF, Cosine Similarity)
- **Frontend**: HTML, CSS (Pico.css)
