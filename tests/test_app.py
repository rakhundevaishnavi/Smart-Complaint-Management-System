import tempfile
from io import BytesIO

import app as complaint_app
from werkzeug.security import generate_password_hash


def setup_test_environment(tmp_path):
    db_path = tmp_path / "test_app.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    complaint_app.DATABASE_PATH = str(db_path)
    complaint_app.UPLOAD_FOLDER = str(upload_dir)
    complaint_app.app.config["TESTING"] = True
    complaint_app.app.config["WTF_CSRF_ENABLED"] = False
    with complaint_app.app.app_context():
        complaint_app.init_db()


def verify_registered_email(client, response):
    token = response.json["verification_token"]
    verify_response = client.get(f"/verify-email/{token}")
    assert verify_response.status_code == 302


def test_student_register_login_submit_track(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    dashboard_redirect = client.get("/dashboard")
    assert dashboard_redirect.status_code == 302
    assert "/student/login" in dashboard_redirect.headers["Location"]

    submit_redirect = client.get("/submit")
    assert submit_redirect.status_code == 302
    assert "/student/login" in submit_redirect.headers["Location"]

    submit_complaint_redirect = client.get("/submit-complaint")
    assert submit_complaint_redirect.status_code == 302
    assert "/student/login" in submit_complaint_redirect.headers["Location"]

    unauthenticated_response = client.post(
        "/complaints",
        data={
            "complainant_name": "Student One",
            "contact_email": "student1@example.com",
            "phone": "9876543210",
            "location": "Hostel A Room 12",
            "title": "WiFi down",
            "description": "My internet is not working immediately and needs attention.",
        },
        content_type="multipart/form-data",
    )
    assert unauthenticated_response.status_code == 401

    response = client.post(
        "/register",
        json={"username": "student1", "email": "student1@example.com", "password": "pass1234", "role": "student"},
    )
    assert response.status_code == 201
    assert response.json["message"] == "registration successful. please verify your email before login."
    verify_registered_email(client, response)

    response = client.post(
        "/login",
        json={"email": "student1@example.com", "password": "pass1234", "role": "student"},
    )
    assert response.status_code == 200
    assert response.json["message"] == "login successful."
    assert response.json["redirect_to"] == "/student/complaint"
    assert response.json["user"]["role"] == "student"
    with client.session_transaction() as session_data:
        assert session_data.get("role") == "student"

    dashboard_response = client.get("/dashboard")
    assert dashboard_response.status_code == 200

    submit_page_response = client.get("/submit")
    assert submit_page_response.status_code == 302
    assert "/student/complaint" in submit_page_response.headers["Location"]

    submit_complaint_page_response = client.get("/submit-complaint")
    assert submit_complaint_page_response.status_code == 302
    assert "/student/complaint" in submit_complaint_page_response.headers["Location"]

    response = client.post(
        "/complaints",
        data={
            "complainant_name": "Student One",
            "contact_email": "student1@example.com",
            "phone": "9876543210",
            "location": "Hostel A Room 12",
            "title": "WiFi down",
            "description": "My internet is not working immediately and needs attention.",
            "image": (BytesIO(b"fakeimagecontent"), "screenshot.png"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 201
    assert response.json["message"] == "complaint created."
    assert response.json["category"] == "it department"
    assert response.json["priority"] == "high"

    response = client.get("/complaints")
    assert response.status_code == 200
    complaints = response.json["complaints"]
    assert len(complaints) == 1
    assert complaints[0]["status"] == "pending"
    assert complaints[0]["complainant_name"] == "Student One"
    assert complaints[0]["contact_email"] == "student1@example.com"
    assert complaints[0]["phone"] == "9876543210"
    assert complaints[0]["location"] == "Hostel A Room 12"
    assert complaints[0]["category"] == "it department"
    assert complaints[0]["priority"] == "high"


def test_admin_login_view_update_status(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    admin_register = client.post(
        "/register",
        json={"username": "admin2", "email": "admin2@example.com", "password": "adminpass", "role": "admin", "admin_secret": complaint_app.ADMIN_REGISTRATION_SECRET},
    )
    assert admin_register.status_code == 201
    verify_registered_email(client, admin_register)

    admin_login = client.post(
        "/login",
        json={"email": "admin2@example.com", "password": "adminpass", "role": "admin"},
    )
    assert admin_login.status_code == 200

    with complaint_app.app.app_context():
        db = complaint_app.get_db()
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
            ("student2", "student2@example.com", generate_password_hash("pass1234"), "student", 1),
        )
        student_id = db.execute("SELECT id FROM users WHERE email = ?", ("student2@example.com",)).fetchone()[0]
        db.commit()

        complaint_id = complaint_app.create_complaint(
            student_id,
            "Student Two",
            "student2@example.com",
            "9876543211",
            "Lab 3",
            "Electricity failure",
            "The fan is not working immediately and the room is too hot.",
            "maintenance",
            "high",
        )

    response = client.get("/complaints")
    assert response.status_code == 200
    assert len(response.json["complaints"]) >= 1

    update_response = client.put(
        f"/complaints/{complaint_id}",
        json={"status": "in_progress", "category": "facility"},
    )
    assert update_response.status_code == 200
    assert update_response.json["message"] == "complaint updated."
    assert update_response.json["category"] == "facility"

    view_response = client.get(f"/complaints/{complaint_id}")
    assert view_response.status_code == 200
    assert view_response.json["complaint"]["status"] == "in_progress"
    assert view_response.json["complaint"]["category"] == "facility"


def test_student_cannot_access_admin_routes(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    with complaint_app.app.app_context():
        db = complaint_app.get_db()
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
            ("student3", "student3@example.com", generate_password_hash("pass1234"), "student", 1),
        )
        db.commit()

    response = client.post(
        "/login",
        json={"email": "student3@example.com", "password": "pass1234", "role": "student"},
    )
    assert response.status_code == 200
    assert response.json["user"]["role"] == "student"

    analytics_response = client.get("/analytics")
    assert analytics_response.status_code == 403
    assert analytics_response.json["error"] == "admin access required."

    admin_root_response = client.get("/admin")
    assert admin_root_response.status_code == 302
    assert "/admin/login" in admin_root_response.headers["Location"]

    admin_page_response = client.get("/admin/dashboard")
    assert admin_page_response.status_code == 302
    assert "/admin/login" in admin_page_response.headers["Location"]

    admin_manage_response = client.get("/admin/complaints")
    assert admin_manage_response.status_code == 302
    assert "/admin/login" in admin_manage_response.headers["Location"]

    student_page_response = client.get("/student/dashboard")
    assert student_page_response.status_code == 200

    dashboard_alias_response = client.get("/dashboard")
    assert dashboard_alias_response.status_code == 200


def test_students_only_view_their_own_complaints_and_admin_views_all(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    with complaint_app.app.app_context():
        db = complaint_app.get_db()
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
            ("student_a", "student_a@example.com", generate_password_hash("pass1234"), "student", 1),
        )
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
            ("student_b", "student_b@example.com", generate_password_hash("pass1234"), "student", 1),
        )
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
            ("admin_all", "admin_all@example.com", generate_password_hash("adminpass"), "admin", 1),
        )
        student_a_id = db.execute("SELECT id FROM users WHERE email = ?", ("student_a@example.com",)).fetchone()[0]
        student_b_id = db.execute("SELECT id FROM users WHERE email = ?", ("student_b@example.com",)).fetchone()[0]
        db.commit()

        complaint_a_id = complaint_app.create_complaint(
            student_a_id,
            "Student A",
            "student_a@example.com",
            "9000000001",
            "Hostel A",
            "WiFi issue",
            "WiFi is slow.",
            "it department",
            "medium",
        )
        complaint_b_id = complaint_app.create_complaint(
            student_b_id,
            "Student B",
            "student_b@example.com",
            "9000000002",
            "Hostel B",
            "Mess food issue",
            "Food is cold.",
            "mess department",
            "medium",
        )

    client.post("/login", json={"email": "student_a@example.com", "password": "pass1234", "role": "student"})

    student_list = client.get("/complaints")
    assert student_list.status_code == 200
    student_ids = {complaint["id"] for complaint in student_list.json["complaints"]}
    assert student_ids == {complaint_a_id}

    own_complaint = client.get(f"/complaints/{complaint_a_id}")
    assert own_complaint.status_code == 200

    other_complaint = client.get(f"/complaints/{complaint_b_id}")
    assert other_complaint.status_code == 403
    assert other_complaint.json["error"] == "access denied."

    student_update_own = client.put(f"/complaints/{complaint_a_id}", json={"status": "resolved"})
    assert student_update_own.status_code == 403
    assert student_update_own.json["error"] == "admin access required."

    student_update_other = client.put(f"/complaints/{complaint_b_id}", json={"status": "resolved"})
    assert student_update_other.status_code == 403
    assert student_update_other.json["error"] == "admin access required."

    client.post("/logout")
    client.post("/login", json={"email": "admin_all@example.com", "password": "adminpass", "role": "admin"})

    admin_list = client.get("/complaints")
    assert admin_list.status_code == 200
    admin_ids = {complaint["id"] for complaint in admin_list.json["complaints"]}
    assert {complaint_a_id, complaint_b_id}.issubset(admin_ids)

    admin_update = client.put(f"/complaints/{complaint_b_id}", json={"status": "resolved", "category": "academic"})
    assert admin_update.status_code == 200
    assert admin_update.json["category"] == "academic"

    admin_dashboard = client.get("/admin/dashboard")
    assert admin_dashboard.status_code == 200

    admin_root = client.get("/admin")
    assert admin_root.status_code == 302
    assert "/admin/dashboard" in admin_root.headers["Location"]

    admin_manage = client.get("/admin/complaints")
    assert admin_manage.status_code == 200

    admin_to_student_dashboard = client.get("/dashboard")
    assert admin_to_student_dashboard.status_code == 302
    assert "/admin/dashboard" in admin_to_student_dashboard.headers["Location"]

    admin_to_student_submit = client.get("/submit")
    assert admin_to_student_submit.status_code == 302
    assert "/admin/dashboard" in admin_to_student_submit.headers["Location"]

    admin_submit = client.post(
        "/complaints",
        data={
            "complainant_name": "Admin",
            "contact_email": "admin_all@example.com",
            "phone": "9000000003",
            "location": "Office",
            "title": "Admin-created complaint",
            "description": "Admins should manage, not submit.",
        },
        content_type="multipart/form-data",
    )
    assert admin_submit.status_code == 403
    assert admin_submit.json["error"] == "student access required."


def test_complaint_uploads_are_role_protected(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    with complaint_app.app.app_context():
        db = complaint_app.get_db()
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
            ("upload_owner", "upload_owner@example.com", generate_password_hash("pass1234"), "student", 1),
        )
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
            ("upload_other", "upload_other@example.com", generate_password_hash("pass1234"), "student", 1),
        )
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, email_verified) VALUES (?, ?, ?, ?, ?)",
            ("upload_admin", "upload_admin@example.com", generate_password_hash("adminpass"), "admin", 1),
        )
        db.commit()

    client.post("/login", json={"email": "upload_owner@example.com", "password": "pass1234", "role": "student"})
    submit_response = client.post(
        "/complaints",
        data={
            "complainant_name": "Upload Owner",
            "contact_email": "upload_owner@example.com",
            "phone": "9000000004",
            "location": "Hostel C",
            "title": "Broken socket",
            "description": "Power socket is broken.",
            "image": (BytesIO(b"fakeimagecontent"), "socket.png"),
        },
        content_type="multipart/form-data",
    )
    assert submit_response.status_code == 201
    image_url = submit_response.json["image_url"]

    owner_image = client.get(image_url)
    assert owner_image.status_code == 200

    client.post("/logout")
    client.post("/login", json={"email": "upload_other@example.com", "password": "pass1234", "role": "student"})
    other_student_image = client.get(image_url)
    assert other_student_image.status_code == 403

    client.post("/logout")
    client.post("/login", json={"email": "upload_admin@example.com", "password": "adminpass", "role": "admin"})
    admin_image = client.get(image_url)
    assert admin_image.status_code == 200


