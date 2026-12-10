import os
import uuid
from functools import wraps

import pymysql
from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_DIR = os.path.join(BASE_DIR, "storage")

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")


def get_db():
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
    )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username and password are required.", "error")
            return redirect(url_for("register"))

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (username, generate_password_hash(password)),
                )
            conn.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except pymysql.err.IntegrityError:
            conn.rollback()
            flash("That username is already taken.", "error")
            return redirect(url_for("register"))
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, username, password_hash FROM users WHERE username = %s",
                    (username,),
                )
                row = cur.fetchone()
        finally:
            conn.close()

        if row and check_password_hash(row["password_hash"], password):
            session.clear()
            session["user_id"] = row["id"]
            session["username"] = row["username"]
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, original_name, size_bytes, uploaded_at "
                "FROM files WHERE user_id = %s ORDER BY uploaded_at DESC",
                (session["user_id"],),
            )
            files = cur.fetchall()
    finally:
        conn.close()
    return render_template("dashboard.html", files=files)


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    uploaded = request.files.get("file")
    if not uploaded or uploaded.filename == "":
        flash("No file selected.", "error")
        return redirect(url_for("dashboard"))

    original_name = secure_filename(uploaded.filename) or "file"
    ext = os.path.splitext(original_name)[1]
    stored_name = uuid.uuid4().hex + ext
    user_dir = os.path.join(STORAGE_DIR, f"user_{session['user_id']}")
    os.makedirs(user_dir, exist_ok=True)
    path = os.path.join(user_dir, stored_name)
    uploaded.save(path)
    size = os.path.getsize(path)

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO files (user_id, original_name, stored_name, size_bytes) "
                "VALUES (%s, %s, %s, %s)",
                (session["user_id"], original_name, stored_name, size),
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"Uploaded {original_name}.", "success")
    return redirect(url_for("dashboard"))


@app.route("/download/<int:file_id>")
@login_required
def download(file_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT original_name, stored_name FROM files "
                "WHERE id = %s AND user_id = %s",
                (file_id, session["user_id"]),
            )
            row = cur.fetchone()
    finally:
        conn.close()

    if not row:
        abort(404)

    path = os.path.join(
        STORAGE_DIR, f"user_{session['user_id']}", row["stored_name"]
    )
    if not os.path.exists(path):
        abort(404)

    return send_file(path, as_attachment=True, download_name=row["original_name"])


@app.route("/delete/<int:file_id>", methods=["POST"])
@login_required
def delete(file_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT stored_name FROM files WHERE id = %s AND user_id = %s",
                (file_id, session["user_id"]),
            )
            row = cur.fetchone()
            if row:
                cur.execute(
                    "DELETE FROM files WHERE id = %s AND user_id = %s",
                    (file_id, session["user_id"]),
                )
        conn.commit()
    finally:
        conn.close()

    if not row:
        abort(404)

    path = os.path.join(
        STORAGE_DIR, f"user_{session['user_id']}", row["stored_name"]
    )
    if os.path.exists(path):
        os.remove(path)

    flash("File deleted.", "success")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
