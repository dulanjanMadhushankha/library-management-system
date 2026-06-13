# Library Management System

A Flask + PostgreSQL library management web app.

## Setup

1. Clone this repo
2. Create a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and fill in your values:
   ```
   cp .env.example .env
   ```
5. Run the app:
   ```
   flask run
   ```

## Environment Variables

See `.env.example` for required variables.

| Variable | Description |
|---|---|
| `SECRET_KEY` | Long random string for session signing |
| `DATABASE_URL` | PostgreSQL connection string |

## Default Admin

Run `flask init-db` to create a default admin account (`admin` / `admin123`).  
**Change this password immediately after first login.**
