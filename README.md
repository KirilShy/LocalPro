# LocalPro

A marketplace where people find local service providers and book a time. Django REST API, React client, PostgreSQL, and Terraform for AWS.

I built it to be read. My client work is private, so this is the project that shows how I model data, handle concurrency, test and deploy. There is a short write-up at [kiril.pl/work/localpro](https://kiril.pl/work/localpro/).

## What to look at first

**Two people can't book the same slot.** [`bookings/services.py`](backend/bookings/services.py) locks the slot's row with `select_for_update()`, checks it and marks it taken in one transaction. [A test](backend/bookings/tests/test_booking_concurrency.py) runs two bookings at once in separate threads against a real PostgreSQL and expects exactly one to succeed.

**A provider can't be in two places.** [An exclusion constraint](backend/providers/models.py) makes PostgreSQL refuse overlapping slots for one provider, across all their services. A check in Python would let two simultaneous requests both pass.

**Public to read, private to change.** Anyone can browse without an account. Only providers can publish, and only their own profile, services and slots. The [permission classes](backend/providers/permissions.py) and serializers enforce this in the API, and the tests try to get around it.

## How it fits together

```mermaid
erDiagram
    User ||--o| ProviderProfile : "has, if a provider"
    ProviderProfile ||--o{ Service : offers
    Service ||--o{ Availability : "has slots"
    Availability ||--o| Booking : "taken by"
    User ||--o{ Booking : makes
    Booking ||--o| Review : "gets, once it has ended"
```

| Part | Built with |
|---|---|
| API | Django 5.2, Django REST Framework, JWT with rotating refresh tokens |
| Web app | React 19, TypeScript, Vite |
| Database | PostgreSQL 16 |
| Infrastructure | Terraform: VPC, load balancer, ECS Fargate, RDS |
| CI | Tests on PostgreSQL, missing-migration check, web app build, Docker build, Terraform validation |

## Run it

You need Python 3.12, Node.js 22 and Docker (for PostgreSQL).

```bash
git clone https://github.com/KirilShy/LocalPro.git && cd LocalPro
cp .env.example .env
docker compose up -d db

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r backend/requirements/local.txt
cd backend
python manage.py migrate
python manage.py seed_demo        # demo providers, slots and accounts
python manage.py runserver        # API docs: http://localhost:8000/api/docs/
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev                       # http://localhost:5173
```

Run the tests from `backend/` with `python manage.py test`.

## Deploying to AWS

[`infra/`](infra/) describes the backend on AWS, with a step-by-step guide and a cost estimate. It is sized for a demo: public subnets without a NAT gateway and a single-zone `db.t4g.micro`. That saves most of the monthly cost, and gives up private networking for the containers and failover for the database.

The load balancer serves plain HTTP. A certificate and an HTTPS listener are needed before real users.

## Not built

- Provider screens in the web app. Providers publish through the API for now.
- Payments, cancellations and notifications.
- Hosting for the web app.

## Author

[Kiril Shynkarenko](https://kiril.pl), software engineer and founder of [Cyfroład](https://xn--cyfroad-rjb.pl/en).
