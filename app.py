import os
import json
import asyncio
import logging
import re
from io import BytesIO
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Header
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pypdf
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ResumeBuilder.App")

app = FastAPI(title="Agentic Resume ATS Optimizer")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create static directories if they don't exist
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)
os.makedirs("templates", exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extracts plain text from PDF bytes using pypdf."""
    try:
        reader = pypdf.PdfReader(BytesIO(file_bytes))
        text = ""
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text
    except Exception as e:
        logger.error(f"Error reading PDF: {str(e)}")
        raise ValueError(f"Could not parse PDF file: {str(e)}")

def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extracts plain text from DOCX bytes using python-docx."""
    try:
        doc = docx.Document(BytesIO(file_bytes))
        text = ""
        for para in doc.paragraphs:
            text += para.text + "\n"
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
        return text
    except Exception as e:
        logger.error(f"Error reading DOCX: {str(e)}")
        raise ValueError(f"Could not parse DOCX file: {str(e)}")

@app.get("/", response_class=HTMLResponse)
async def serve_index():
    """Serves the main single page app."""
    try:
        with open("templates/index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(
            content="<h1>Frontend file templates/index.html not found yet.</h1>",
            status_code=404
        )

async def run_pipeline(file_bytes: bytes, filename: str, jd_text: str, api_key: str):
    """Generator to run the pipeline sequentially and yield status events."""
    try:
        # Step 1: Text Extraction
        yield f"data: {json.dumps({'step': 'extract', 'status': 'running', 'message': 'Reading your resume file...'})}\n\n"
        await asyncio.sleep(0.5)

        ext = filename.split(".")[-1].lower()
        if ext == "pdf":
            resume_text = extract_text_from_pdf(file_bytes)
        elif ext == "docx":
            resume_text = extract_text_from_docx(file_bytes)
        else:
            raise ValueError(f"Unsupported file format: .{ext}. Please upload a PDF or DOCX file.")

        if not resume_text.strip():
            raise ValueError("The uploaded resume file appears to be empty or unreadable.")

        yield f"data: {json.dumps({'step': 'extract', 'status': 'success', 'message': 'Resume file successfully read.'})}\n\n"
        await asyncio.sleep(0.5)

        from agents import ResumeParserAgent, JDParserAgent, ATSScoringAgent, GapAnalysisAgent, ResumeOptimizationAgent
        loop = asyncio.get_event_loop()

        # Step 2: Parse Resume
        yield f"data: {json.dumps({'step': 'parse_resume', 'status': 'running', 'message': 'Analyzing your profile details...'})}\n\n"
        resume_agent = ResumeParserAgent(api_key=api_key)
        resume_data = await loop.run_in_executor(None, resume_agent.parse, resume_text)
        yield f"data: {json.dumps({'step': 'parse_resume', 'status': 'success', 'message': 'Profile details successfully analyzed.', 'data': resume_data})}\n\n"
        await asyncio.sleep(0.5)

        # Step 3: Parse JD
        yield f"data: {json.dumps({'step': 'parse_jd', 'status': 'running', 'message': 'Reading the job description requirements...'})}\n\n"
        jd_agent = JDParserAgent(api_key=api_key)
        jd_data = await loop.run_in_executor(None, jd_agent.parse, jd_text)
        yield f"data: {json.dumps({'step': 'parse_jd', 'status': 'success', 'message': 'Job description successfully parsed.', 'data': jd_data})}\n\n"
        await asyncio.sleep(0.5)

        # Step 4: ATS Score
        yield f"data: {json.dumps({'step': 'ats_score', 'status': 'running', 'message': 'Calculating your job match score...'})}\n\n"
        scoring_agent = ATSScoringAgent(api_key=api_key)
        score_data = await loop.run_in_executor(None, scoring_agent.score, resume_data, jd_data)
        yield f"data: {json.dumps({'step': 'ats_score', 'status': 'success', 'message': 'Match score successfully calculated.', 'data': score_data})}\n\n"
        await asyncio.sleep(0.5)

        # Step 5: Gap Analysis
        yield f"data: {json.dumps({'step': 'gap_analysis', 'status': 'running', 'message': 'Finding missing skills and keywords...'})}\n\n"
        gap_agent = GapAnalysisAgent(api_key=api_key)
        gap_data = await loop.run_in_executor(None, gap_agent.analyze, resume_data, jd_data)
        yield f"data: {json.dumps({'step': 'gap_analysis', 'status': 'success', 'message': 'Missing skills and keywords mapped.', 'data': gap_data})}\n\n"
        await asyncio.sleep(0.5)

        # Step 6: Optimization
        yield f"data: {json.dumps({'step': 'optimize_resume', 'status': 'running', 'message': 'Writing your tailored resume...'})}\n\n"
        opt_agent = ResumeOptimizationAgent(api_key=api_key)
        optimized_markdown = await loop.run_in_executor(None, opt_agent.optimize, resume_data, jd_data, gap_data)
        yield f"data: {json.dumps({'step': 'optimize_resume', 'status': 'success', 'message': 'Tailored resume draft complete.', 'data': {'optimized_markdown': optimized_markdown}})}\n\n"
        await asyncio.sleep(0.5)

        # Complete
        yield f"data: {json.dumps({'step': 'complete', 'status': 'success', 'message': 'Your resume was successfully improved!'})}\n\n"

    except Exception as e:
        logger.error(f"Pipeline error: {str(e)}")
        yield f"data: {json.dumps({'step': 'error', 'status': 'failed', 'message': f'Pipeline failed: {str(e)}'})}\n\n"

@app.post("/api/validate-resume")
async def validate_resume(resume: UploadFile = File(...)):
    try:
        file_bytes = await resume.read()
        filename = resume.filename
        ext = filename.split(".")[-1].lower()
        
        if ext == "pdf":
            resume_text = extract_text_from_pdf(file_bytes)
        elif ext == "docx":
            resume_text = extract_text_from_docx(file_bytes)
        else:
            return {"valid": False, "error": f"Unsupported file format: .{ext}."}
            
        if not resume_text or not resume_text.strip():
            return {"valid": False, "error": "The uploaded resume file appears to be empty or unreadable."}
            
        return {"valid": True}
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        return {"valid": False, "error": f"Failed to read file: {str(e)}"}

@app.post("/api/analyze")
async def analyze_resume(
    resume: UploadFile = File(...),
    jd: str = Form(...),
    x_groq_api_key: str = Header(None, alias="X-Groq-API-Key")
):
    """Endpoint to run the optimization pipeline. Outputs SSE stream."""
    api_key = x_groq_api_key or GROQ_API_KEY
    if not api_key or not api_key.strip():
        raise HTTPException(
            status_code=400,
            detail="Groq API Key is not configured on the server. Please check your server's .env file."
        )

    file_bytes = await resume.read()
    filename = resume.filename

    return StreamingResponse(
        run_pipeline(file_bytes, filename, jd, api_key),
        media_type="text/event-stream"
    )

class DocxExportRequest(BaseModel):
    markdown: str

def add_bottom_border(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6') # 6/8 pt line thickness
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), 'CBD5E1') # Light slate grey border #cbd5e1
    pBdr.append(bottom)
    pPr.append(pBdr)

