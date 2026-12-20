# Production deployment notes

1. Provision a Linux host with Python 3.12+, PostgreSQL, Nginx, and a TLS certificate.
2. Clone the repository to `/srv/keac`, create a virtual environment, and install `requirements.txt`.
3. Install Gunicorn (`pip install gunicorn`) and configure a systemd service for `gunicorn main.wsgi:application`.
4. Copy `production.env.example` to a protected secret location, generate a fresh Django key with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`, and replace every placeholder.
5. Set domain and trusted origins, then run migrations and `collectstatic` with production settings.
6. Configure Nginx with `nginx.conf.example`, set real TLS certificate paths, and verify HTTPS and redirects.
7. Back up PostgreSQL and `/srv/keac/media` regularly. Keep uploaded documents private until the company explicitly publishes them.
8. Confirm `python manage.py check --deploy --settings=main.setting.prod` before opening traffic.

Do not use the development server in production. PostgreSQL and object/static file persistence must be configured before migrating this SQLite demo to the production host.
