import os
import re
import secrets
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import Flask, request, session, g, jsonify, render_template, send_from_directory, redirect, url_for
from flask_login import LoginManager, UserMixin, current_user, login_user, logout_user
from flask_wtf import CSRFProtect
from flask_wtf.csrf import CSRFError, generate_csrf
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.environ.get("DATABASE_PATH") or os.path.join(BASE_DIR, "app.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")
UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER") or os.path.join(BASE_DIR, "uploads")
FLASK_SECRET_KEY = os.environ.get("FLASK_SECRET_KEY") or "dev-only-change-this-secret-key"
SESSION_LIFETIME_HOURS = int(os.environ.get("SESSION_LIFETIME_HOURS", "12"))
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
MAX_ADMIN_ACCOUNTS = 3
ADMIN_REGISTRATION_SECRET = os.environ.get("ADMIN_REGISTRATION_SECRET", "change-this-admin-secret")
COMPLAINT_CATEGORIES = {
    "mess department",
    "it department",
    "maintenance",
    "academic",
    "facility",
    "general",
}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = FLASK_SECRET_KEY
app.secret_key = app.config["SECRET_KEY"]
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_PERMANENT"] = False
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=SESSION_LIFETIME_HOURS)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["WTF_CSRF_TIME_LIMIT"] = None

login_manager = LoginManager(app)
login_manager.login_view = "student_login_page"
csrf = CSRFProtect(app)

EMAIL_ENABLED = os.environ.get("EMAIL_ENABLED", "false").lower() == "true"
SMS_ENABLED = os.environ.get("SMS_ENABLED", "false").lower() == "true"

if EMAIL_ENABLED:
    from flask_mail import Mail, Message
    app.config["MAIL_SERVER"] = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    app.config["MAIL_PORT"] = int(os.environ.get("MAIL_PORT", 587))
    app.config["MAIL_USE_TLS"] = os.environ.get("MAIL_USE_TLS", "true").lower() == "true"
    app.config["MAIL_USERNAME"] = os.environ.get("MAIL_USERNAME")
    app.config["MAIL_PASSWORD"] = os.environ.get("MAIL_PASSWORD")
    app.config["MAIL_DEFAULT_SENDER"] = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@complaints.local")
    mail = Mail(app)

if SMS_ENABLED:
    from twilio.rest import Client
    TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
    TWILIO_PHONE = os.environ.get("TWILIO_PHONE")
    twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


class AuthUser(UserMixin):
    def __init__(self, row):
        self.id = str(row["id"])
        self.username = row["username"]
        self.email = row["email"]
        self.role = normalize_role(row["role"])
        self.email_verified = bool(row["email_verified"])

    def as_dict(self):
        return {
            "id": int(self.id),
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "email_verified": self.email_verified,
        }

    def __getitem__(self, key):
        return self.as_dict()[key]


