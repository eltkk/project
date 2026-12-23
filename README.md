# Django Shop

A Django shop application with product management, orders, authentication, REST API, and caching.

## Requirements

- Docker and Docker Compose
- Poetry 2.5.3 to generate or update the dependency lock file

## Configuration

Create a local `.env` file from `.env.template`.

Set `DJANGO_SECRET_KEY` to a new random value. For example, generate one on the deployment server with:

```bash
openssl rand -hex 32
```

Set `DJANGO_ALLOWED_HOSTS` to the server's IP address or domain name. The placeholder hosts are intended for local use only. Keep the actual `.env` file private.

The repository uses Poetry non-package mode. The Docker image installs dependencies directly into its Python environment with `POETRY_VIRTUALENVS_CREATE=false`.

## Start the application

After the dependency lock file has been generated and `.env` configured:

```bash
docker compose up -d --build
docker compose ps
```

The container runs migrations and collects static files before starting Gunicorn on port 8000. SQLite and uploaded product images are persisted in named volumes.

Open `http://localhost:8000/shop/` for a local deployment. The container publishes only to the loopback interface; use a reverse proxy (for example Nginx) to expose the site on a public server. Do not expose the container's port directly.

Create an administrator account interactively:

```bash
docker compose exec app python manage.py createsuperuser
```

Tests:

```bash
docker compose run --rm app python manage.py test
```

`DJANGO_DEBUG=1` is used for the educational deployment. Use only synthetic data. For a real public service, disable debug mode and configure a production static file server and HTTPS.
