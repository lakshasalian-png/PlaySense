import os
import json
import sqlite3
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from analyzer import analyze_video

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "outputs")
DATABASE = os.path.join(BASE_DIR, "playsense.db")
ALLOWED_EXTENSIONS = {"mp4", "mov", "avi", "mkv"}

app = Flask(__name__)
app.secret_key = os.environ.get("PLAYSENSE_SECRET", "change-this-secret-key-for-your-project")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 150 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection

def init_db():
    with get_db() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            activity TEXT NOT NULL,
            reps INTEGER NOT NULL,
            average_knee_angle REAL,
            feedback TEXT NOT NULL,
            video_filename TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 6:
            flash("Use a username of at least 3 characters and a password of at least 6 characters.", "danger")
            return render_template("register.html")
        try:
            with get_db() as db:
                db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                           (username, generate_password_hash(password)))
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That username is already taken.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as db:
        recent = db.execute(
            "SELECT * FROM sessions WHERE user_id = ? ORDER BY id DESC LIMIT 5",
            (session["user_id"],)
        ).fetchall()
    return render_template("dashboard.html", recent=recent)

@app.route("/analyze", methods=["GET", "POST"])
@login_required
def analyze():
    if request.method == "POST":
        activity = request.form.get("activity", "squat").lower()
        if activity not in {"squat", "lunge", "vertical_jump"}:
            flash("Please select a supported activity.", "danger")
            return redirect(url_for("analyze"))
        uploaded = request.files.get("video")
        if not uploaded or uploaded.filename == "":
            flash("Choose a video file first.", "danger")
            return redirect(url_for("analyze"))
        if not allowed_file(uploaded.filename):
            flash("Use an MP4, MOV, AVI or MKV video.", "danger")
            return redirect(url_for("analyze"))

        safe_name = secure_filename(uploaded.filename)
        unique_name = f"user{session['user_id']}_{int(datetime.now().timestamp())}_{safe_name}"
        input_path = os.path.join(UPLOAD_FOLDER, unique_name)
        uploaded.save(input_path)

        try:
            result = analyze_video(input_path, activity)
        except Exception as error:
            app.logger.exception("Video analysis failed")
            flash(f"Could not analyse this video. Check that it is a valid video and try again. Details: {error}", "danger")
            return redirect(url_for("analyze"))

        with get_db() as db:
            db.execute("""INSERT INTO sessions
                (user_id, activity, reps, average_knee_angle, feedback, video_filename, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (session["user_id"], activity, result["reps"], result["average_knee_angle"],
                 json.dumps(result["feedback"]), unique_name, datetime.now().strftime("%d %b %Y, %I:%M %p")))

        return render_template("result.html", result=result, activity=activity, filename=unique_name)
    return render_template("analyze.html")

@app.route("/history")
@login_required
def history():
    with get_db() as db:
        records = db.execute(
            "SELECT * FROM sessions WHERE user_id = ? ORDER BY id DESC",
            (session["user_id"],)
        ).fetchall()
    return render_template("history.html", records=records)

@app.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    # Only serve files belonging to the signed-in user's own records.
    with get_db() as db:
        record = db.execute("SELECT id FROM sessions WHERE user_id = ? AND video_filename = ?",
                            (session["user_id"], filename)).fetchone()
    if not record:
        flash("Video not found.", "warning")
        return redirect(url_for("history"))
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.errorhandler(413)
def too_large(_error):
    flash("The video is larger than the 150 MB upload limit.", "danger")
    return redirect(url_for("analyze"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