@login_manager.user_loader
def load_user(user_id):
    with app.app_context():
        db = sqlite3.connect(DATABASE_PATH)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA journal_mode=MEMORY")
            row = db.execute(
                "SELECT id, username, email, role, email_verified FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return AuthUser(row) if row else None
        finally:
            db.close()


@login_manager.unauthorized_handler
def unauthorized():
    if request.path.startswith("/admin"):
        return redirect(url_for("admin_login_page"))
    if request.accept_mimetypes.accept_json or request.path.startswith(("/complaints", "/analytics", "/uploads", "/me")):
        return jsonify({"error": "authentication required."}), 401
    return redirect(url_for("student_login_page"))


@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    return jsonify({"error": "csrf token missing or invalid."}), 400


@app.context_processor
def inject_csrf_token():
    return {"csrf_token": generate_csrf}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def normalize_role(role):
    return (role or "").strip().lower()


def classify_category(title, description):
    text = f"{title} {description}".lower()
    words = set(re.findall(r"[a-z0-9]+", text))

    category_keywords = {
        "mess department": {
            "mess": 4,
            "food": 4,
            "canteen": 3,
            "meal": 3,
            "breakfast": 2,
            "lunch": 2,
            "dinner": 2,
            "stale": 3,
            "hygiene": 3,
        },
        "it department": {
            "wifi": 4,
            "internet": 4,
            "network": 3,
            "server": 3,
            "portal": 2,
            "website": 2,
            "connection": 3,
            "router": 3,
            "laptop": 2,
            "system": 2,
        },
        "maintenance": {
            "electricity": 4,
            "power": 4,
            "fan": 3,
            "light": 3,
            "socket": 3,
            "leak": 3,
            "plumbing": 3,
            "water": 2,
            "broken": 2,
            "repair": 2,
        },
        "academic": {
            "course": 3,
            "subject": 3,
            "faculty": 2,
            "teacher": 2,
            "professor": 2,
            "exam": 4,
            "timetable": 3,
            "schedule": 3,
            "attendance": 3,
            "grading": 3,
        },
        "facility": {
            "facility": 4,
            "classroom": 3,
            "library": 3,
            "laboratory": 3,
            "hostel": 2,
            "washroom": 3,
            "cleanliness": 3,
            "security": 3,
            "campus": 2,
            "infrastructure": 3,
        },
    }

    scores = {category: 0 for category in category_keywords}
    for category, keyword_map in category_keywords.items():
        for keyword, weight in keyword_map.items():
            if keyword in words:
                scores[category] += weight
            elif keyword in text:
                scores[category] += max(1, weight - 1)

    best_category = max(scores, key=scores.get)
    if scores[best_category] > 0:
        return best_category
    return "general"


def compute_priority(category, title, description):
    text = f"{title} {description}".lower()
    urgent_signals = {
        "urgent",
        "immediately",
        "asap",
        "emergency",
        "critical",
        "unsafe",
        "danger",
        "fire",
        "injury",
        "accident",
        "short circuit",
    }
    medium_signals = {
        "soon",
        "delay",
        "issue",
        "problem",
        "slow",
        "not working",
    }
    low_signals = {"normal", "minor", "whenever", "no rush"}

    if any(keyword in text for keyword in urgent_signals):
        return "high"
    if category == "maintenance" and any(keyword in text for keyword in ["electricity", "power", "spark", "leak"]):
        return "high"
    if any(keyword in text for keyword in low_signals):
        return "low"
    if any(keyword in text for keyword in medium_signals):
        return "medium"
    if category in {"maintenance", "it department", "mess department"}:
        return "medium"
    return "low"


def save_uploaded_image(image):
    if image and image.filename and allowed_file(image.filename):
        filename = secure_filename(image.filename)
        base, ext = os.path.splitext(filename)
        destination = os.path.join(UPLOAD_FOLDER, filename)
        counter = 1
        while os.path.exists(destination):
            filename = f"{base}_{counter}{ext}"
            destination = os.path.join(UPLOAD_FOLDER, filename)
            counter += 1
        image.save(destination)
        return filename
    return None


def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE_PATH)
        db.execute("PRAGMA journal_mode=MEMORY")
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_db(exception=None):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
        db.executescript(schema_file.read())
    ensure_user_security_columns(db)
    ensure_complaint_detail_columns(db)
    ensure_password_reset_table(db)
    db.commit()


def ensure_user_security_columns(db):
    existing_columns = {
        row["name"] for row in db.execute("PRAGMA table_info(users)").fetchall()
    }
    added_email_verified = "email_verified" not in existing_columns
    required_columns = {
        "email_verified": "INTEGER NOT NULL DEFAULT 0",
        "email_verification_token": "TEXT",
        "email_verification_sent_at": "TEXT",
    }
    for column, column_type in required_columns.items():
        if column not in existing_columns:
            db.execute(f"ALTER TABLE users ADD COLUMN {column} {column_type}")
    if added_email_verified:
        db.execute("UPDATE users SET email_verified = 1 WHERE email_verification_token IS NULL")


