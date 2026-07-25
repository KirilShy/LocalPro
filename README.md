# LocalPro

A two-sided marketplace connecting local service providers (coaches, tutors, 
repair technicians, etc.) with clients who search for and book them.

Built as a portfolio project to demonstrate backend architecture, API design, 
and cloud deployment practices — not just CRUD.

## Status

🚧 **In active development.** This is a work-in-progress capstone project. 
Current focus: core data model, authentication, and permission architecture.

## Architecture

LocalPro is a two-sided marketplace, not a simple multi-tenant SaaS. Provider 
profiles and services are meant to be **publicly readable** (anyone can search 
and browse, even unauthenticated), while only the owning provider can create 
or modify their own listings. This mixed public-read / scoped-write permission 
model is more representative of real marketplace platforms than a simple 
"isolate by organization" pattern.

Both halves are now built: public read (`GET /api/providers/profiles/`) plus
owner-scoped writes — a user can only create a `ProviderProfile` if their
account has `role='provider'`, can only ever have one, and can only update
their own profile or the services under it.

**Core entities:**
- `User` — custom user model with a `client` / `provider` role
- `ProviderProfile` — public business profile, one-to-one with a provider user
- `Service` — a bookable offering belonging to a provider
- `Availability` — a bookable time slot for a provider's service
- `Booking` — links a client to an availability slot; created through a
  concurrency-safe service (`select_for_update()`) so two clients can't
  double-book the same slot
- `Review` — client feedback tied to a completed booking (one per booking); a
  booking counts as "completed" once its slot's `end_time` has passed, since
  there's no separate booking-status lifecycle yet. Creating a review
  recomputes and stores the provider's `avg_rating`.

## Tech stack

**Backend**
- Django + Django REST Framework
- PostgreSQL
- JWT authentication (SimpleJWT), with rotating refresh tokens
- Celery + Redis for async tasks (booking reminders, notifications)

**Frontend**
- React + TypeScript (Vite)

**Infrastructure**
- Docker + docker-compose for local development
- AWS backend deploy via Terraform (`infra/`): ALB + ECS Fargate + RDS,
  cost-minimized (public subnets, no NAT Gateway, single-AZ `db.t4g.micro`).
  Frontend hosting (S3 + CloudFront) not built yet — see Roadmap.
- GitHub Actions for CI/CD

**Testing**
- pytest-django + factory_boy (backend)
- Jest + React Testing Library (frontend)
- Playwright for end-to-end coverage of the core search → book → confirm flow

**Docs**
- drf-spectacular (OpenAPI/Swagger)

## Local development

```bash
git clone https://github.com/KirilShy/LocalPro.git
cd LocalPro
python -m venv venv
source venv/bin/activate       # venv\Scripts\activate on Windows
pip install -r backend/requirements/local.txt

cp .env.example .env           # then fill in SECRET_KEY and DB_* values
docker compose up -d db redis  # starts Postgres + Redis (backend is also
                                # dockerized, but --reload workflows are
                                # smoother running Django from the venv below)

python backend/manage.py migrate
python backend/manage.py runserver

cd frontend
npm install
npm run dev                    # http://localhost:5173
```

If Docker isn't available, Postgres 16 and Redis installed directly (e.g. 
`brew install postgresql@16 redis`) work fine too — just match the 
`DB_*` values in `.env` to whatever's running locally.

Running `manage.py` from the repo root (`python backend/manage.py ...`) works
fine for `migrate`/`runserver`, but **not** for `test` — Django's test
discovery resolves relative to the current working directory, so run that one
from inside `backend/` (`cd backend && python manage.py test`), or it will
silently report `Ran 0 tests` instead of actually running the suite.

## Roadmap

- [x] Custom User model with role-based access
- [x] Provider profile and service models (schema only — see write endpoints below)
- [x] JWT authentication
- [x] Registration flow
- [x] Postgres + Redis via docker-compose for local development
- [x] Backend containerized (production Dockerfile, included in docker-compose)
- [x] Concurrency-safe booking creation (`select_for_update()`), covered by a threaded test
- [x] Provider list endpoint (public read: `GET /api/providers/profiles/`)
- [x] React frontend scaffolded (Vite + TS), talking to the API over JWT
- [x] Booking creation returns serialized data (`BookingSerializer`) instead of a
      raw model instance
- [x] Availability endpoints — public list, filterable by service (`GET
      /api/providers/availability/?service=<id>`)
- [x] My-bookings endpoint (`GET /api/bookings/mine/`)
- [x] Frontend: routed app (react-router) with the full search → book → confirm
      flow — browse providers, view a provider's services and open slots, book a
      slot, register/log in, review bookings
- [x] Provider-owner write endpoints (create/update `ProviderProfile` and `Service`, 
      scoped to the owning user, gated on `role='provider'`)
- [x] Real test coverage — `factory_boy` factories for `User`/`ProviderProfile`/
      `Service`/`Availability`, plus tests for registration, login, the provider-owner
      permission matrix, and booking creation/listing (29 tests total)
- [x] CI/CD pipeline (GitHub Actions) — backend tests against a real Postgres
      service container, frontend lint + type-check + build, and a check that
      the production Dockerfile still builds; runs on every push/PR to `main`
- [x] Review system (`GET/POST /api/reviews/`, filterable by `?provider=<id>`) —
      one review per booking, gated on the client owning the booking and its
      slot having passed; provider `avg_rating` recomputed on each new review
- [x] Review system frontend — leave a review from "My bookings" once a
      slot's time has passed, and browse a provider's reviews on their detail page
- [x] AWS deployment via Terraform (`infra/`) — VPC, ALB, ECS Fargate, RDS,
      ECR, IAM/SSM for secrets. Deliberately cost-minimized: public subnets
      instead of a NAT Gateway, single-AZ `db.t4g.micro`. Also fixed two
      settings that were hardcoded and would've broken a real deploy:
      `DEBUG` was always `True`, and `ALLOWED_HOSTS` was always empty
      (would reject every request once the app has a real hostname)
- [ ] Frontend hosting (S3 + CloudFront) — Terraform only covers the
      backend so far
- [ ] AI-powered semantic provider search

## Author

Built by [Kiril](https://kiril.pl) — Backend Developer & IT Administrator, 
AWS Certified AI Practitioner.