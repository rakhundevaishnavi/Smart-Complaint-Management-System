# Campus Complaint System

A full-stack complaint management system built with Flask and Bootstrap for students and administrators.

## Features

### Student Features
- **Registration & Login**: Secure authentication with password hashing
- **Submit Complaints**: 
  - Auto-category detection (mess, IT, maintenance, academic, facility)
  - Auto-priority detection (high/medium/low)
  - Image upload support
- **Track Status**: Real-time complaint status tracking
- **Dashboard**: View all submitted complaints and statistics

### Admin Features
- **Login & Dashboard**: Admin authentication and summary metrics
- **View All Complaints**: Centralized complaint management
- **Filter & Search**:
  - By category
  - By status (pending, in_progress, resolved)
  - By priority (high, medium, low)
- **Update Status**: Change complaint status and auto-notify users
- **Analytics**:
  - Total, pending, in_progress, and resolved counts
  - Category breakdown
  - Priority distribution

### Advanced Features
- **Email Notifications** (optional): Auto-notify users on status updates
- **SMS Notifications** (optional): Send SMS via Twilio
- **Analytics Endpoint**: `/analytics` for admin dashboard metrics
- **Image Upload**: Store complaint attachments
- **Session Management**: Secure cookie-based sessions

## Tech Stack

- **Backend**: Flask, SQLite, Python 3.11
- **Frontend**: Bootstrap 5, vanilla JavaScript
- **Authentication**: werkzeug password hashing
- **Email**: Flask-Mail (optional)
- **SMS**: Twilio (optional)
- **Testing**: pytest
- **Deployment**: Render.com, Railway

## Installation

### Local Setup

1. Clone or extract the project:
```bash
cd d:\complaint system
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Initialize database:
```bash
python app.py init-db
```

4. Run the application:
```bash
python app.py
```

5. Visit http://localhost:5000

## API Endpoints

### Authentication
- `POST /register` - Register new user
- `POST /login` - Login user
- `POST /logout` - Logout user
- `GET /me` - Get current user info

### Complaints
- `POST /complaints` - Submit new complaint (multipart/form-data)
- `GET /complaints` - List complaints (with filters)
  - Query params: `category`, `status`, `priority`
- `GET /complaints/<id>` - Get complaint details
- `PUT /complaints/<id>` - Update complaint status (admin only)
- `GET /uploads/<filename>` - Serve uploaded images

### Analytics (Admin only)
- `GET /analytics` - Get analytics summary
  - Returns: total, pending, in_progress, resolved counts
  - By category breakdown
  - By priority breakdown

## Frontend Pages

### Student Pages
- `/student/register` - Registration form
- `/student/login` - Login form
- `/student/dashboard` - Complaint list and stats
- `/student/submit` - Submit complaint form

### Admin Pages
- `/admin/dashboard` - Summary metrics and quick actions
- `/admin/complaints` - Manage all complaints with filters

## Environment Variables

### Required
- `FLASK_SECRET_KEY` - Session secret key (auto-generated on deployment)

### Optional - Email Notifications
- `EMAIL_ENABLED=true`
- `MAIL_SERVER=smtp.gmail.com`
- `MAIL_PORT=587`
- `MAIL_USE_TLS=true`
- `MAIL_USERNAME=your-email`
- `MAIL_PASSWORD=your-app-password`

### Optional - SMS Notifications
- `SMS_ENABLED=true`
- `TWILIO_ACCOUNT_SID=your-sid`
- `TWILIO_AUTH_TOKEN=your-token`
- `TWILIO_PHONE=+1234567890`

## Running Tests

```bash
pytest tests/test_app.py -q
```

Test coverage includes:
- Student registration and login
- Complaint submission with auto-categorization
- Complaint tracking
- Admin complaint viewing
- Admin status updates

## Database Schema

### users table
- `id` - Primary key
- `username` - Unique username
- `email` - Unique email
- `password_hash` - Hashed password
- `role` - "student" or "admin"

### complaints table
- `id` - Primary key
- `user_id` - Foreign key to users
- `title` - Complaint title
- `description` - Complaint details
- `status` - "pending", "in_progress", "resolved"
- `category` - Auto-detected category
- `priority` - Auto-detected priority
- `image_path` - Optional image filename
- `created_at` - ISO timestamp

## Category Detection

Keywords mapped to categories:
- **Mess Department**: food, mess
- **IT Department**: wifi, internet, network, connection, speed
- **Maintenance**: electricity, fan, power, light, socket
- **Academic**: course, subject, timetable, exam, schedule
- **Facility**: facility, classroom, library, laboratory, canteen
- **General**: default/fallback

## Priority Detection

- **High**: Contains "urgent" or "immediately"
- **Medium**: Related to mess, IT, or maintenance departments
- **Low**: Default priority

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for Render.com and Railway deployment instructions.

### Quick Deploy to Render

1. Push to GitHub
2. Connect repository to Render
3. Select Python 3.11 runtime
4. Set environment variables
5. Deploy

### Quick Deploy to Railway

1. Push to GitHub
2. Create new Railway project
3. Connect GitHub account
4. Railway reads `railway.toml` automatically
5. Set secrets in Railway dashboard
6. Deploy

## File Structure

```
d:\complaint system/
├── app.py                 # Main Flask application
├── schema.sql            # Database schema
├── requirements.txt      # Python dependencies
├── Procfile             # Heroku/Render process file
├── render.yaml          # Render configuration
├── railway.toml         # Railway configuration
├── DEPLOYMENT.md        # Deployment guide
├── templates/           # HTML templates
│   ├── base.html
│   ├── student_register.html
│   ├── student_login.html
│   ├── student_dashboard.html
│   ├── student_submit.html
│   ├── admin_dashboard.html
│   └── admin_manage.html
├── static/              # Static assets
│   ├── css/style.css
│   ├── js/student.js
│   └── js/admin.js
├── uploads/             # User-uploaded images (auto-created)
└── tests/
    └── test_app.py      # Test suite
```

## Security Features

- Password hashing with werkzeug
- SQL injection protection via parameterized queries
- CSRF protection via session tokens
- HttpOnly and Secure cookies
- Role-based access control (RBAC)
- Email validation

## Future Enhancements

- Email notification templates
- SMS notification templates
- Complaint assignment to departments
- User profiles and avatars
- Comment/update threads on complaints
- File attachments (documents)
- Export to CSV/PDF
- Real-time notifications with WebSockets
- Mobile app
- Chatbot for complaint routing

## License

MIT License
