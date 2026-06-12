import json
import logging
from typing import Dict, Any, List
from groq import Groq

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ResumeBuilder.Agents")

DEFAULT_MODEL = "llama-3.3-70b-versatile"

class BaseAgent:
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL):
        self.client = Groq(api_key=api_key)
        self.model = model

    def _call_llm(self, system_prompt: str, user_prompt: str, json_mode: bool = False) -> str:
        """Helper to invoke Groq LLM API."""
        try:
            kwargs = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.2,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = self.client.chat.completions.create(**kwargs)
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error calling LLM: {str(e)}")
            raise e


class ResumeParserAgent(BaseAgent):
    def parse(self, resume_text: str) -> Dict[str, Any]:
        """Parses raw resume text into structured JSON."""
        system_prompt = """You are an expert Resume Parser Agent. Your job is to extract raw resume text and organize it into a structured, clean JSON format.
You must return ONLY a JSON object. Do not include any conversational filler, markdown formatting, or prefix. 

The output JSON structure MUST match:
{
  "personal_info": {
    "name": "Full Name",
    "email": "email@example.com",
    "phone": "Phone number",
    "location": "City, State or Country",
    "linkedin": "LinkedIn profile link or null",
    "website": "Personal website/GitHub link or null"
  },
  "summary": "Professional summary or objective statement, or null if missing.",
  "work_experience": [
    {
      "job_title": "Job Title",
      "company": "Company Name",
      "location": "City, State or null",
      "dates": "Employment dates/duration",
      "description": [
        "Bullet point 1 detailing achievements and duties",
        "Bullet point 2"
      ]
    }
  ],
  "education": [
    {
      "degree": "Degree (e.g. BS, MS, PhD)",
      "major": "Field of Study",
      "institution": "University/School Name",
      "location": "City, State or null",
      "dates": "Dates attended/graduation date"
    }
  ],
  "skills": {
    "technical_skills": ["List of hard skills, programming languages, technologies"],
    "soft_skills": ["List of soft skills, communication, leadership, etc."],
    "tools_and_platforms": ["List of tools, frameworks, operating systems"]
  },
  "projects": [
    {
      "title": "Project Title",
      "description": "Short description of the project and your role",
      "technologies": ["Tech 1", "Tech 2"]
    }
  ],
  "certifications": ["List of certifications or courses"]
}

If any section or detail is missing, set its value to null or an empty array as appropriate. Do not invent details."""

        user_prompt = f"Here is the raw resume text:\n\n{resume_text}"
        
        response_text = self._call_llm(system_prompt, user_prompt, json_mode=True)
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            logger.warning("Failed to decode JSON from ResumeParser. Attempting to repair.")
            # Simple repair attempt or raise
            raise ValueError("Invalid JSON response from ResumeParserAgent.")


class JDParserAgent(BaseAgent):
    def parse(self, jd_text: str) -> Dict[str, Any]:
        """Parses Job Description into structured JSON."""
        system_prompt = """You are an expert Job Description Parser Agent. Your job is to extract critical hiring criteria from a job description and format it into a structured JSON object.
You must return ONLY a JSON object. Do not include any conversational filler, markdown formatting, or prefix.

The output JSON structure MUST match:
{
  "job_title": "Job Title",
  "company": "Company Name if mentioned, or 'Unknown'",
  "experience_requirements": {
    "years_required": "e.g. 3-5 years, or null",
    "education_level": "e.g. Bachelor's in CS, or null"
  },
  "required_skills": ["List of skills explicitly marked as required or core"],
  "preferred_skills": ["List of skills marked as preferred, optional, plus, or nice-to-have"],
  "responsibilities": ["Core duties and day-to-day responsibilities listed in the job description"]
}"""

        user_prompt = f"Here is the job description:\n\n{jd_text}"
        response_text = self._call_llm(system_prompt, user_prompt, json_mode=True)
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            raise ValueError("Invalid JSON response from JDParserAgent.")