def ensure_complaint_detail_columns(db):
    existing_columns = {
        row["name"] for row in db.execute("PRAGMA table_info(complaints)").fetchall()
    }
    required_columns = {
        "complainant_name": "TEXT",
        "contact_email": "TEXT",
        "phone": "TEXT",
        "location": "TEXT",
    }
    for column, column_type in required_columns.items():
        if column not in existing_columns:
            db.execute(f"ALTER TABLE complaints ADD COLUMN {column} {column_type}")


def ensure_password_reset_table(db):
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token TEXT NOT NULL UNIQUE,
            expires_at TEXT NOT NULL,
            used_at TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )


def query_user_by_email(email):
    db = get_db()
    return db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def query_user_by_username(username):
    db = get_db()
    return db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def query_user_by_id(user_id):
    db = get_db()
    return db.execute("SELECT id, username, email, role, email_verified FROM users WHERE id = ?", (user_id,)).fetchone()


def count_admin_users():
    db = get_db()
    return db.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0]


def query_complaint_by_id(complaint_id):
    db = get_db()
    return db.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()


def query_complaint_by_image_path(image_path):
    db = get_db()
    return db.execute("SELECT * FROM complaints WHERE image_path = ?", (image_path,)).fetchone()


def query_complaints_for_user(user_id, category=None, status=None, priority=None):
    db = get_db()
    query = "SELECT id, user_id, complainant_name, contact_email, phone, location, title, description, status, category, priority, image_path, created_at FROM complaints WHERE user_id = ?"
    params = [user_id]
    if category:
        query += " AND category = ?"
        params.append(category)
    if status:
        query += " AND status = ?"
        params.append(status)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY created_at DESC"
    return db.execute(query, tuple(params)).fetchall()


def query_all_complaints(category=None, status=None, priority=None):
    db = get_db()
    query = "SELECT id, user_id, complainant_name, contact_email, phone, location, title, description, status, category, priority, image_path, created_at FROM complaints WHERE 1=1"
    params = []
    if category:
        query += " AND category = ?"
        params.append(category)
    if status:
        query += " AND status = ?"
        params.append(status)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY created_at DESC"
    return db.execute(query, tuple(params)).fetchall()


def create_complaint(user_id, complainant_name, contact_email, phone, location, title, description, category, priority, image_path=None):
    db = get_db()
    created_at = datetime.now(timezone.utc).isoformat()
    cursor = db.execute(
        "INSERT INTO complaints (user_id, complainant_name, contact_email, phone, location, title, description, status, category, priority, image_path, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, complainant_name, contact_email, phone, location, title, description, "pending", category, priority, image_path, created_at),
    )
    db.commit()
    return cursor.lastrowid


def update_complaint_status(complaint_id, status):
    db = get_db()
    db.execute("UPDATE complaints SET status = ? WHERE id = ?", (status, complaint_id))
    db.commit()


def update_complaint_management(complaint_id, status, category):
    db = get_db()
    db.execute(
        "UPDATE complaints SET status = ?, category = ? WHERE id = ?",
        (status, category, complaint_id),
    )
    db.commit()


def create_email_verification_token(user_id):
    token = secrets.token_urlsafe(32)
    db = get_db()
    db.execute(
        "UPDATE users SET email_verification_token = ?, email_verification_sent_at = ? WHERE id = ?",
        (token, datetime.now(timezone.utc).isoformat(), user_id),
    )
    db.commit()
    return token


def verify_user_email(token):
    db = get_db()
    user = db.execute(
        "SELECT id FROM users WHERE email_verification_token = ?",
        (token,),
    ).fetchone()
    if user is None:
        return False
    db.execute(
        "UPDATE users SET email_verified = 1, email_verification_token = NULL WHERE id = ?",
        (user["id"],),
    )
    db.commit()
    return True


def send_email_verification(user, token):
    verification_url = url_for("verify_email", token=token, _external=True)
    message = f"Verify your complaint system account: {verification_url}"
    return send_email_notification(user["email"], "Verify your Complaint System account", message)


