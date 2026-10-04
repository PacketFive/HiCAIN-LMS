# Running PacketFive LMS

PacketFive LMS is a full-stack MOOC platform - a **FastAPI + PostgreSQL + Redis**
backend and a **React 18 + TypeScript + Vite** frontend.

The examples below assume a checkout at `/opt/repo/PacketFive-LMS`.
Use your actual checkout path if it differs.

---

## HiCAIN service port assignments

All HiCAIN services run on distinct ports with no conflicts:

| Service | Host port | URL |
|---|---|---|
| SuperCompat | 8000 | http://localhost:8000 |
| HiCAIN Website | 8080 | http://localhost:8080 |
| **PacketFive LMS Backend** | **8001** | http://localhost:8001 |
| **PacketFive LMS Frontend** | **3000** | http://localhost:3000 |

### Run all services together (single host)

```bash
cd /opt/repo
docker compose up --build
```

A root `docker-compose.yml` at `/opt/repo/` starts every service together.
Or run just the LMS stack:

```bash
cd /opt/repo/PacketFive-LMS
docker compose up --build
```

---

## Architecture overview

```
┌─────────────────────────────────────────────┐
│              Browser                         │
│   React SPA  (port 5173 dev / 3000 docker)  │
└────────────────────┬────────────────────────┘
                     │ /api/v1/*  (JSON REST)
┌────────────────────▼────────────────────────┐
│         FastAPI Backend  (port 8001)         │
│   JWT auth · SQLAlchemy async · Alembic      │
└──────────┬──────────────────────┬───────────┘
           │                      │
    ┌──────▼──────┐        ┌──────▼──────┐
    │  PostgreSQL  │        │    Redis    │
    │   (port 5432)│        │  (port 6379)│
    └─────────────┘        └─────────────┘
```

---

## Prerequisites

| Requirement | Min version | Notes |
|---|---|---|
| Python | 3.11+ | 3.12 recommended |
| Poetry | 2.x | or pip + venv |
| Node.js | 18+ | for the frontend |
| npm | 9+ | bundled with Node |
| PostgreSQL | 14+ | or SQLite for quick dev (see below) |
| Redis | 7+ | optional in dev |
| Docker + Compose | 24+ | easiest path for full stack |

---

## Option A — Docker Compose (recommended)

This is the easiest way to run the complete stack.

```bash
cd /opt/repo/PacketFive-LMS

# Build and start: postgres + redis + backend + frontend
docker compose up --build
```

Services started:

| Service | Host port | URL |
|---|---|---|
| Frontend (nginx) | 3000 | http://localhost:3000 |
| Backend API | 8001 | http://localhost:8001 |
| Backend API docs | 8001 | http://localhost:8001/docs |
| PostgreSQL | internal | — |
| Redis | internal | — |

### Create the first admin user

```bash
docker compose exec backend python scripts/seed_admin.py \
  --username admin --email admin@hicain.io --password admin123
```

### View email verification codes (dev mode)

```bash
docker compose logs -f backend
# Look for:
# [email] Verification code for you@example.com: 582934
```

### Stop

```bash
docker compose down          # keep data volumes
docker compose down -v       # wipe postgres + redis data
```

---

## Option B — Local development (split terminals)

Running backend and frontend separately gives faster hot-reload.

### Backend

#### 1. Install dependencies

```bash
cd /opt/repo/PacketFive-LMS/backend
pip install -e ".[dev]"
```

#### 2. Configure

Create `backend/.env`:

```dotenv
# Minimal dev config — uses SQLite, no real email
LMS_DATABASE_URL=sqlite+aiosqlite:///./lms.db
LMS_SECRET_KEY=dev-secret-change-in-prod
LMS_EMAIL_DEV_MODE=true
LMS_DEBUG=true
```

> For PostgreSQL: `LMS_DATABASE_URL=postgresql+asyncpg://lms:lmspass@localhost:5432/hicain_lms`

#### 3. Run database migrations

```bash
# SQLite (auto-creates tables on startup — no migration needed for dev)
# For PostgreSQL, run Alembic:
alembic upgrade head
```

#### 4. Start the backend

```bash
uvicorn app.main:app --reload --port 8001
```

API docs: **http://localhost:8001/docs**

#### 5. Seed the admin user

```bash
python scripts/seed_admin.py --username admin --email admin@hicain.io --password admin123
```

---

### Frontend

#### 1. Install dependencies

```bash
cd /opt/repo/PacketFive-LMS/frontend
npm install
```

#### 2. Start dev server

```bash
npm run dev
# → http://localhost:5173
```

The Vite dev server proxies `/api` to `http://localhost:8001` automatically.

#### 3. Production build (optional)

