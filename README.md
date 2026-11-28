# Library Management System — CMPE341 Group 5

Web-based library management system developed for **CMPE341 – Database Design and Management**
(Atılım University, 2026–2027 Fall). Library staff manage books, physical copies, members, loans,
reservations and fines. Data is stored in **PostgreSQL 16**; the web interface is written in
**Python / Flask**.

## Live deployment

The app is deployed and reachable at **http://librarymanagementsystem.xyz** (and http://13.60.98.135).
Use the same test accounts listed below.

## Quick start (Docker)

Requirements: Docker Desktop (Windows / macOS) or Docker Engine + Compose plugin (Linux).

```bash
git clone https://github.com/mehmetylldlz/library-management-system-group-5.git
cd library-management-system-group-5
docker compose up
```

On the first start PostgreSQL runs the scripts in `db/init/` automatically:
`01_schema.sql` creates the tables, constraints and triggers, `02_data.sql` loads the sample data.

Open **http://localhost:8080** in a browser.

| Role | Username | Password | Permissions |
|------|----------|----------|-------------|
| ADMIN | `admin` | `admin123` | Everything, including **delete** operations and staff account management |
| LIBRARIAN (standard user) | `librarian` | `librarian123` | View all data; **insert / update** books, copies, members, loans, reservations, fines. Cannot delete or manage staff |

Passwords are stored as salted **scrypt** hashes (`werkzeug.security`), never in plain text.

To start again with a clean database (re-runs the init scripts):

```bash
docker compose down -v
docker compose up
```

## Configuration

Copy `.env.example` to `.env` to change the database password, the Flask `SECRET_KEY` or the
port. On the cloud server set `APP_PORT=80` so the app opens at `http://<server-ip>`.

## Project structure

```
├── docker-compose.yml        # db (postgres:16-alpine) + web (Flask/gunicorn)
├── db/
│   ├── init/01_schema.sql    # CREATE TABLE statements, constraints, triggers
│   ├── init/02_data.sql      # sample data
│   └── queries.sql           # report queries (join, group by, subquery …)
└── app/
    ├── Dockerfile
    ├── requirements.txt
    ├── app.py                # routes, authentication, authorization
    ├── db.py                 # PostgreSQL helper (psycopg2)
    ├── templates/            # Jinja2 HTML pages
    └── static/style.css
```

## Features

- Login / logout, hashed passwords, two roles (ADMIN, LIBRARIAN), CSRF protection on all forms
- Books: search, insert, update, delete (admin), manage authors (M:N) and physical copies
- Members: insert, update, delete (admin), loan history and fines per member
- Loans: issue, return, extend; the database checks copy availability, member status and loan limit
- Late returns automatically create a fine (trigger, 5 TL per day)
- Reservations: create, change status; a returned copy makes the oldest waiting reservation READY
- Fines: add, mark paid, delete (admin)
- Catalogue: authors, publishers, categories
- Staff accounts (admin only)

## Running the queries from the report

```bash
docker compose exec -T db psql -U library -d library < db/queries.sql
```

## Deployment (cloud VM)

```bash
# on an Ubuntu 22.04/24.04 VM
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER && newgrp docker
git clone https://github.com/mehmetylldlz/library-management-system-group-5.git
cd library-management-system-group-5
cp .env.example .env      # set APP_PORT=80, a strong DB_PASSWORD and SECRET_KEY
docker compose up -d --build
```

Allow inbound TCP port 80 in the cloud provider's firewall / security group, then open
`http://<server-public-ip>`.

## Team

| Name | Student ID |
|------|-----------|
| Mehmet Yıldız | 22244710050 |
| Kaan Koçdemir | 22243510113 |
| Furkan Kılıç | 22244710031 |
| Ömer Asaf Özdem | 23244710071 |