def create_password_reset_token(user_id):
    db = get_db()
    ensure_password_reset_table(db)
    now = datetime.now(timezone.utc)
    db.execute(
        "UPDATE password_reset_tokens SET used_at = ? WHERE user_id = ? AND used_at IS NULL",
        (now.isoformat(), user_id),
    )
    token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(hours=1)
    db.execute(
        "INSERT INTO password_reset_tokens (user_id, token, expires_at, created_at) VALUES (?, ?, ?, ?)",
        (user_id, token, expires_at.isoformat(), now.isoformat()),
    )
    db.commit()
    return token


def query_valid_password_reset_token(token):
    db = get_db()
    ensure_password_reset_table(db)
    reset_token = db.execute(
        """
        SELECT password_reset_tokens.*, users.role
        FROM password_reset_tokens
        JOIN users ON users.id = password_reset_tokens.user_id
        WHERE password_reset_tokens.token = ?
        """,
        (token,),
    ).fetchone()

    if reset_token is None or reset_token["used_at"] is not None or reset_token["role"] != "admin":
        return None
    if datetime.fromisoformat(reset_token["expires_at"]) <= datetime.now(timezone.utc):
        return None
    return reset_token


def reset_admin_password(token, password):
    reset_token = query_valid_password_reset_token(token)
    if reset_token is None:
        return False

    db = get_db()
    db.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (generate_password_hash(password), reset_token["user_id"]),
    )
    db.execute(
        "UPDATE password_reset_tokens SET used_at = ? WHERE id = ?",
        (datetime.now(timezone.utc).isoformat(), reset_token["id"]),
    )
    db.commit()
    return True


def update_admin_password_by_email(email, password):
    user = query_user_by_email(email)
    if user is None or user["role"] != "admin":
        return False

    db = get_db()
    db.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (generate_password_hash(password), user["id"]),
    )
    db.commit()
    return True


def is_admin():
    return g.current_user is not None and normalize_role(g.current_user["role"]) == "admin"


def is_student():
    return g.current_user is not None and normalize_role(g.current_user["role"]) == "student"


def role_home_endpoint():
    if is_admin():
        return "admin_dashboard_page"
    if is_student():
        return "student_submit_page"
    return "student_login_page"


def require_admin_json():
    if g.current_user is None:
        return jsonify({"error": "authentication required."}), 401
    if normalize_role(g.current_user["role"]) != "admin":
        return jsonify({"error": "admin access required."}), 403
    return None


def require_auth_json():
    if g.current_user is None:
        return jsonify({"error": "authentication required."}), 401
    return None


def require_student_json():
    if g.current_user is None:
        return jsonify({"error": "authentication required."}), 401
    if normalize_role(g.current_user["role"]) != "student":
        return jsonify({"error": "student access required."}), 403
    return None


def admin_page_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.current_user is None:
            return redirect(url_for("admin_login_page"))
        if normalize_role(g.current_user["role"]) != "admin":
            return redirect(url_for("admin_login_page"))
        return view(*args, **kwargs)

    return wrapped_view


def student_page_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.current_user is None:
            return redirect(url_for("student_login_page"))
        role = normalize_role(g.current_user["role"])
        if role == "admin":
            return redirect(url_for("admin_dashboard_page"))
        if role != "student":
            logout_user()
            session.clear()
            return redirect(url_for("student_login_page"))
        return view(*args, **kwargs)

    return wrapped_view


@app.before_request
def load_current_user():
    g.current_user = None
    if current_user.is_authenticated:
        g.current_user = current_user
        # Keep an explicit role marker in session for UI and route consistency.
        current_role = normalize_role(current_user.role)
        if session.get("role") != current_role:
            session["role"] = current_role
    elif "role" in session:
        session.pop("role", None)


