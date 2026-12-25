# Job Finder

A Flask app that recommends jobs. Applicants enter their skills, job title and experience and get the ten best matches from 9,598 job ads. Companies log in and see the applicants who match their ads.

| Jobs for an applicant | Applicants for a company |
| :--: | :--: |
| ![Cards with job title, company, experience, salary and skills](docs/images/recommendations.png) | ![Cards with name, job title, experience, skills and email address](docs/images/applicants.png) |

## How a match is found

```mermaid
flowchart LR
    P["Profile"] --> S["Skills<br/>TF-IDF, cosine similarity"]
    P --> T["Job title<br/>TF-IDF, cosine similarity"]
    P --> X["Experience<br/>inside the wanted range?"]
    S --> A["Average"]
    T --> A
    A --> M["Average × experience"]
    X --> M
    M --> R["Ten best jobs"]
```

- **TF-IDF** gives rare words more weight than common ones, so "Kubernetes" says more about a job than "development".
- Names such as `C++`, `C#` and `.NET` count as whole words. The standard settings of scikit-learn would drop their signs.
- Jobs that share no word with the profile are never recommended.

The code is in [`recommender.py`](recommender.py).

## Run it

You need Python 3.10 or newer and a running MySQL server.

```bash
git clone https://github.com/Deepanshu954/JobPrediction.git
cd JobPrediction
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # enter your MySQL password
python3 app.py
```

Open <http://127.0.0.1:5000>. The first start creates the database and the demo companies. To log in as a company, use an ID and demo password from [`data/companies.csv`](data/companies.csv).

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests cover the matching, sign-up, both logins and who can see which page. They use a separate MySQL database, `job_prediction_test`, and run on every pull request.

## Files

| File | Content |
| --- | --- |
| `app.py` | Pages and access checks |
| `recommender.py` | Matching |
| `database.py` | Tables and demo companies |
| `templates/`, `static/` | HTML and CSS |
| `data/` | Job ads and demo companies |

## Limits

- The job ads are a fixed list, not live data. The companies were assigned to the ads for this demo.
- The matching compares words, not meaning: "front end" and "UI" are different things to it.
- There is no data on which recommendations were useful, so their quality has not been measured.