class ATSScoringAgent(BaseAgent):
    def score(self, resume_data: Dict[str, Any], jd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Scores the resume against the JD (0-100)."""
        system_prompt = """You are an advanced ATS (Applicant Tracking System) Scoring Agent. Your task is to mathematically and qualitative analyze how well the parsed resume matches the parsed Job Description (JD).
Provide realistic ATS scores. Do not inflate scores. An average matching resume should get 60-70. An excellent match should get 85-95. A poor match should get 30-50.

You must return ONLY a JSON object. Do not include any conversational filler, markdown formatting, or prefix.

The output JSON structure MUST match:
{
  "overall_score": 75,
  "breakdown": {
    "skills_match_score": 80,
    "experience_match_score": 70,
    "keyword_match_score": 75
  },
  "justification": "A comprehensive summary explanation of why the score was given, highlighting major alignment points and gaps."
}"""

        user_prompt = f"""
Parsed Resume Details:
{json.dumps(resume_data, indent=2)}

Parsed Job Description Details:
{json.dumps(jd_data, indent=2)}
"""
        response_text = self._call_llm(system_prompt, user_prompt, json_mode=True)
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            raise ValueError("Invalid JSON response from ATSScoringAgent.")


class GapAnalysisAgent(BaseAgent):
    def analyze(self, resume_data: Dict[str, Any], jd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Performs a deep gap analysis identifying missing skills, keywords, and qualifications."""
        system_prompt = """You are an expert Gap Analysis Agent. Compare the parsed resume data and the parsed Job Description (JD) to identify gaps.
Be specific and actionable. Find which key technologies, methodologies, soft skills, or certifications are requested in the JD but are missing or weak in the resume.

You must return ONLY a JSON object. Do not include any conversational filler, markdown formatting, or prefix.

The output JSON structure MUST match:
{
  "missing_keywords": ["Important terms/buzzwords from JD not present in resume"],
  "missing_skills": {
    "hard_skills": ["Required technical skills missing"],
    "soft_skills": ["Required soft skills missing"]
  },
  "experience_gaps": ["Mismatch in years, leadership, domain experience, or industry context"],
  "actionable_recommendations": [
    "Specific recommendation 1 (e.g. 'Add projects illustrating Python experience')",
    "Specific recommendation 2"
  ]
}"""

        user_prompt = f"""
Parsed Resume Details:
{json.dumps(resume_data, indent=2)}

Parsed Job Description Details:
{json.dumps(jd_data, indent=2)}
"""
        response_text = self._call_llm(system_prompt, user_prompt, json_mode=True)
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            raise ValueError("Invalid JSON response from GapAnalysisAgent.")


class ResumeOptimizationAgent(BaseAgent):
    def optimize(self, resume_data: Dict[str, Any], jd_data: Dict[str, Any], gap_analysis: Dict[str, Any]) -> str:
        """Generates an optimized resume in Markdown format."""
        system_prompt = """You are a highly skilled Resume Optimization Agent. Your job is to rewrite and restructure the user's resume to align perfectly with the target job description (JD) and address the gaps identified in the gap analysis.

Follow these strict rules:
1. DO NOT invent false experience, projects, degrees, or skills. You must only build upon their existing qualifications.
2. Optimize the professional summary, job description bullet points, and skills lists.
3. Integrate missing keywords and skills naturally. If they have Python experience, and the JD asks for FastAPI, you can group them together, but do not invent work experience.
4. Improve descriptions by starting with strong action verbs (e.g. "Spearheaded", "Architected", "Optimized") and incorporating quantified results (use numbers/percentages if they existed, or construct standard placeholders [X%] if appropriate, but advise the user to fill them in).
5. Output the optimized resume in a clean, professional, and readable Markdown format. Do not use JSON. Just return the Markdown resume directly.

Structure the Markdown Resume logically:
- Name and Contact Info (At the top, centered or styled nicely)
- Professional Summary (Targeted to the JD)
- Core Skills (Grouped beautifully)
- Work Experience (Job titles, dates, descriptions optimized with keywords)
- Projects (Optimized)
- Education (Clean format)
- Certifications (If any)"""

        user_prompt = f"""
Original Resume Data:
{json.dumps(resume_data, indent=2)}

Job Description Data:
{json.dumps(jd_data, indent=2)}

Gap Analysis Details:
{json.dumps(gap_analysis, indent=2)}
"""
        return self._call_llm(system_prompt, user_prompt, json_mode=False)
