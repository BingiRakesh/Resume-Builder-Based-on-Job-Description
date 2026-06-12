========================================================================
AI Resume Enhancer - AI Multi-Agent Match & Feedback System
========================================================================

An intelligent, multi-agent AI resume analysis and alignment system. The 
application parses resumes (PDF/DOCX), evaluates them against a target Job 
Description (JD) using a team of specialized AI agents, and provides 
actionable feedback, match scores, keyword comparisons, and missing skills.

------------------------------------------------------------------------
🚀 Key Features
------------------------------------------------------------------------

* Multi-Agent Coordination: Powered by Groq's high-speed API 
  (llama-3.3-70b-versatile) to orchestrate a team of dedicated AI agents:
  1. Profile Reader: Translates raw resume text into structured profiles.
  2. Job Description Reader: Extracts critical hiring criteria and skills.
  3. Match Score Calculator: Calculates skills, experience, and keywords.
  4. Skill Finder: Maps missing hard/soft skills and recommendation lists.
  5. Resume Writer: Generates optimized resume suggestions.

* Dynamic Layout Toggling:
  - Sidebar: The "How It Works" sidebar is displayed on the main page.
  - Full-Width Mode: During the progress check and results display, the 
    sidebar hides and the workspace expands to a full-width view.
  - Clean Grid: Overall Match Score and Feedback Summary display side-by-side, 
    and the Gap Analysis spans full width below.

* Copy Feedback:
  - Copy Feedback Button: Highlights in the results header, copying 
    the Resume Feedback Summary text directly to the clipboard.

* Fast Verification:
  - Validates files immediately upon upload and displays inline warnings.

* Secret Protection:
  - Secure backend loading of Groq API keys via .env files.

------------------------------------------------------------------------
🛠️ Technology Stack
------------------------------------------------------------------------

* Backend: FastAPI, Uvicorn, Pydantic, Python-docx, PyPDF, Python-dotenv
* Frontend: HTML5 (Semantic), Vanilla CSS3 (Glassmorphism), JavaScript (SSE)
* LLM Core: Groq SDK (Llama 3.3 70B)

------------------------------------------------------------------------
📦 Project Structure
------------------------------------------------------------------------

├── app.py                  # FastAPI server & endpoints
├── agents.py               # AI multi-agent orchestration logic
├── requirements.txt        # Backend dependencies
├── README.txt              # Project documentation (This file)
├── .env                    # Local environment secrets (ignored by Git)
├── .env.example            # Environment variables template
├── .gitignore              # Git ignore configurations
├── templates/
│   └── index.html          # SPA HTML frontend template
└── static/
    ├── css/
    │   └── style.css       # Layout styles
    └── js/
        └── main.js         # Frontend SSE handler & UI logic

------------------------------------------------------------------------
🔧 Installation & Setup
------------------------------------------------------------------------

1. Clone or navigate to the directory:
   cd "Resume Builder Based on JD"

2. Configure Environment Variables:
   Copy the template environment file:
   copy .env.example .env

   Open the newly created .env file and replace the placeholder with your 
   actual Groq API key:
   GROQ_API_KEY=gsk_your_actual_api_key_here

3. Install Dependencies:
   Ensure you have Python 3.8+ installed. Install required packages:
   pip install -r requirements.txt

4. Start the Application:
   Run the FastAPI development server:
   python app.py

   The application will launch and be available locally at:
   http://127.0.0.1:8000

------------------------------------------------------------------------
📖 How to Use
------------------------------------------------------------------------

1. Open the App: Go to http://127.0.0.1:8000 in your browser.
2. Upload Resume: Drag and drop or browse to select a PDF or DOCX resume.
3. Insert Job Description: Paste the target JD into the text area.
4. Enhance: Click "Improve My Resume Now" to run the evaluation.
5. Review Score: The results show your overall ATS score, skills/experience 
   percentages, and a detailed text summary.
6. Actionable Feedback: Review the missing keywords, hard skills, soft skills, 
   and recommendations.
7. Copy Feedback: Click the highlighted "Copy Feedback" button at the top 
   right to save the summary text to your clipboard.
8. Run New Match: Click "Run New Match" to clear the output and start over.