def _add_formatted_text(paragraph, text: str, font_size_pt: float = 10.0, is_bold_base: bool = False, is_italic_base: bool = False):
    # Regex to find bold blocks **...**
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            clean_part = part[2:-2]
            run = paragraph.add_run(clean_part)
            run.bold = True
            run.italic = is_italic_base
            run.font.name = 'Calibri'
            run.font.size = Pt(font_size_pt)
            run.font.color.rgb = RGBColor(15, 23, 42) # Slate 900 for bold highlights
        else:
            # Check for italics *...*
            sub_parts = re.split(r'(\*.*?\*)', part)
            for sub_part in sub_parts:
                if sub_part.startswith('*') and sub_part.endswith('*'):
                    clean_sub = sub_part[1:-1]
                    run = paragraph.add_run(clean_sub)
                    run.bold = is_bold_base
                    run.italic = True
                    run.font.name = 'Calibri'
                    run.font.size = Pt(font_size_pt)
                    run.font.color.rgb = RGBColor(51, 65, 85) # Slate 700
                else:
                    if sub_part: # non-empty text
                        run = paragraph.add_run(sub_part)
                        run.bold = is_bold_base
                        run.italic = is_italic_base
                        run.font.name = 'Calibri'
                        run.font.size = Pt(font_size_pt)
                        run.font.color.rgb = RGBColor(51, 65, 85) # Slate 700

