# پروژه راه اندازی سایت شرکت KEAC

در این پروژه راه اندازی سایت که با استفاده از بکند جنگو و تمپلت فرانت از اچ تی ام و سی ااس اس هست

## Installation

برای نصب فایل کافی هست که پروژه را کلون کنید و مراحل نصب به این صورت است 

```bash
git clone https://github.com/hoseinsamadi/keac.git
python -m venv .venv
python -m pip install -r requirements.txt
python3 manage.py runserver
```

## Django secret key

The Django secret key is read from `DJANGO_SECRET_KEY`. Keep it in the ignored
`.env` file for local development, or configure it as an environment variable
on the production host. Never commit `.env`.

To configure a local checkout, copy `.env.example` to `.env` and replace the
placeholder with a newly generated random key before starting Django.

## Production and application servers

Production uses `main.setting.prod`, with `DEBUG` disabled. Configure
`DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS` on the host. Set
`DJANGO_CSRF_TRUSTED_ORIGINS` to full HTTPS origins only when requests come
through additional trusted domains. Database connection values can be supplied
through `DJANGO_DB_ENGINE`, `DJANGO_DB_NAME`, `DJANGO_DB_USER`,
`DJANGO_DB_PASSWORD`, `DJANGO_DB_HOST`, and `DJANGO_DB_PORT`.

The WSGI entry point is `main.wsgi.application` and the ASGI entry point is
`main.asgi.application`. Both select the production settings by default. If TLS
terminates at a reverse proxy, set `DJANGO_TRUST_X_FORWARDED_PROTO=1` only when
the trusted proxy overwrites the `X-Forwarded-Proto` header. Set
`DJANGO_SECURE_SSL_REDIRECT=0` only when HTTPS redirection is handled safely
before requests reach Django.


