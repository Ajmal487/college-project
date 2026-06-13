import re


def get_value(text, key):
    pattern = rf"{re.escape(key)}\s*:\s*(.+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    return match.group(1).strip() if match else ""


def normalize(text):
    return " ".join(str(text).lower().split())


def split_csv(val):
    if not val:
        return []
    return [x.strip() for x in val.split(",") if x.strip()]


# ---------------- STUDENT HELPERS ---------------- #

def get_student(student):
    return {
        "education": str(student.get("education", "")).strip(),
        "community": str(student.get("community", "")).upper(),
        "gender": normalize(student.get("gender", "")),
        "income": int(student.get("income", 0)),
        "first_grad": normalize(student.get("first_graduate", student.get("first_grad", ""))),
        "disability": normalize(student.get("disability", "")),
        "govt_school": normalize(student.get("govt_school", ""))
    }


# ---------------- CORE FILTER ---------------- #

def is_eligible(student_raw, chunk):
    student = get_student(student_raw)

    scheme_name = get_value(chunk, "Scheme Name")
    education = get_value(chunk, "Education Level")
    category = get_value(chunk, "Category")
    gender = get_value(chunk, "Gender")
    income = get_value(chunk, "Max Family Income")
    special = get_value(chunk, "Special Condition")
    note = get_value(chunk, "Eligibility Note")

    combined = normalize(f"{scheme_name} {special} {note}")

    # -------- EDUCATION --------
    if education and education.lower() != "all":
        allowed = split_csv(education)
        if student["education"] not in allowed:
            return False

    # -------- CATEGORY --------
    if category and category.lower() != "all":
        allowed = [x.upper() for x in split_csv(category)]
        if student["community"] not in allowed:
            return False

    # -------- GENDER --------
    if gender and gender.lower() != "all":
        allowed = [normalize(x) for x in split_csv(gender)]
        if student["gender"] not in allowed:
            return False

    # -------- INCOME --------
    if income and normalize(income) not in ["all", "no limit"]:
        try:
            max_income = int(re.sub(r"[^\d]", "", income))
            if student["income"] > max_income:
                return False
        except:
            pass

    # ================= SPECIAL INTELLIGENT MATCH ================= #

    # -------- FIRST GRADUATE --------
    if "first graduate" in combined:
        if student["first_grad"] != "yes":
            return False

    # -------- STUDENT DISABILITY --------
    if (
        "differently abled students" in combined
        or "students with disabilities" in combined
        or "student disability" in combined
        or "benchmark disabilities" in combined
    ):
        if student["disability"] != "yes":
            return False

    # -------- PARENT DISABILITY (NO BLOCK) --------
    # allow even if student disability = no

    # -------- FEMALE ONLY --------
    if "girl" in combined or "female" in combined or "women" in combined:
        if student["gender"] != "female":
            return False

    # -------- GOVERNMENT SCHOOL --------
    if (
        "government school" in combined
        or "govt school" in combined
        or "studied in government school" in combined
    ):
        if student["govt_school"] != "yes":
            return False

    return True


# ---------------- PARSER ---------------- #

def parse_scheme(chunk):
    return {
        "scheme_name": get_value(chunk, "Scheme Name"),
        "benefit": get_value(chunk, "Benefit"),
        "education": get_value(chunk, "Education Level") or "All",
        "category": get_value(chunk, "Category") or "All",
        "gender": get_value(chunk, "Gender") or "All",
        "income": get_value(chunk, "Max Family Income") or "No Limit",
        "special_condition": get_value(chunk, "Special Condition"),
        "apply_link": get_value(chunk, "Apply Now"),
        "eligibility_note": get_value(chunk, "Eligibility Note")
    }