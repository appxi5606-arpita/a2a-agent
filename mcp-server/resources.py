import json


# Static reference data — these are text suggestions passed to path_agent.
# The LLM uses these names and URLs to write recommendations in the report.
# Nothing is fetched from these URLs at runtime.

LEARNING_PLATFORMS = [
    {"name": "Coursera",      "url": "https://coursera.org",          "best_for": ["ML", "Data Science", "AI", "Cloud"],  "pricing": "Free audit / Paid certificate"},
    {"name": "Udemy",         "url": "https://udemy.com",             "best_for": ["Programming", "Web Dev", "DevOps"],    "pricing": "Paid"},
    {"name": "fast.ai",       "url": "https://fast.ai",               "best_for": ["Deep Learning", "ML"],                "pricing": "Free"},
    {"name": "LeetCode",      "url": "https://leetcode.com",          "best_for": ["DSA", "Interview Prep"],               "pricing": "Free / Premium"},
    {"name": "Kaggle",        "url": "https://kaggle.com",            "best_for": ["Data Science", "ML", "Competitions"],  "pricing": "Free"},
    {"name": "DataCamp",      "url": "https://datacamp.com",          "best_for": ["Data Science", "Python", "SQL"],       "pricing": "Subscription"},
    {"name": "Hugging Face",  "url": "https://huggingface.co/learn",  "best_for": ["LLMs", "NLP", "AI Agents"],           "pricing": "Free"},
    {"name": "AWS Free Tier", "url": "https://aws.amazon.com/free",   "best_for": ["Cloud", "DevOps", "MLOps"],           "pricing": "Free tier"},
]


def learning_resources() -> str:
    return json.dumps({"platforms": LEARNING_PLATFORMS}, indent=2)