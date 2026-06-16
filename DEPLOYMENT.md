# Deployment Guide

## Render.com

1. Push repository to GitHub
2. Visit [Render Dashboard](https://dashboard.render.com)
3. Click "New +" and select "Web Service"
4. Connect GitHub repo
5. Choose runtime: Python 3.11
6. Use the `render.yaml` for infrastructure configuration
7. Set environment variables:
   - `FLASK_SECRET_KEY`: Generate strong secret key
   - `EMAIL_ENABLED`: Set to "true" if using email
   - `MAIL_SERVER`, `MAIL_USERNAME`, `MAIL_PASSWORD`: Email config
   - `SMS_ENABLED`: Set to "true" if using SMS
   - `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE`: SMS config
8. Deploy

## Railway

1. Push repository to GitHub
2. Visit [Railway Dashboard](https://railway.app)
3. Click "New Project" and select "Deploy from GitHub"
4. Connect GitHub account and select repository
5. Railway automatically reads `railway.toml`
6. Configure environment variables in Railway dashboard
7. Database: Railway automatically provisions based on config
8. Deploy

## Environment Variables

### Required
- `FLASK_SECRET_KEY`: Strong secret key for session management

### Optional (Email)
- `EMAIL_ENABLED=true`
- `MAIL_SERVER=smtp.gmail.com`
- `MAIL_PORT=587`
- `MAIL_USE_TLS=true`
- `MAIL_USERNAME=your-email@gmail.com`
- `MAIL_PASSWORD=your-app-password`
- `MAIL_DEFAULT_SENDER=noreply@complaints.local`

### Optional (SMS via Twilio)
- `SMS_ENABLED=true`
- `TWILIO_ACCOUNT_SID=your-account-sid`
- `TWILIO_AUTH_TOKEN=your-auth-token`
- `TWILIO_PHONE=+1234567890`

## Local Testing

```bash
pip install -r requirements.txt
python app.py init-db
python app.py
```

Visit http://localhost:5000

## Deployment Commands

### Render
```bash
render build && render deploy
```

### Railway
```bash
railway up
```