@app.route("/register", methods=["POST"])
def register():
    payload = request.get_json(silent=True) or request.form
    username = (payload.get("username") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    role = normalize_role(payload.get("role") or "student")
    admin_secret = (payload.get("admin_secret") or "").strip()

    if not username or not email or not password:
        return jsonify({"error": "username, email and password are required."}), 400
    if role not in {"student", "admin"}:
        return jsonify({"error": "role must be student or admin."}), 400
    if role == "admin" and admin_secret != ADMIN_REGISTRATION_SECRET:
        return jsonify({"error": "valid admin secret key is required."}), 403
    if role == "admin" and count_admin_users() > 0 and not is_admin():
        return jsonify({"error": "admin access required."}), 403
    if role == "admin" and count_admin_users() >= MAX_ADMIN_ACCOUNTS:
        return jsonify({"error": f"maximum {MAX_ADMIN_ACCOUNTS} admin accounts can be registered."}), 403
    if len(password) < 8:
        return jsonify({"error": "password must be at least 8 characters."}), 400
    if query_user_by_email(email) is not None:
        return jsonify({"error": "email already registered."}), 400
    if query_user_by_username(username) is not None:
        return jsonify({"error": "username already exists."}), 400

    password_hash = generate_password_hash(password)
    db = get_db()
    db.execute(
        "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
        (username, email, password_hash, role, 0),
    )
    db.commit()
    user = query_user_by_email(email)
    verification_token = create_email_verification_token(user["id"])
    send_email_verification(user, verification_token)
    response = {"message": "registration successful. please verify your email before login."}
    if app.config["TESTING"] or not EMAIL_ENABLED:
        response["verification_token"] = verification_token
        response["verification_url"] = url_for("verify_email", token=verification_token)
    return jsonify(response), 201


@app.route("/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True) or request.form
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    expected_role = normalize_role(payload.get("role") or "")

    if not email or not password:
        return jsonify({"error": "email and password are required."}), 400
    if expected_role and expected_role not in {"student", "admin"}:
        return jsonify({"error": "invalid login role."}), 400

    user = query_user_by_email(email)
    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "invalid email or password."}), 401
    user_role = normalize_role(user["role"])
    if expected_role and user_role != expected_role:
        return jsonify({"error": f"please use the {user_role} login page for this account."}), 403
    if not user["email_verified"]:
        return jsonify({"error": "please verify your email before login."}), 403

    session.clear()
    login_user(AuthUser(user))
    session["role"] = user_role
    session.permanent = True
    session.modified = True
    redirect_to = "/admin/dashboard" if user_role == "admin" else "/student/complaint"
    return jsonify({
        "message": "login successful.",
        "redirect_to": redirect_to,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user_role,
        },
    })


@app.route("/verify-email/<token>", methods=["GET"])
def verify_email(token):
    if not verify_user_email(token):
        return jsonify({"error": "verification link is invalid."}), 400
    return redirect(url_for("student_login_page"))


@app.route("/forgot-password", methods=["POST"])
def forgot_password():
    payload = request.get_json(silent=True) or request.form
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    if not email or not password:
        return jsonify({"error": "email and new password are required."}), 400
    if len(password) < 8:
        return jsonify({"error": "password must be at least 8 characters."}), 400
    if not update_admin_password_by_email(email, password):
        return jsonify({"error": "admin account not found."}), 404

    session.clear()
    return jsonify({"message": "new password saved successfully."})


@app.route("/reset-password", methods=["POST"])
def reset_password():
    payload = request.get_json(silent=True) or request.form
    token = (payload.get("token") or "").strip()
    password = payload.get("password") or ""

    if not token or not password:
        return jsonify({"error": "token and password are required."}), 400
    if len(password) < 8:
        return jsonify({"error": "password must be at least 8 characters."}), 400
    if not reset_admin_password(token, password):
        return jsonify({"error": "reset link is invalid or expired."}), 400

    session.clear()
    return jsonify({"message": "password reset successful."})


@app.route("/logout", methods=["POST", "GET"])
def logout():
    logout_user()
    session.clear()
    if request.method == "GET":
        return redirect(url_for("student_login_page"))
    return jsonify({"message": "logged out."})


@app.route("/")
def home():
    return redirect(url_for(role_home_endpoint()))


@app.route("/admin/login")
def admin_login_page():
    return render_template("admin_login.html")


@app.route("/admin")
@admin_page_required
def admin_home_page():
    return redirect(url_for("admin_dashboard_page"))