def test_admin_register_page_is_available(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    response = client.get("/admin/register")
    assert response.status_code == 200
    assert b"Admin Registration" in response.data
    assert b'value="admin"' in response.data


def test_login_pages_are_separate_and_role_specific(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    student_login_page = client.get("/student/login")
    assert student_login_page.status_code == 200
    assert b"Student Login" in student_login_page.data
    assert b'value="student"' in student_login_page.data
    assert b'value="admin"' not in student_login_page.data

    admin_login_page = client.get("/admin/login")
    assert admin_login_page.status_code == 200
    assert b"Admin Login" in admin_login_page.data
    assert b'value="admin"' in admin_login_page.data
    assert b'value="student"' not in admin_login_page.data

    client.post(
        "/register",
        json={"username": "student_role", "email": "student_role@example.com", "password": "pass1234", "role": "student"},
    )
    wrong_login = client.post(
        "/login",
        json={"email": "student_role@example.com", "password": "pass1234", "role": "admin"},
    )
    assert wrong_login.status_code == 403
    assert wrong_login.json["error"] == "please use the student login page for this account."


def test_admin_secret_and_email_verification_are_required(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    bad_admin = client.post(
        "/register",
        json={
            "username": "bad_admin_secret",
            "email": "bad_admin_secret@example.com",
            "password": "adminpass",
            "role": "admin",
            "admin_secret": "wrong-secret",
        },
    )
    assert bad_admin.status_code == 403
    assert bad_admin.json["error"] == "valid admin secret key is required."

    student = client.post(
        "/register",
        json={"username": "verify_me", "email": "verify_me@example.com", "password": "pass1234", "role": "student"},
    )
    assert student.status_code == 201

    blocked_login = client.post(
        "/login",
        json={"email": "verify_me@example.com", "password": "pass1234", "role": "student"},
    )
    assert blocked_login.status_code == 403
    assert blocked_login.json["error"] == "please verify your email before login."

    verify_registered_email(client, student)
    allowed_login = client.post(
        "/login",
        json={"email": "verify_me@example.com", "password": "pass1234", "role": "student"},
    )
    assert allowed_login.status_code == 200


def test_maximum_three_admins_can_register(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    first_admin = client.post(
        "/register",
        json={
            "username": "admin_limit_1",
            "email": "admin_limit_1@example.com",
            "password": "adminpass",
            "role": "admin",
            "admin_secret": complaint_app.ADMIN_REGISTRATION_SECRET,
        },
    )
    assert first_admin.status_code == 201
    verify_registered_email(client, first_admin)

    unauthenticated_second_admin = client.post(
        "/register",
        json={
            "username": "admin_limit_2_blocked",
            "email": "admin_limit_2_blocked@example.com",
            "password": "adminpass",
            "role": "admin",
            "admin_secret": complaint_app.ADMIN_REGISTRATION_SECRET,
        },
    )
    assert unauthenticated_second_admin.status_code == 403
    assert unauthenticated_second_admin.json["error"] == "admin access required."

    login_response = client.post(
        "/login",
        json={"email": "admin_limit_1@example.com", "password": "adminpass", "role": "admin"},
    )
    assert login_response.status_code == 200

    for index in range(2, 4):
        response = client.post(
            "/register",
            json={
                "username": f"admin_limit_{index}",
                "email": f"admin_limit_{index}@example.com",
                "password": "adminpass",
                "role": "admin",
                "admin_secret": complaint_app.ADMIN_REGISTRATION_SECRET,
            },
        )
        assert response.status_code == 201
        verify_registered_email(client, response)

    response = client.post(
        "/register",
        json={
            "username": "admin_limit_4",
            "email": "admin_limit_4@example.com",
            "password": "adminpass",
            "role": "admin",
            "admin_secret": complaint_app.ADMIN_REGISTRATION_SECRET,
        },
    )
    assert response.status_code == 403
    assert response.json["error"] == "maximum 3 admin accounts can be registered."


def test_admin_logout_clears_session(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    register_response = client.post(
        "/register",
        json={"username": "admin4", "email": "admin4@example.com", "password": "adminpass", "role": "admin", "admin_secret": complaint_app.ADMIN_REGISTRATION_SECRET},
    )
    assert register_response.status_code == 201
    verify_registered_email(client, register_response)
    login_response = client.post(
        "/login",
        json={"email": "admin4@example.com", "password": "adminpass", "role": "admin"},
    )
    assert login_response.status_code == 200

    logout_response = client.post("/logout")
    assert logout_response.status_code == 200
    assert logout_response.json["message"] == "logged out."

    dashboard_response = client.get("/admin/dashboard")
    assert dashboard_response.status_code == 302
    assert "/admin/login" in dashboard_response.headers["Location"]


def test_admin_can_save_new_password_from_forgot_password(tmp_path):
    setup_test_environment(tmp_path)
    client = complaint_app.app.test_client()

    register_response = client.post(
        "/register",
        json={"username": "admin3", "email": "admin3@example.com", "password": "adminpass", "role": "admin", "admin_secret": complaint_app.ADMIN_REGISTRATION_SECRET},
    )
    assert register_response.status_code == 201
    verify_registered_email(client, register_response)

    forgot_response = client.post(
        "/forgot-password",
        json={"email": "admin3@example.com", "password": "newadminpass"},
    )
    assert forgot_response.status_code == 200
    assert forgot_response.json["message"] == "new password saved successfully."

    old_login = client.post(
        "/login",
        json={"email": "admin3@example.com", "password": "adminpass", "role": "admin"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/login",
        json={"email": "admin3@example.com", "password": "newadminpass", "role": "admin"},
    )
    assert new_login.status_code == 200

    missing_admin = client.post(
        "/forgot-password",
        json={"email": "missing@example.com", "password": "anotherpass"},
    )
    assert missing_admin.status_code == 404
