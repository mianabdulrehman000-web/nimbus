# Nimbus — Cloud Storage & File Sharing Platform

Store, organize and share files with unique links and QR codes. Guests can download shared files with no account.

## Stack
Python · Django 5 · PostgreSQL (or SQLite for dev) · private local/S3-compatible file storage · `qrcode` for QR codes.

## Quick start (local)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_defaults          # Free / Pro / Business plans + 11 tutorials
python manage.py createsuperuser        # admin account
python manage.py runserver
```
Open http://127.0.0.1:8000 — register a user, upload a file, share it, and open the
share link in a private window to test the guest journey.

- Custom admin dashboard: `/manage/` (staff accounts)
- Full Django admin: `/django-admin/` — plans, limits, tutorials, links and site content are managed there.

## Configuration
Copy `.env.example` to `.env` (or set real environment variables). When `DATABASE_URL`
points to PostgreSQL, Nimbus uses it automatically; otherwise it falls back to SQLite.
Uploaded files are stored under `MEDIA_ROOT/private/...` and are **only** served through
permission-checked views — never by direct URL. For production, point Django's file
storage at an S3-compatible bucket (see the in-app Deployment Guide page).

## Features
Auth with email verification & password reset · drag-and-drop multi-file upload with
progress and cancel · nested folders · rename/move · Trash with restore · sharing links
with secure random tokens, QR codes, optional password, expiry and download limits ·
download counters · plan-based storage/file-size enforcement · dark/light mode ·
tutorials page · step-by-step free deployment guide · staff admin dashboard.
