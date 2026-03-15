# HiCAIN LMS

> **HiCAIN LMS** — Open-source MOOC platform for AI/HPC education  
> A sub-project of [HiCAIN](https://hicain.io) (High-performance Computing, AI and Networking)

---

## Overview

HiCAIN LMS is a full-stack, open-source learning management system designed for delivering courses on:

- GPU computing (CUDA, ROCm)
- High-speed networking (InfiniBand, RDMA/RoCE, OFED, Open MPI)
- HPC infrastructure (DOCA, UCX, Slurm)

**Architecture:**

| Layer | Technology |
|---|---|
| Backend API | FastAPI · SQLAlchemy async · PostgreSQL · Redis |
| Frontend | React 18 · TypeScript · Vite · Tailwind CSS |
| Auth | JWT (access + refresh) · Email verification |
| Certificates | PDF generation (WeasyPrint) |
| Deployment | Docker Compose · Azure-ready |

---

## Quick Start (Docker)

```bash
# Start all services (postgres + redis + backend + frontend)
docker compose up --build
```

- **Frontend:** [http://localhost:5173](http://localhost:5173)
- **API docs:** [http://localhost:8001/docs](http://localhost:8001/docs)

---

## Repository Layout

```
hicain-lms/
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI app, CORS, lifespan
│   │   ├── core/
│   │   │   ├── config.py       # Pydantic settings (env: LMS_*)
│   │   │   ├── database.py     # Async SQLAlchemy engine + session
│   │   │   ├── models.py       # ORM models: User, Course, Lesson, Quiz, …
│   │   │   └── schemas.py      # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── auth.py         # JWT, bcrypt, FastAPI deps
│   │   │   ├── email.py        # Email verification service
│   │   │   └── certificate.py  # PDF certificate generation
│   │   ├── routes/
│   │   │   ├── auth.py         # /auth/* (register, verify, login, refresh, me)
│   │   │   ├── courses.py      # /courses/* (catalog, CRUD, modules, lessons, enroll)
│   │   │   ├── quizzes.py      # /quiz/* (create, get, submit + auto-grade)
│   │   │   └── progress.py     # /progress/* (tracking, certificates)
│   │   └── utils/
│   │       └── logger.py
│   ├── alembic/                # Database migrations
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/client.ts       # Axios client with JWT auto-refresh
│   │   ├── store/authStore.ts  # Zustand auth state
│   │   ├── components/
│   │   │   ├── layout/Layout.tsx
│   │   │   └── quiz/QuizPanel.tsx
│   │   └── pages/
│   │       ├── auth/           # Login, Register, VerifyEmail
│   │       ├── learn/          # Catalog, CourseDetail, LessonViewer, Dashboard, Certificates
│   │       └── instructor/     # InstructorDashboard, CourseEditor
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── vite.config.ts
└── docker-compose.yml
```

---

## Backend Development

```bash
cd backend

# Install dependencies
pip install -e ".[dev]"

# Apply migrations
alembic upgrade head

# Run dev server
uvicorn app.main:app --reload --port 8001
```

### Environment Variables

All settings use `LMS_` prefix:

| Variable | Default | Description |
|---|---|---|
| `LMS_DATABASE_URL` | `sqlite+aiosqlite:///./lms.db` | DB connection string |
| `LMS_REDIS_URL` | `redis://localhost:6379/0` | Redis URL |
| `LMS_SECRET_KEY` | *(required)* | JWT signing key |
| `LMS_ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |
| `LMS_REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Refresh token TTL |
| `LMS_EMAIL_FROM` | `noreply@hicain.io` | Sender address |
| `LMS_SMTP_HOST` | `localhost` | SMTP host |
| `LMS_DEBUG` | `false` | Dev mode (emails logged to console) |

---

## Frontend Development

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run type-check # TypeScript check
npm run build      # Production build
```

---

## Features

- 🔐 **Auth** — Registration with email verification, JWT access/refresh tokens
- 📚 **Courses** — Instructor-created courses with modules, lessons (video/article/lab)
- 🎯 **Quizzes** — MCQ, multi-select, true/false, short-answer with auto-grading
- 📈 **Progress** — Per-lesson completion tracking, course progress percentage
- 🏆 **Certificates** — PDF certificate generation on course completion
- 🎓 **Instructor Tools** — Course editor, enrollment stats
- 🌐 **Open Source** — Apache 2.0, contributions welcome

---

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) (coming soon) or the main [HiCAIN contributing guide](https://github.com/hicain).

**Code style:**  
- Backend: Ruff (line-length 120) · Pyright basic · Python 3.11+  
- Frontend: ESLint · Prettier · TypeScript strict

---

## License

Apache 2.0 — © HiCAIN Contributors
