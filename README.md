# File Manager

A small web file manager where each user logs in, uploads files, and can only
see, download, or delete **their own** files. Built with Flask + MySQL.

## MVP features
1. Register / login / logout with per-user isolation
2. Upload files and list them
3. Download and delete files

## Setup
1. Create a virtualenv and install deps:
   `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. Create a MySQL database and tables (see `file.sql`), then copy `.env` values
   into a local `.env` file (do not commit it).
3. `.env` must contain: `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`.

## Run
```
python seed.py     # optional: creates demo user 'demo' / 'demo123' with sample files
python app.py      # then open http://127.0.0.1:5000
```