@app.route("/admin/register")
def admin_register_page():
    if count_admin_users() > 0 and not is_admin():
        return redirect(url_for("admin_login_page"))
    return render_template(
        "student_register.html",
        role="admin",
        page_title="Admin Register",
        heading="Admin Registration",
        kicker="Admin onboarding",
        headline="Create a new admin account.",
        summary="Register an administrator who can access the dashboard, manage complaints, and update complaint status.",
        button_label="Create Admin Account",
        login_url="/admin/login",
    )


@app.route("/admin/forgot-password")
def admin_forgot_password_page():
    return render_template("forgot_password.html")


@app.route("/admin/reset-password/<token>")
def admin_reset_password_page(token):
    return render_template("reset_password.html", token=token, token_valid=query_valid_password_reset_token(token) is not None)


@app.route("/student/register")
def student_register_page():
    return render_template(
        "student_register.html",
        role="student",
        page_title="Student Register",
        heading="Student Registration",
        kicker="Student access",
        headline="Create your student account.",
        summary="Register as a student to submit complaints and track their status securely.",
        button_label="Create Student Account",
        login_url="/student/login",
    )


@app.route("/student/login")
def student_login_page():
    return render_template("student_login.html")


@app.route("/dashboard")
@app.route("/student/dashboard")
@student_page_required
def student_dashboard_page():
    return render_template("student_dashboard.html")


@app.route("/student/complaint")
@student_page_required
def student_submit_page():
    return render_template("student_submit.html")


@app.route("/submit")
@app.route("/submit-complaint")
@app.route("/student/submit")
@student_page_required
def student_submit_alias_page():
    return redirect(url_for("student_submit_page"))


@app.route("/admin/dashboard")
@admin_page_required
def admin_dashboard_page():
    return render_template("admin_dashboard.html")


@app.route("/admin/complaints")
@admin_page_required
def admin_manage_page():
    return render_template("admin_manage.html")


@app.route("/me", methods=["GET"])
def me():
    if g.current_user is None:
        return jsonify({"error": "not authenticated."}), 401
    return jsonify({"user": dict(g.current_user)})


@app.route("/complaints", methods=["POST"])
def create_complaint_route():
    student_error = require_student_json()
    if student_error:
        return student_error

    payload = request.form if request.content_type and "multipart/form-data" in request.content_type else (request.get_json(silent=True) or request.form)
    complainant_name = (payload.get("complainant_name") or g.current_user["username"]).strip()
    contact_email = (payload.get("contact_email") or g.current_user["email"]).strip().lower()
    phone = (payload.get("phone") or "").strip()
    location = (payload.get("location") or "").strip()
    title = (payload.get("title") or "").strip()
    description = (payload.get("description") or "").strip()
    image = request.files.get("image") if request.files else None

    if not complainant_name or not contact_email or not phone or not location or not title or not description:
        return jsonify({"error": "name, email, phone, location, title and description are required."}), 400

    category = classify_category(title, description)
    priority = compute_priority(category, title, description)
    image_filename = None
    if image and image.filename:
        if not allowed_file(image.filename):
            return jsonify({"error": "invalid image file type."}), 400
        image_filename = save_uploaded_image(image)

    complaint_id = create_complaint(
        g.current_user["id"],
        complainant_name,
        contact_email,
        phone,
        location,
        title,
        description,
        category,
        priority,
        image_filename,
    )
    response = {"message": "complaint created.", "complaint_id": complaint_id, "category": category, "priority": priority}
    if image_filename:
        response["image_url"] = f"/uploads/{image_filename}"
    return jsonify(response), 201


@app.route("/complaints", methods=["GET"])
def list_complaints():
    auth_error = require_auth_json()
    if auth_error:
        return auth_error

    category = request.args.get("category")
    status = request.args.get("status")
    priority = request.args.get("priority")

    if normalize_role(g.current_user["role"]) == "admin":
        complaints = query_all_complaints(category=category, status=status, priority=priority)
    else:
        complaints = query_complaints_for_user(g.current_user["id"], category=category, status=status, priority=priority)

    items = []
    for complaint in complaints:
        item = dict(complaint)
        if item.get("image_path"):
            item["image_url"] = f"/uploads/{item['image_path']}"
        items.append(item)

    return jsonify({"complaints": items})


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    auth_error = require_auth_json()
    if auth_error:
        return auth_error

    complaint = query_complaint_by_image_path(filename)
    if complaint is None:
        return jsonify({"error": "file not found."}), 404
    if normalize_role(g.current_user["role"]) != "admin" and complaint["user_id"] != g.current_user["id"]:
        return jsonify({"error": "access denied."}), 403

    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route("/complaints/<int:complaint_id>", methods=["GET"])
