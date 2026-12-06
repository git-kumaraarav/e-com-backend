# E-commerce Backend

Django REST Framework API for an e-commerce application. It provides
authentication, product discovery, shopping cart and wishlist operations,
checkout and order history, and supporting content such as banners and an
Instagram feed.

## Features

- Custom user accounts, email verification, JWT authentication, and OAuth
- Product catalog, search, size variants, and newly launched products
- User cart, wishlist, addresses, checkout, payment verification, and order
  history
- Carousel and event-sale banners
- Cached Instagram feed backed by Instagram Graph API
- Django admin and Celery tasks for background work

## Stack

- Python 3.12 or newer
- Django 6.1 and Django REST Framework
- PostgreSQL for the default database
- Redis for Django cache and Celery broker/backend
- Celery for background tasks

## Project layout

| Path | Responsibility |
| --- | --- |
| `core/` | Django settings, URL routing, response renderer, and Celery setup |
| `users/` | Custom user model, authentication, profile, and address endpoints |
| `store/` | Catalog, cart, wishlist, orders, checkout, and store content |
| `extras/` | Instagram feed model, API, and sync service |
| `deploy/ubuntu.sh` | Ubuntu deployment setup for Gunicorn, Nginx, and Redis |

## Local development

From the repository root, create a virtual environment and install the
dependencies:

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

Create a local `.env` file in the project root. Django loads it when settings
are initialized. Update its PostgreSQL password to match your local database,
and keep real credentials out of source control. To load a different
environment file, set `DJANGO_ENV_FILE` before starting Django. The main local
settings are:

```dotenv
DJANGO_SECRET_KEY=django-insecure-local-development-only
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
POSTGRES_DB=myproject_db
POSTGRES_USER=myproject_user
POSTGRES_PASSWORD=change-me
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
REDIS_CACHE_URL=redis://127.0.0.1:6379/1
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0
```

Create the PostgreSQL database and user configured above, and ensure Redis is
running at `127.0.0.1:6379` (or change the URLs). The settings also define a
SQLite database alias, but PostgreSQL is the default. Apply migrations, run the
system check, and start Django:

```bash
./.venv/bin/python manage.py migrate
./.venv/bin/python manage.py check
./.venv/bin/python manage.py runserver
```

The local API is then available at `http://127.0.0.1:8000/api/`, and Django
admin is at `http://127.0.0.1:8000/admin/`.

### Optional integrations

Set credentials only for integrations enabled in your environment. The
corresponding `.env` variable names are:

| Variables | Used for |
| --- | --- |
| `GOOGLE_CLIENT_ID` | Google OAuth |
| `GITHUB_CLIENT_ID` | GitHub OAuth |
| `FACEBOOK_CLIENT_ID` | Facebook OAuth |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | Razorpay payments |
| `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME` | Brevo email integration |
| `INSTAGRAM_SECRET`, `INSTAGRAM_ID`, `INSTAGRAM_GRAPH_API_VERSION` | Instagram feed synchronization |
| `ORACLE_CUSTOMER_ACCESS_KEY`, `ORACLE_CUSTOMER_SECRET_KEY` | Oracle object storage when `DJANGO_DEBUG=False` |

`INSTAGRAM_GRAPH_API_VERSION` defaults to `v27.0`. `DJANGO_STATIC_ROOT` and
`DJANGO_MEDIA_ROOT` can optionally override the static and media directories;
`DJANGO_ENV_FILE` selects an alternate environment file. Sync up to 12 Instagram
items with `./.venv/bin/python manage.py sync_instagram_posts`; pass `--limit N`
to change the limit. Do not commit `.env` files, API keys, or production
secrets.

Oracle object storage is enabled only when `DJANGO_DEBUG=False`; with debug
enabled, Django uses local file storage. To verify which backend the current
environment selected, run:

```bash
./.venv/bin/python manage.py shell -c "from django.conf import settings; from django.core.files.storage import default_storage; print('DEBUG:', settings.DEBUG); print('Storage backend:', default_storage.__class__.__module__ + '.' + default_storage.__class__.__name__)"
```

For Oracle storage, the backend should be
`storages.backends.s3.S3Storage` and `DEBUG` should be `False`. This check
identifies the selected backend; it does not verify that the Oracle credentials
are valid or that the bucket permits uploads.

## API overview

API routes use the `/api/` prefix. Main route groups include:

- Authentication: `/api/auth/`
- Products, search, banners, size variants, and newly launched items
- User cart, wishlist, addresses, checkout, and order history under `/api/u/`
- Public read-only Instagram feed: `/api/instagram-feed/`

JWT authentication uses the `Authorization: Bearer <access-token>` header.
Most endpoints require authentication by default; endpoints that are public
declare their own permissions. Successful and error responses use the common
envelope:

```json
{
  "status": true,
  "status_code": 200,
  "timestamp": "Fri, 27 Nov 2026 07:40:00 GMT",
  "data": {}
}
```

The response `data` contains the endpoint-specific result; errors use `status:
false` and an `error` field. Concrete request examples are maintained in the
E-Commerce API collection in Postman.

## Tests

Run the Django test suite with:

```bash
./.venv/bin/python manage.py test
```

## Deployment

`deploy/ubuntu.sh` provisions an Ubuntu host with Redis, Gunicorn, Nginx, and
systemd services. From the repository root, run it with a non-root deployment
user and a public domain:

```bash
sudo DEPLOY_USER=<linux-user> DEPLOY_DOMAIN=<domain> bash deploy/ubuntu.sh
```

The script creates `.env.production` if needed and runs Django checks,
migrations, and `collectstatic`. Review the generated environment file and add
the required integration credentials. The script configures HTTP; configure
HTTPS and review Django's production security settings before exposing the
service publicly.
