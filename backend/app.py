from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime
from pathlib import Path
import json

from db import get_conn
from rag_retriever import retrieve
from eligibility_filter import is_eligible, parse_scheme

BASE_DIR = Path(__file__).resolve().parents[1]

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static")
)
app.secret_key = "tn_ai_scheme_secret_key"


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------- HOME ----------------
@app.route("/")
def index():
    history = []
    if "user_id" in session:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, title FROM history WHERE user_id=? ORDER BY id DESC LIMIT 10",
            (session["user_id"],)
        )
        history = cur.fetchall()
        conn.close()
    return render_template("index.html", history=history)


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()

        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )
        user = cur.fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            return redirect(url_for("student_page"))

        return render_template("login.html", error="Invalid email or password")

    return render_template("login.html", error=None)


# ---------------- SIGNUP ----------------
@app.route("/signup", methods=["GET", "POST"])
def signup_page():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        confirm = request.form.get("confirm", "").strip()

        if not name or not email or not password or not confirm:
            return render_template("signup.html", error="Please fill all fields")

        if password != confirm:
            return render_template("signup.html", error="Passwords do not match")

        conn = get_conn()
        cur = conn.cursor()

        try:
            cur.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )
            conn.commit()
            conn.close()
            return redirect(url_for("login_page"))
        except Exception as e:
            conn.close()
            return render_template("signup.html", error=f"Signup failed: {e}")

    return render_template("signup.html", error=None)


# ---------------- STUDENT FORM ----------------
@app.route("/student", methods=["GET", "POST"])
def student_page():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    if request.method == "POST":
        sname = request.form.get("sname", "").strip()
        education = request.form.get("education", "").strip()
        community = request.form.get("community", "").strip()
        gender = request.form.get("gender", "").strip()
        income = request.form.get("income", "").strip()
        first_grad = request.form.get("first_grad", "").strip()
        disability = request.form.get("disability", "").strip()
        govt_school = request.form.get("govt_school", "").strip()
        district = request.form.get("district", "").strip()

        if not all([sname, education, community, gender, income, first_grad, disability, govt_school]):
            return render_template("student.html", error="Please fill all required fields")

        try:
            income = int(income)
        except ValueError:
            return render_template("student.html", error="Income must be a number")

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students(
                user_id, sname, education, community, gender,
                income, first_grad, disability, govt_school, district, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            sname,
            education,
            community,
            gender,
            income,
            first_grad,
            disability,
            govt_school,
            district,
            now()
        ))
        conn.commit()
        conn.close()

        return redirect(url_for("result_page"))

    return render_template("student.html", error=None)


# ---------------- RESULT PAGE (FIXED) ----------------
@app.route("/result")
def result_page():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM students WHERE user_id=? ORDER BY id DESC LIMIT 1",
        (session["user_id"],)
    )
    student = cur.fetchone()

    if not student:
        conn.close()
        return redirect(url_for("student_page"))

    query = f"""
    Find Tamil Nadu student schemes:
    Education: {student['education']}
    Category: {student['community']}
    Gender: {student['gender']}
    Income: {student['income']}
    First Graduate: {student['first_grad']}
    Disability: {student['disability']}
    Govt School: {student['govt_school']}
    """

    retrieved = retrieve(query, top_k=20)

    student_dict = {
        "education": student["education"],
        "community": student["community"],
        "gender": student["gender"],
        "income": student["income"],
        "first_graduate": student["first_grad"],
        "disability": student["disability"],
        "govt_school": student["govt_school"]
    }

    filtered_results = []
    seen = set()

    for r in retrieved:
        if is_eligible(student_dict, r["text"]):
            scheme = parse_scheme(r["text"])
            name = scheme.get("scheme_name", "").lower()

            if name and name not in seen:
                filtered_results.append(scheme)
                seen.add(name)

    # SAVE HISTORY
    cur.execute(
        "INSERT INTO history(user_id, title, created_at, payload) VALUES (?, ?, ?, ?)",
        (
            session["user_id"],
            f"{len(filtered_results)} schemes matched",
            now(),
            json.dumps(filtered_results)
        )
    )

    conn.commit()
    conn.close()

    return render_template("result.html", student=student, results=filtered_results)


# ---------------- HISTORY RESULT ----------------
@app.route("/history/<int:history_id>")
def history_result(history_id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM history WHERE id=? AND user_id=?",
        (history_id, session["user_id"])
    )
    row = cur.fetchone()

    cur.execute(
        "SELECT * FROM students WHERE user_id=? ORDER BY id DESC LIMIT 1",
        (session["user_id"],)
    )
    student = cur.fetchone()

    conn.close()

    if not row:
        return redirect(url_for("index"))

    results = json.loads(row["payload"])

    return render_template("result.html", student=student, results=results)


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)