```bash
npm run build        # outputs to dist/
npm run preview      # preview the production build locally
```

---

## Backend environment variables reference

All variables use the `LMS_` prefix.

| Variable | Default | Description |
|---|---|---|
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8001` | HTTP port |
| `LOG_LEVEL` | `info` | Log verbosity |
| `DEBUG` | `false` | Enable debug mode |
| `DATABASE_URL` | `postgresql+asyncpg://…` | DB connection string |
| `REDIS_URL` | `redis://localhost:6379/1` | Redis connection string |
| `SECRET_KEY` | *(must set)* | JWT signing key |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Refresh token TTL |
| `EMAIL_DEV_MODE` | `true` | Log verification codes to console |
| `SMTP_HOST` | *(empty)* | SMTP server (required if dev mode = false) |
| `SMTP_PORT` | `587` | SMTP port |
| `SMTP_TLS` | `true` | STARTTLS |
| `SMTP_USER` | *(empty)* | SMTP login |
| `SMTP_PASSWORD` | *(empty)* | SMTP password / app-password |
| `EMAIL_FROM` | `noreply@hicain.io` | Sender address |
| `FRONTEND_URL` | `http://localhost:5173` | CORS allowed origin |
| `UPLOAD_DIR` | `/uploads` | File upload directory |

Generate a secret key:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## Testing as a regular user (learner)

1. Open **http://localhost:5173/register** (or port 3000 with Docker)
2. Fill in username, email, full name, password — submit
3. Watch backend console for the verification code:
   ```
   [email] Verification code for you@example.com: 582934
   ```
4. Go to `/verify-email`, enter email + code
5. Log in at `/login`

You can now:
- Browse course catalog at `/learn`
- Enroll in a course (click the course → Enroll button)
- Open a lesson, watch/read, mark complete
- Take a quiz at the end of a lesson
- View your progress on the course detail page
- Download your certificate at `/certificates` (issued on course completion)
- See your earned certificates on `/dashboard`

---

## Testing as an Instructor

1. Log in as the admin user
2. Use the Admin UI to promote a user to `instructor` role (see below)
   — or self-promote via:
   ```bash
   # Admin API (with admin JWT token)
   curl -X PATCH http://localhost:8001/api/v1/admin/users/<user-id> \
     -H "Authorization: Bearer <admin-token>" \
     -H "Content-Type: application/json" \
     -d '{"role": "instructor"}'
   ```
3. Log in as that instructor
4. The navbar shows a **Teach** link → `/instructor`
5. Click **+ New Course** to create a course
6. Course editor allows setting title, subtitle, description, level, tags

---

## Testing as an Admin

### Via the React UI

1. Log in with the seeded admin credentials (`admin` / `admin123`)
2. The navbar shows an orange **⚙ Admin** link → `/admin`
3. Admin dashboard has three tabs:

   | Tab | What you can do |
   |---|---|
   | **Overview** | Stats: total users, courses, enrollments |
   | **Users** | Search users; change role (learner/instructor/admin) via dropdown; toggle email-verified; toggle active; delete |
   | **Courses** | List all courses (drafts + published); one-click publish/unpublish; delete |

### Via the REST API (FastAPI /docs)

Open **http://localhost:8001/docs** — all admin endpoints are in the **admin** section.

**Get an admin JWT token first:**

```bash
TOKEN=$(curl -s -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
```

**Useful admin API calls:**

```bash
# Platform stats
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8001/api/v1/admin/stats | python -m json.tool

# List all users
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8001/api/v1/admin/users | python -m json.tool

# Promote a user to instructor
curl -X PATCH http://localhost:8001/api/v1/admin/users/<user-id> \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role": "instructor"}'

# Verify a user's email manually
curl -X PATCH http://localhost:8001/api/v1/admin/users/<user-id> \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email_verified": true}'

# Deactivate a user
curl -X PATCH http://localhost:8001/api/v1/admin/users/<user-id> \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"is_active": false}'

# Delete a user
curl -X DELETE http://localhost:8001/api/v1/admin/users/<user-id> \
  -H "Authorization: Bearer $TOKEN"

# List all courses (including unpublished drafts)
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8001/api/v1/admin/courses | python -m json.tool

# Publish a course
curl -X PATCH http://localhost:8001/api/v1/admin/courses/<course-id> \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"is_published": true}'
```

---

## Frontend type-checking and linting

```bash
cd /opt/repo/PacketFive-LMS/frontend
npm run type-check   # tsc --noEmit
npm run lint         # ESLint
npm run build        # full production build (catches errors)
```

## Backend linting

```bash
cd /opt/repo/PacketFive-LMS/backend
ruff check .
ruff format --check .
pyright app/
```
