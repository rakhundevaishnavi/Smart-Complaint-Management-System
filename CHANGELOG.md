# Changelog

## Advanced Improvements (v2.0)

### Analytics
✅ Added `/analytics` endpoint (admin only)
- Total complaints count
- Pending complaints count  
- In-progress complaints count
- Resolved complaints count
- Breakdown by category
- Breakdown by priority
- Admin dashboard now pulls analytics via `/analytics` endpoint

### Email Notifications (Optional)
✅ Integrated Flask-Mail for email notifications
- Environment variable: `EMAIL_ENABLED`
- Auto-notify users when complaint status is updated
- Configurable via:
  - `MAIL_SERVER`
  - `MAIL_PORT`
  - `MAIL_USE_TLS`
  - `MAIL_USERNAME`
  - `MAIL_PASSWORD`
  - `MAIL_DEFAULT_SENDER`

### SMS Notifications (Optional)
✅ Integrated Twilio for SMS notifications
- Environment variable: `SMS_ENABLED`
- Send SMS when complaint status updates (future enhancement)
- Configurable via:
  - `TWILIO_ACCOUNT_SID`
  - `TWILIO_AUTH_TOKEN`
  - `TWILIO_PHONE`

### Deployment Support
✅ Added Render.com configuration
- `render.yaml` - Infrastructure as Code
- Auto-deploys on push to GitHub
- Built-in PostgreSQL option

✅ Added Railway deployment support
- `railway.toml` - Railway configuration
- Environment variable management
- Automatic build and deploy

✅ Added Heroku-compatible Procfile
- `Procfile` for gunicorn web server

### Configuration & Documentation
✅ Environment variables
- `.env.example` - Template for all configurable options
- Dynamic database path support
- Dynamic upload folder support
- Secret key generation on deployment

✅ Deployment documentation
- `DEPLOYMENT.md` - Step-by-step guides for Render and Railway
- Environment variable setup instructions
- Local testing instructions

✅ API documentation
- `API_REFERENCE.md` - Complete endpoint reference
- cURL examples for all endpoints
- Request/response formats
- Error codes and messages

✅ Updated README
- Complete feature overview
- Tech stack details
- Installation instructions
- File structure
- Security features
- Future enhancement ideas

### Configuration Files
✅ `.gitignore` - Exclude sensitive files and virtual environments

## Previous Features (v1.0)

### Core Authentication
- Student registration and login
- Admin authentication
- Session-based security
- Password hashing with werkzeug

### Student Dashboard
- Submit complaints with title, description, and optional image
- Auto-category detection
- Auto-priority detection
- View all submitted complaints
- Track complaint status
- Dashboard statistics

### Admin Dashboard
- View all complaints
- Filter by category, status, and priority
- Update complaint status (pending → in_progress → resolved)
- Analytics summary

### Frontend
- Bootstrap 5 UI
- Responsive design
- Interactive forms
- Status badges
- Flash messages
- Navbar navigation

### Backend
- Flask web framework
- SQLite database
- RESTful API endpoints
- Role-based access control
- File upload handling
- Image serving

### Testing
- pytest test suite
- Student registration and login tests
- Complaint submission tests
- Complaint tracking tests
- Admin complaint management tests
- Admin status update tests

## Requirements Updates

```
Flask>=2.3.0
pytest>=8.0.0
Flask-Mail>=0.9.1          # NEW - Email notifications
twilio>=8.0.0              # NEW - SMS notifications
gunicorn>=21.0.0           # (implicit) - Production server
```

## Database Schema

### users table
- id, username, email, password_hash, role

### complaints table
- id, user_id, title, description, status, category, priority, image_path, created_at

## New Endpoints

- `GET /analytics` - Admin analytics dashboard data
- (Email/SMS hooks available via `send_email_notification()` and `send_sms_notification()`)

## Configuration

### Required Environment Variables
- `FLASK_SECRET_KEY` - Auto-generated on deployment platforms

### Optional Environment Variables
- `DATABASE_PATH` - Custom database location
- `UPLOAD_FOLDER` - Custom upload folder
- `EMAIL_ENABLED` - Enable email notifications
- `MAIL_*` - Email configuration
- `SMS_ENABLED` - Enable SMS notifications
- `TWILIO_*` - Twilio configuration

## Files Added/Modified

### New Files
- `render.yaml` - Render.com infrastructure config
- `railway.toml` - Railway.app config
- `Procfile` - Heroku/Render process definition
- `DEPLOYMENT.md` - Deployment guide
- `API_REFERENCE.md` - API documentation
- `.env.example` - Environment variable template
- `.gitignore` - Git ignore rules

### Modified Files
- `app.py` - Added analytics endpoint, email/SMS support
- `requirements.txt` - Added Flask-Mail and Twilio
- `README.md` - Updated with comprehensive documentation
- `static/js/admin.js` - Updated to use `/analytics` endpoint

### Existing Files
- `schema.sql` - No changes needed
- `templates/` - No changes
- `static/css/` - No changes
- `static/js/student.js` - No changes
- `tests/test_app.py` - Tests still pass

## Deployment Ready

✅ Local testing: `python app.py`
✅ Production build: `gunicorn app:app`
✅ Database setup: `python app.py init-db`
✅ Tests: `pytest tests/test_app.py -q`
✅ Deployment: Render.com or Railway.app ready

## Next Steps

1. Set up GitHub repository
2. Add sensitive credentials to deployment platform
3. Deploy to Render or Railway
4. Monitor logs and metrics
5. (Optional) Configure email/SMS providers
