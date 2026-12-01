from flask import Flask, render_template, request, session, make_response
from pypdf import PdfReader
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

app = Flask(__name__)
app.secret_key = "resume-analyzer-secret-key"

SKILLS = [
    "python", "java", "javascript", "html", "css",
    "php", "sql", "mysql", "c++", "c",
    "flask", "django", "react", "git",
    "linux", "cybersecurity", "networking",
    "machine learning", "data analysis",
    "communication", "teamwork"
]

JOB_SKILLS = {
    "python developer": ["python", "flask", "django", "sql", "git"],
    "web developer": ["html", "css", "javascript", "react", "php"],
    "cybersecurity analyst": ["linux", "cybersecurity", "networking", "python"],
    "data analyst": ["python", "sql", "mysql", "data analysis"],
    "java developer": ["java", "sql", "git"],
    "frontend developer": ["html", "css", "javascript", "react"],
    "backend developer": ["python", "sql", "mysql", "flask", "django"],
    "full stack developer": ["html", "css", "javascript", "python", "sql"],
    "network engineer": ["networking", "linux", "cybersecurity"],
    "machine learning engineer": ["python", "machine learning", "data analysis"]
}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():

    if "resume" not in request.files:
        return "No file uploaded!"

    file = request.files["resume"]

    if file.filename == "":
        return "No file selected!"

    if not file.filename.lower().endswith(".pdf"):
        return "Please upload a PDF file!"

    try:
        pdf = PdfReader(BytesIO(file.read()))

        text = ""

        for page in pdf.pages:
            text += page.extract_text() or ""

        if not text.strip():
            return "No readable text found in this PDF."

        text = text.lower()

        session["resume_text"] = text

        detected_skills = []

        for skill in SKILLS:
            if skill in text:
                detected_skills.append(skill)

        score = min(len(detected_skills) * 10, 100)

        strengths = []

        if detected_skills:
            strengths.append(
                f"Your resume contains {len(detected_skills)} recognized skills."
            )

        if "python" in detected_skills:
            strengths.append("Python programming experience is mentioned.")

        suggestions = []

        if "projects" not in text:
            suggestions.append("Add a Projects section to your resume.")

        if "experience" not in text:
            suggestions.append("Add details about your work experience.")

        if len(detected_skills) < 5:
            suggestions.append("Include more relevant technical skills.")

        if not suggestions:
            suggestions.append(
                "Consider adding measurable achievements to your resume."
            )

        return render_template(
            "result.html",
            score=score,
            skills=detected_skills,
            strengths=strengths,
            suggestions=suggestions
        )

    except Exception as error:
        return f"Error reading PDF: {error}"


@app.route("/job")
def job():
    return render_template("job.html")


@app.route("/match", methods=["POST"])
def match():

    job_title = request.form.get("job_title", "").strip().lower()

    resume_text = session.get("resume_text")

    if not resume_text:
        return "Please upload and analyze your resume first."

    required_skills = JOB_SKILLS.get(job_title)

    if not required_skills:
        return render_template(
            "job.html",
            error="Sorry, this job is not supported yet. Please choose one of the available job titles."
        )

    matched_skills = []
    missing_skills = []

    for skill in required_skills:
        if skill in resume_text:
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    match_score = round(
        len(matched_skills) / len(required_skills) * 100
    )

    return render_template(
        "match_result.html",
        job_title=job_title.title(),
        score=match_score,
        matched_skills=matched_skills,
        missing_skills=missing_skills
    )


@app.route("/download-report")
def download_report():

    resume_text = session.get("resume_text")

    if not resume_text:
        return "Please analyze your resume first."

    skills = []

    for skill in SKILLS:
        if skill in resume_text:
            skills.append(skill)

    score = min(len(skills) * 10, 100)

    buffer = BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4

    pdf.setTitle("Resume Analysis Report")

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(50, height - 60, "AI Resume Analyzer")

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, height - 110, "Resume Analysis Report")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, height - 150, f"Resume Score: {score}%")

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, height - 190, "Detected Skills:")

    y = height - 220

    pdf.setFont("Helvetica", 11)

    for skill in skills:
        if y < 60:
            pdf.showPage()
            y = height - 60
            pdf.setFont("Helvetica", 11)

        pdf.drawString(60, y, "- " + skill)
        y -= 22

    pdf.save()

    buffer.seek(0)

    response = make_response(buffer.getvalue())

    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = (
        "attachment; filename=resume_report.pdf"
    )

    return response


if __name__ == "__main__":
    app.run(debug=True)