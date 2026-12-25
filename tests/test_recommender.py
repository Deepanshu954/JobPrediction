import pandas as pd
import pytest

from recommender import JobRecommender, experience_fit, get_recommender, parse_experience


@pytest.fixture
def recommender():
    return JobRecommender(
        pd.DataFrame(
            [
                {"job id": 1, "company id": 7, "Job Title": "Java Developer", "Key Skills": " java| sql| spring", "Job Experience": "2 - 5 yrs"},
                {"job id": 2, "company id": 7, "Job Title": "Game Developer", "Key Skills": " c++| opengl", "Job Experience": "1 - 3 yrs"},
                {"job id": 3, "company id": 8, "Job Title": "Accountant", "Key Skills": " tally| excel", "Job Experience": "0 - 2 yrs"},
            ]
        )
    )


def ids(jobs):
    return [job["job id"] for job in jobs]


def test_the_best_match_comes_first(recommender):
    assert ids(recommender.recommend("java, sql", "Java Developer", 3))[0] == 1


def test_no_match_gives_no_jobs(recommender):
    assert recommender.recommend("juggling", "Clown", 3) == []


def test_only_jobs_with_something_in_common_are_listed(recommender):
    assert 3 not in ids(recommender.recommend("java", "Java Developer", 3))


def test_c_plus_plus_counts_as_a_skill(recommender):
    assert ids(recommender.recommend("C++", "", 2)) == [2]


def test_jobs_of_one_company(recommender):
    assert ids(recommender.jobs_of(7)) == [1, 2]


@pytest.mark.parametrize("text, expected", [("2 - 5 yrs", (2, 5)), ("10 yrs", (10, 10)), ("Fresher", (0, 0))])
def test_parse_experience(text, expected):
    assert parse_experience(text) == expected


@pytest.mark.parametrize("years, fit", [(3, 1.0), (1, 0.5), (0, 0.0), (10, 0.5)])
def test_experience_fit(years, fit):
    assert experience_fit(years, (2, 5)) == fit


def test_the_real_job_list_can_be_used():
    jobs = get_recommender().recommend("java, sql, linux", "Software Developer", 2)
    assert len(jobs) == 10
