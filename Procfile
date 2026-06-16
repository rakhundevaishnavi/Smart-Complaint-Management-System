[build]
builder = "heroku/buildpacks:20"

[env]
FLASK_SECRET_KEY = { value = "auto-generated-on-render" }
DATABASE_PATH = "/var/data/app.db"
UPLOAD_FOLDER = "/var/data/uploads"
EMAIL_ENABLED = "false"
SMS_ENABLED = "false"

[processes]
web = "gunicorn app:app"
