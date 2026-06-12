# ATS Resume Architect ✦ AI Multi-Agent Optimizer

An intelligent, multi-agent AI resume analysis and optimization system. The application parses resumes (PDF/DOCX), evaluates them against a target Job Description (JD) using a team of specialized AI agents, and outputs a highly polished, professionally formatted **Word Document (.docx)** tailored to pass Applicant Tracking Systems (ATS) guidelines.

---

## 🚀 Key Features

* **Multi-Agent Coordination**: Powered by Groq's high-speed API (`llama-3.3-70b-versatile`) to orchestrate a team of dedicated AI agents:
  1. **Resume Parser Agent**: Translates raw text into structured JSON profiles.
  2. **JD Parser Agent**: Extracts critical hiring criteria, required/preferred skills, and responsibilities.
  3. **ATS Scoring Agent**: Mathematically calculates alignment and keyword density metrics.
  4. **Gap Analysis Agent**: Maps deficits and provides action-oriented recommendations.
  5. **Resume Optimization Agent**: Rewrites resume bullet points using action-verb formats without fabricating experience.
* **Premium User Interface**: Modern single-page app constructed with glassmorphic panels, glowing radial backdrops, and interactive pipeline stage trackers.
* **Smart Word Document (.docx) Export**: Exports formatted Word files directly using server-side tab-stop styling:
  * **0.75-inch margins** (resume standard).
  * **Tab-aligned dates and locations** aligned perfectly to the right margin.
  * **Clean bottom borders** on Navy Blue section headers.
  * Inline **bold** and *italic* formatting parsing.
* **Secret Safety**: Secure backend loading of Groq API keys via `.env` files with Git protection.

---

## 🛠️ Technology Stack

* **Backend**: FastAPI, Uvicorn, Pydantic, Python-docx, PyPDF, Python-dotenv
* **Frontend**: HTML5 (Semantic Structure), Vanilla CSS3 (Custom design system), Modern JavaScript (Fetch SSE Streaming)
* **LLM Core**: Groq SDK (Llama 3.3 70B)

---

## 📦 Project Structure

```
├── app.py                  # FastAPI server & DOCX generator
├── agents.py               # AI multi-agent orchestration logic
├── requirements.txt        # Backend dependencies
├── .env                    # Local environment secrets (ignored by Git)
├── .env.example            # Environment variables template
├── .gitignore              # Git ignore configurations
├── templates/
│   └── index.html          # SPA HTML frontend template
└── static/
    ├── css/
    │   └── style.css       # Core layout styling
    └── js/
        └── main.js         # Frontend SSE handler & API connector
```

---

## 🔧 Installation & Setup

### 1. Clone & Navigate
```bash
cd "Resume Builder Based on JD"
```

### 2. Configure Environment Variables
Copy the template environment file:
```bash
copy .env.example .env
```
Open the newly created `.env` file and replace the placeholder with your actual Groq API key:
```env
GROQ_API_KEY=gsk_your_actual_api_key_here
```

### 3. Install Dependencies
Ensure you have Python 3.8+ installed. Install required packages:
```bash
pip install -r requirements.txt
```

### 4. Start the Application
Run the FastAPI development server:
```bash
python app.py
```
The application will launch and be available locally at: **`http://127.0.0.1:8000`**

---

## 📖 How to Use

1. **Open the App**: Navigate to `http://127.0.0.1:8000` in your browser.
2. **Upload Resume**: Drag and drop or browse to select a **PDF** or **DOCX** resume file.
3. **Insert Job Description**: Paste the target job description text into the text area.
4. **Optimize**: Click **Run AI Optimization** to start the pipeline.
5. **Watch the Process**: The sidebar progress bar and step cards will update in real-time as each agent processes your data.
6. **Download Results**: View your detailed ATS score, gaps, and recommendations. Click **Download Word (.docx)** to retrieve your optimized resume with professional formatting.
