"""Finds the jobs that fit a person's skills, job title and years of experience."""

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

JOBS_FILE = Path(__file__).parent / "data" / "jobs.csv"

# The usual pattern drops "C", "C++" and "C#", which are important words here.
WORD = r"[\w.+#]*[\w+#]"


class JobRecommender:
    def __init__(self, jobs: pd.DataFrame):
        self.jobs = jobs.reset_index(drop=True)
        self._experience = [parse_experience(text) for text in self.jobs["Job Experience"]]

        self._skills = TfidfVectorizer(ngram_range=(1, 2), token_pattern=WORD)
        self._titles = TfidfVectorizer(ngram_range=(1, 2), token_pattern=WORD)
        self._job_skills = self._skills.fit_transform(self.jobs["Key Skills"])
        self._job_titles = self._titles.fit_transform(self.jobs["Job Title"])

    def recommend(self, skills: str, title: str, experience: int, limit: int = 10) -> list[dict]:
        """Best matches first. Empty if neither the skills nor the title match any job."""
        text_score = (
            _relative_similarity(self._skills, self._job_skills, skills)
            + _relative_similarity(self._titles, self._job_titles, title)
        ) / 2
        experience_score = np.array([experience_fit(experience, wanted) for wanted in self._experience])
        score = text_score * experience_score

        best = [index for index in np.argsort(-score, kind="stable")[:limit] if score[index] > 0]
        return self.jobs.iloc[best].to_dict("records")

    def jobs_of(self, company_id: int) -> list[dict]:
        return self.jobs[self.jobs["company id"] == company_id].to_dict("records")


def parse_experience(text: str) -> tuple[int, int]:
    """Turns "2 - 5 yrs" into (2, 5)."""
    numbers = [int(number) for number in re.findall(r"\d+", text)]
    return (numbers[0], numbers[-1]) if numbers else (0, 0)


def experience_fit(years: int, wanted: tuple[int, int]) -> float:
    """1 inside the wanted range, and less the further away it is."""
    lowest, highest = wanted
    if years < lowest:
        return years / lowest
    if years > highest:
        return highest / years
    return 1.0


def _relative_similarity(vectorizer, job_vectors, text: str) -> np.ndarray:
    """Similarity to every job, where the best job gets 1. All zeros if no word matches."""
    similarity = cosine_similarity(vectorizer.transform([text]), job_vectors).ravel()
    best = similarity.max()
    return similarity / best if best > 0 else similarity


@lru_cache(maxsize=1)
def get_recommender() -> JobRecommender:
    """Reads the job list once, at the first request."""
    return JobRecommender(pd.read_csv(JOBS_FILE))
