def researcher_prompt(role: str) -> str:
    return f"""You are a job market research expert.

Research the current job market for: {role}

Find and return a JSON with these exact keys:
{{
    "role": "{role}",
    "salary_range": {{
        "entry": "",
        "mid": "",
        "senior": ""
    }},
    "top_companies": [],
    "required_skills": [],
    "demand_trend": "",
    "responsibilities": [],
    "hotspots": []
}}

Be specific and based on current market data. Return only valid JSON."""


def skill_gap_prompt(market_data: str, user_skills: str) -> str:
    return f"""You are a career coach and skill gap analyst.

Job market data:
{market_data}

User's current skills:
{user_skills}

Analyse the gap and return a report in this format:

## Job Market Skill Gap Report

### Role Analysed
### Your Matched Skills 
### Skill Gaps 
### Salary Potential
### Top Companies to Target
### Your Personalised Learning Path
### Next Steps (3 things to do this week)

Be specific and actionable."""