def markdown_to_docx(markdown_text: str) -> BytesIO:
    doc = docx.Document()
    
    # Configure document page margins (0.75 in)
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    # We track state so we know if a paragraph is in the top header section (before the first section title)
    in_header = True

    lines = markdown_text.split('\n')
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
            
        # 1. Main Header - Name (starts with # )
        if stripped.startswith('# '):
            name_text = stripped[2:]
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            
            run = p.add_run(name_text)
            run.bold = True
            run.font.name = 'Calibri'
            run.font.size = Pt(20)
            run.font.color.rgb = RGBColor(15, 23, 42) # Slate 900
            continue
            
        # 2. Section Headers (starts with ## )
        elif stripped.startswith('## '):
            in_header = False # Once we hit the first section, we are past the header
            section_title = stripped[3:]
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            
            run = p.add_run(section_title)
            run.bold = True
            run.font.name = 'Calibri'
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(30, 58, 138) # Deep Navy #1e3a8a
            
            add_bottom_border(p)
            continue
            
        # 3. Subsection / Job Entries (starts with ### )
        elif stripped.startswith('### '):
            in_header = False
            raw_text = stripped[4:]
            
            # Try to split by common delimiters
            parts = []
            if '|' in raw_text:
                parts = [p.strip() for p in raw_text.split('|')]
            elif ' – ' in raw_text: # en dash
                parts = [p.strip() for p in raw_text.split(' – ')]
            elif ' - ' in raw_text:
                parts = [p.strip() for p in raw_text.split(' - ')]
            elif ' — ' in raw_text: # em dash
                parts = [p.strip() for p in raw_text.split(' — ')]
            
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            
            # Setup tab stop at 7.0 inches for right alignment
            tab_stops = p.paragraph_format.tab_stops
            tab_stops.add_tab_stop(Inches(7.0), alignment=WD_TAB_ALIGNMENT.RIGHT)
            
            if len(parts) >= 3:
                # Part 1: Job Title (Bold)
                run_title = p.add_run(parts[0])
                run_title.bold = True
                run_title.font.name = 'Calibri'
                run_title.font.size = Pt(10.5)
                run_title.font.color.rgb = RGBColor(15, 23, 42)
                
                # Part 2: Company / Org / Location (Italic)
                p.add_run(", ")
                company_location = " - ".join(parts[1:-1])
                run_company = p.add_run(company_location)
                run_company.italic = True
                run_company.font.name = 'Calibri'
                run_company.font.size = Pt(10.5)
                run_company.font.color.rgb = RGBColor(51, 65, 85)
                
                # Part 3 (Last Part): Dates (Right tab aligned)
                p.add_run("\t")
                run_dates = p.add_run(parts[-1])
                run_dates.font.name = 'Calibri'
                run_dates.font.size = Pt(10.0)
                run_dates.font.color.rgb = RGBColor(71, 85, 105)
                
            elif len(parts) == 2:
                # Part 1: Job Title / Company (Bold)
                run_title = p.add_run(parts[0])
                run_title.bold = True
                run_title.font.name = 'Calibri'
                run_title.font.size = Pt(10.5)
                run_title.font.color.rgb = RGBColor(15, 23, 42)
                
                # Part 2: Dates or Company (Right tab aligned)
                p.add_run("\t")
                run_dates = p.add_run(parts[1])
                run_dates.italic = True
                run_dates.font.name = 'Calibri'
                run_dates.font.size = Pt(10.0)
                run_dates.font.color.rgb = RGBColor(71, 85, 105)
            else:
                # No delimiters, just add as normal bold run
                run = p.add_run(raw_text)
                run.bold = True
                run.font.name = 'Calibri'
                run.font.size = Pt(10.5)
                run.font.color.rgb = RGBColor(15, 23, 42)
            continue
            
        # 4. Bullet Points (starts with - or * or indented - or *)
        leading_spaces = len(line) - len(line.lstrip())
        is_bullet = stripped.startswith('- ') or stripped.startswith('* ')
        
        if is_bullet:
            in_header = False
            bullet_text = stripped[2:]
            
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.15
            
            # If it's a nested bullet point
            if leading_spaces >= 2:
                p.paragraph_format.left_indent = Inches(0.5)
            else:
                p.paragraph_format.left_indent = Inches(0.25)
                
            _add_formatted_text(p, bullet_text, font_size_pt=10.0)
            continue
            
        # 5. Header Contact Info (in header, contains characters but no '#' / '-' / '*')
        elif in_header:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(10)
            
            # Replace pipe characters with elegant bullet dividers
            elegant_line = stripped.replace(' | ', '   •   ').replace('|', '   •   ')
            
            run = p.add_run(elegant_line)
            run.font.name = 'Calibri'
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(71, 85, 105) # Slate 600
            continue
            
        # 6. Standard Paragraph
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            
            _add_formatted_text(p, stripped, font_size_pt=10.0)
            
    file_stream = BytesIO()
    doc.save(file_stream)
    file_stream.seek(0)
    return file_stream

@app.post("/api/export-docx")
async def export_docx(request: DocxExportRequest):
    try:
        file_stream = markdown_to_docx(request.markdown)
        return StreamingResponse(
            file_stream,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": "attachment; filename=optimized_resume.docx"}
        )
    except Exception as e:
        logger.error(f"Error generating DOCX: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate Word document: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    # Start on localhost:8000
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