def get_complaint(complaint_id):
    auth_error = require_auth_json()
    if auth_error:
        return auth_error

    complaint = query_complaint_by_id(complaint_id)
    if complaint is None:
        return jsonify({"error": "complaint not found."}), 404
    if normalize_role(g.current_user["role"]) != "admin" and complaint["user_id"] != g.current_user["id"]:
        return jsonify({"error": "access denied."}), 403

    return jsonify({"complaint": dict(complaint)})


@app.route("/analytics", methods=["GET"])
def analytics():
    admin_error = require_admin_json()
    if admin_error:
        return admin_error

    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
    pending = db.execute("SELECT COUNT(*) FROM complaints WHERE status = 'pending'").fetchone()[0]
    in_progress = db.execute("SELECT COUNT(*) FROM complaints WHERE status = 'in_progress'").fetchone()[0]
    resolved = db.execute("SELECT COUNT(*) FROM complaints WHERE status = 'resolved'").fetchone()[0]

    category_stats = db.execute(
        "SELECT category, COUNT(*) as count FROM complaints GROUP BY category"
    ).fetchall()

    priority_stats = db.execute(
        "SELECT priority, COUNT(*) as count FROM complaints GROUP BY priority"
    ).fetchall()

    return jsonify({
        "summary": {
            "total_complaints": total,
            "pending_complaints": pending,
            "in_progress_complaints": in_progress,
            "resolved_complaints": resolved,
        },
        "by_category": {row[0]: row[1] for row in category_stats},
        "by_priority": {row[0]: row[1] for row in priority_stats},
    })


def send_email_notification(email, subject, message):
    if not EMAIL_ENABLED:
        return False
    try:
        msg = Message(subject=subject, recipients=[email], body=message)
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email send error: {e}")
        return False


def send_sms_notification(phone, message):
    if not SMS_ENABLED:
        return False
    try:
        twilio_client.messages.create(
            body=message,
            from_=TWILIO_PHONE,
            to=phone,
        )
        return True
    except Exception as e:
        print(f"SMS send error: {e}")
        return False


@app.route("/complaints/<int:complaint_id>", methods=["PUT"])
def update_complaint(complaint_id):
    admin_error = require_admin_json()
    if admin_error:
        return admin_error

    complaint = query_complaint_by_id(complaint_id)
    if complaint is None:
        return jsonify({"error": "complaint not found."}), 404

    payload = request.get_json(silent=True) or request.form
    status = (payload.get("status") or "").strip().lower()
    category = (payload.get("category") or complaint["category"]).strip().lower()
    if status not in {"pending", "in_progress", "resolved"}:
        return jsonify({"error": "invalid status value."}), 400
    if category not in COMPLAINT_CATEGORIES:
        return jsonify({"error": "invalid department value."}), 400

    update_complaint_management(complaint_id, status, category)

    db = get_db()
    user = db.execute("SELECT email FROM users WHERE id = ?", (complaint["user_id"],)).fetchone()
    if user:
        subject = f"Complaint Status Update: {complaint['title']}"
        message = f"Your complaint has been updated to status: {status.replace('_', ' ').title()}"
        send_email_notification(user["email"], subject, message)

    return jsonify({"message": "complaint updated.", "complaint_id": complaint_id, "status": status, "category": category})


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "init-db":
        with app.app_context():
            init_db()
            print("Database initialized at", DATABASE_PATH)
    else:
        with app.app_context():
            init_db()
        app.run(host="0.0.0.0", port=5000, debug=True)
