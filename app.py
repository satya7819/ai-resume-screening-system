from flask import Flask, request, jsonify, render_template, redirect
import os
import PyPDF2
import uuid
import re

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

resumes = []

# ---------------- SKILL SET ----------------
SKILLS = [
    "python", "java", "sql", "html", "css", "javascript",
    "react", "node", "flask", "django", "spring",
    "pandas", "numpy", "machine learning",
    "data analysis", "communication", "problem solving"
]

# ---------------- CLEAN TEXT ----------------
def clean_text(text):
    text = text.lower()
    text = re.sub(r'[^a-z\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text

# ---------------- EXTRACT PDF ----------------
def extract_text(path):
    text = ""
    with open(path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text += page.extract_text() or ""
    return clean_text(text)

# ---------------- ANALYZE ----------------
def analyze(resume_text, jd_text):

    matched = []
    missing = []

    jd_skills = [s for s in SKILLS if s in jd_text]
    resume_skills = [s for s in SKILLS if s in resume_text]

    matched = list(set(jd_skills) & set(resume_skills))
    missing = list(set(jd_skills) - set(resume_skills))

    if len(jd_skills) == 0:
        score = 0
    else:
        score = int((len(matched) / len(jd_skills)) * 100)

    return score, matched, missing

# ---------------- UPLOAD PAGE ----------------
@app.route("/")
def home():
    return render_template("upload.html")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():

    ranked = sorted(resumes, key=lambda x: x["score"], reverse=True)
    top = ranked[0] if ranked else None

    return render_template("dashboard.html", resumes=ranked, top=top)

# ---------------- UPLOAD API ----------------
@app.route("/upload-resume", methods=["POST"])
def upload_resume():

    file = request.files["resume"]
    name = request.form["name"]
    jd = request.form["jd"]

    file_id = str(uuid.uuid4())

    path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(path)

    resume_text = extract_text(path)
    jd_text = clean_text(jd)

    score, matched, missing = analyze(resume_text, jd_text)

    resumes.append({
        "id": file_id,
        "name": name,
        "score": score,
        "matched": matched,
        "missing": missing
    })

    return redirect("/dashboard")

# ---------------- RESULTS API ----------------
@app.route("/results")
def results():
    ranked = sorted(resumes, key=lambda x: x["score"], reverse=True)
    return jsonify(ranked)

# ---------------- DELETE ----------------
@app.route("/delete/<id>")
def delete(id):
    global resumes
    resumes = [r for r in resumes if r["id"] != id]
    return redirect("/dashboard")

# ---------------- RUN ----------------
if __name__ == "__main__":
    if not os.path.exists("uploads"):
        os.makedirs("uploads")

    app.run(debug=True)