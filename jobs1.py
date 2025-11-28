import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
import re
import os
from sklearn.feature_extraction.text import TfidfVectorizer
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans

# Function to clean and extract experience range
def clean_experience(experience):
    """
    Clean and extract experience range from a string.
    """
    numbers = re.findall(r"\d+", experience)  
    return [int(numbers[0]), int(numbers[-1])] if numbers else [0, 0]

# Load the job data
def load_job_data():
    """Load job data from CSV file with proper path handling."""
    csv_path = "jobs_info.csv"
    # Try current directory first
    if not os.path.exists(csv_path):
        # Try parent directory
        csv_path = os.path.join(os.path.dirname(__file__), "jobs_info.csv")
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"jobs_info.csv not found. Please ensure the file exists in the project directory.")
    return pd.read_csv(csv_path)

try:
    data = load_job_data()
    # Process experience range
    data["Experience Range"] = data["Job Experience"].apply(clean_experience)
    
    # Vectorize skills and titles using TF-IDF
    skills_vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    title_vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    
    tfidf_skills = skills_vectorizer.fit_transform(data["Key Skills"])
    tfidf_titles = title_vectorizer.fit_transform(data["Job Title"])
    print("Job data loaded and vectorized successfully")
except Exception as e:
    print(f"Error loading job data: {e}")
    data = None
    skills_vectorizer = None
    title_vectorizer = None
    tfidf_skills = None
    tfidf_titles = None

# Experience similarity function
def experience_similarity(candidate_exp, job_exp_range):
    """
    Compute similarity between candidate's experience and job's experience range.
    """
    if candidate_exp < job_exp_range[0]:
        return max(0, 1 - (job_exp_range[0] - candidate_exp) / max(job_exp_range[0], 1))
    elif candidate_exp > job_exp_range[1]:
        return max(0, 1 - (candidate_exp - job_exp_range[1]) / max(candidate_exp, 1))
    else:
        return 1

# Recommendation function
def recommend_jobs(query_skills, query_title, query_experience):
    """
    Recommend jobs based on skills, title, and experience.
    """
    if data is None or skills_vectorizer is None or title_vectorizer is None:
        return [{"message": "Job data not loaded. Please check jobs_info.csv file."}]
    
    try:
        # Transform input query into TF-IDF vectors
        query_skills_vec = skills_vectorizer.transform([query_skills])
        query_title_vec = title_vectorizer.transform([query_title])

        # Compute cosine similarity for skills and titles
        skills_similarity = cosine_similarity(query_skills_vec, tfidf_skills).flatten()
        title_similarity = cosine_similarity(query_title_vec, tfidf_titles).flatten()

        # Normalize the similarities to a 0-1 range
        if skills_similarity.max() > skills_similarity.min():
            skills_similarity = (skills_similarity - skills_similarity.min()) / (skills_similarity.max() - skills_similarity.min() + 1e-5)
        else:
            skills_similarity = np.ones_like(skills_similarity)
            
        if title_similarity.max() > title_similarity.min():
            title_similarity = (title_similarity - title_similarity.min()) / (title_similarity.max() - title_similarity.min() + 1e-5)
        else:
            title_similarity = np.ones_like(title_similarity)

        # Combine skill and title similarities
        combined_similarity = (skills_similarity + title_similarity) / 2

        # Apply experience similarity
        experience_scores = np.array([experience_similarity(query_experience, x) for x in data["Experience Range"]])
        combined_score = combined_similarity * experience_scores

        # Select top 10 recommendations based on the combined score
        indices = np.argsort(-combined_score)[:10]
        if len(indices) == 0 or combined_score[indices[0]] == 0:  # No recommendations found
            return [{"message": "No recommendations found!"}]

        # Retrieve results and convert to dictionary
        results = data.iloc[indices]
        return results.to_dict(orient='records')
    except Exception as e:
        print(f"Error in recommend_jobs: {e}")
        return [{"message": f"Error generating recommendations: {str(e)}"}]

# Visualizations for EDA
def visualize_data(data):
    """
    Perform EDA and visualize the data.
    """
    # Plot distribution of experience ranges
    exp_ranges = [x[1] - x[0] for x in data["Experience Range"]]
    sns.histplot(exp_ranges, bins=10, kde=True)
    plt.title("Distribution of Experience Ranges")
    plt.xlabel("Experience Range")
    plt.ylabel("Frequency")
    plt.show()

    # Bar chart for top skills
    all_skills = ", ".join(data["Key Skills"]).split(", ")
    skill_counts = pd.Series(all_skills).value_counts().head(10)
    skill_counts.plot(kind='bar', title='Top Skills in Job Data', color='skyblue')
    plt.xlabel('Skills')
    plt.ylabel('Frequency')
    plt.show()

# Clustering-based Recommendation Model
def clustering_recommendation(query_skills, n_clusters=5):
    """
    Recommend jobs based on clustering using KMeans.
    Note: This creates a copy of data to avoid modifying the global dataframe.
    """
    if data is None or skills_vectorizer is None or title_vectorizer is None:
        return [{"message": "Job data not loaded. Please check jobs_info.csv file."}]
    
    try:
        # Create a copy to avoid modifying global data
        data_copy = data.copy()
        
        # Combine skills and titles TF-IDF vectors
        combined_features = np.hstack([tfidf_skills.toarray(), tfidf_titles.toarray()])

        # Apply KMeans clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        data_copy["Cluster"] = kmeans.fit_predict(combined_features)

        # Assign the query to a cluster
        query_vec = np.hstack([
            skills_vectorizer.transform([query_skills]).toarray(),
            title_vectorizer.transform([""]).toarray()
        ])
        query_cluster = kmeans.predict(query_vec)[0]

        # Return jobs from the same cluster
        cluster_jobs = data_copy[data_copy["Cluster"] == query_cluster]
        if len(cluster_jobs) == 0:
            return [{"message": "No recommendations found in this cluster!"}]
        return cluster_jobs.head(10).to_dict(orient='records')
    except Exception as e:
        print(f"Error in clustering_recommendation: {e}")
        return [{"message": f"Error generating cluster-based recommendations: {str(e)}"}]

# Example usage
if __name__ == "__main__":
    if data is not None:
        # Perform EDA
        try:
            visualize_data(data)
        except Exception as e:
            print(f"Error visualizing data: {e}")

        # Test traditional recommendation model
        results1 = recommend_jobs('java sql linux', 'software developer', 2)
        print("Results for Software Developer with 2 years of experience:")
        print(results1)

        # Test clustering-based recommendation model
        results2 = clustering_recommendation('python sql')
        print("Cluster-based recommendations for skills: python, sql:")
        print(results2)
    else:
        print("Error: Job data not loaded. Cannot run examples.")
