# API Reference

## Base URL
`http://localhost:5000` (local)

## Authentication

### Register
```
POST /register
Content-Type: application/json

{
  "username": "student1",
  "email": "student@example.com",
  "password": "password123",
  "role": "student" or "admin"
}

Response 201:
{
  "message": "registration successful."
}
```

### Login
```
POST /login
Content-Type: application/json

{
  "email": "student@example.com",
  "password": "password123"
}

Response 200:
{
  "message": "login successful.",
  "user": {
    "id": 1,
    "username": "student1",
    "email": "student@example.com",
    "role": "student"
  }
}
```

### Logout
```
POST /logout

Response 200:
{
  "message": "logged out."
}
```

### Get Current User
```
GET /me

Response 200:
{
  "user": {
    "id": 1,
    "username": "student1",
    "email": "student@example.com",
    "role": "student"
  }
}
```

## Complaints

### Submit Complaint
```
POST /complaints
Content-Type: multipart/form-data

Form fields:
- title: string (required)
- description: string (required)
- image: file (optional, png/jpg/jpeg/gif)

Response 201:
{
  "message": "complaint created.",
  "complaint_id": 1,
  "category": "it department",
  "priority": "high",
  "image_url": "/uploads/filename.png"
}
```

### List Complaints
```
GET /complaints?category=it department&status=pending&priority=high

Query parameters (optional):
- category: string (mess department, it department, maintenance, academic, facility, general)
- status: string (pending, in_progress, resolved)
- priority: string (high, medium, low)

Response 200:
{
  "complaints": [
    {
      "id": 1,
      "user_id": 1,
      "title": "WiFi down",
      "description": "Internet not working",
      "status": "pending",
      "category": "it department",
      "priority": "high",
      "image_path": "filename.png",
      "image_url": "/uploads/filename.png",
      "created_at": "2026-04-29T10:30:00"
    }
  ]
}
```

### Get Complaint Details
```
GET /complaints/<complaint_id>

Response 200:
{
  "complaint": {
    "id": 1,
    "user_id": 1,
    "title": "WiFi down",
    "description": "Internet not working",
    "status": "pending",
    "category": "it department",
    "priority": "high",
    "image_path": "filename.png",
    "image_url": "/uploads/filename.png",
    "created_at": "2026-04-29T10:30:00"
  }
}
```

### Update Complaint Status (Admin only)
```
PUT /complaints/<complaint_id>
Content-Type: application/json

{
  "status": "in_progress" or "resolved" or "pending"
}

Response 200:
{
  "message": "complaint status updated.",
  "complaint_id": 1
}
```

### Serve Uploaded Image
```
GET /uploads/<filename>

Response 200: Image file
```

## Analytics (Admin only)

### Get Analytics Summary
```
GET /analytics

Response 200:
{
  "summary": {
    "total_complaints": 42,
    "pending_complaints": 15,
    "in_progress_complaints": 12,
    "resolved_complaints": 15
  },
  "by_category": {
    "it department": 10,
    "mess department": 8,
    "maintenance": 12,
    "academic": 5,
    "facility": 4,
    "general": 3
  },
  "by_priority": {
    "high": 8,
    "medium": 20,
    "low": 14
  }
}
```

## Error Responses

### 400 Bad Request
```json
{
  "error": "title and description are required."
}
```

### 401 Unauthorized
```json
{
  "error": "authentication required."
}
```

### 403 Forbidden
```json
{
  "error": "admin access required."
}
```

### 404 Not Found
```json
{
  "error": "complaint not found."
}
```

## Status Codes

- `200` - OK
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `500` - Internal Server Error

## Example cURL Commands

### Register
```bash
curl -X POST http://localhost:5000/register \
  -H "Content-Type: application/json" \
  -d '{"username":"student1","email":"s@example.com","password":"pass1234","role":"student"}'
```

### Login
```bash
curl -X POST http://localhost:5000/login \
  -H "Content-Type: application/json" \
  -d '{"email":"s@example.com","password":"pass1234"}' \
  -c cookies.txt
```

### Submit Complaint
```bash
curl -X POST http://localhost:5000/complaints \
  -F "title=WiFi Down" \
  -F "description=Internet not working immediately" \
  -F "image=@screenshot.png" \
  -b cookies.txt
```

### List Complaints
```bash
curl http://localhost:5000/complaints \
  -b cookies.txt
```

### Get Analytics
```bash
curl http://localhost:5000/analytics \
  -b cookies.txt
```

### Update Status
```bash
curl -X PUT http://localhost:5000/complaints/1 \
  -H "Content-Type: application/json" \
  -d '{"status":"in_progress"}' \
  -b cookies.txt
```
