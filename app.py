import os


from flask import Flask, render_template, request, redirect, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "hostelease_secret_key"
DB_PATH = os.path.join(app.root_path, "hostel.db")

# Create database

# Create database
def create_database():
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            message TEXT
        )
    """)

    conn.commit()
    conn.close()
create_database()


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Registration page
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DB_PATH)

        try:
            hashed_password = generate_password_hash(password)

            conn.execute(
                "INSERT INTO students (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )
            conn.commit()
            return redirect("/login")

        except sqlite3.IntegrityError:
            return "This email is already registered!"

        finally:
            conn.close()

    return render_template("register.html")


# Login page
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DB_PATH)
        student = conn.execute(
            "SELECT * FROM students WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if student and check_password_hash(student[3], password):
            session["student_id"] = student[0]
            session["student_name"] = student[1]
            return redirect("/dashboard")

        return "Invalid email or password!"

    return render_template("login.html")


# Student dashboard
@app.route("/dashboard")
def dashboard():
    if "student_id" not in session:
        return redirect("/login")

    return render_template(
        "dashboard.html",
        name=session["student_name"]
    )
@app.route("/rooms")
def rooms():
    if "student_id" not in session:
        return redirect("/login")

    return render_template("rooms.html")
@app.route("/complaint", methods=["GET", "POST"])
def complaint():
    if "student_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        message = request.form["message"]

        conn = sqlite3.connect(DB_PATH)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER,
                message TEXT
            )
        """)

        conn.execute(
            "INSERT INTO complaints (student_id, message) VALUES (?, ?)",
            (session["student_id"], message)
        )

        conn.commit()
        conn.close()

        return "Complaint submitted successfully! <a href='/dashboard'>Back to Dashboard</a>"

    return render_template("complaint.html")
@app.route("/my_complaints")
def my_complaints():
    if "student_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect(DB_PATH)

    complaints = conn.execute(
        "SELECT * FROM complaints WHERE student_id = ?",
        (session["student_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "my_complaints.html",
        complaints=complaints
    )# Admin Login
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session["admin"] = True
            return redirect("/admin")

        return "Invalid Admin Login!"

    return render_template("admin_login.html")# Admin Dashboard
@app.route("/admin")
def admin_dashboard():

    if not session.get("admin"):
        return redirect("/admin-login")

    conn = sqlite3.connect(DB_PATH)

    complaints = conn.execute("""
        SELECT complaints.id, students.name,
        students.email, complaints.message
        FROM complaints
        JOIN students
        ON complaints.student_id = students.id
    """).fetchall()

    conn.close()

    return render_template(
        "admin_dashboard.html",
        complaints=complaints
    ) 
@app.route("/admin-logout")
def admin_logout():
    session.pop("admin", None)
    return redirect("/admin-login")
# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    create_database()
    app.run(debug=True)
