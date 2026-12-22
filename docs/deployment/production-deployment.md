# Production Deployment

Target: a Linux VPS or container platform running Docker Compose behind
TLS-terminating nginx (or a managed load balancer).

## 1. Server preparation

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-plugin git
sudo usermod -aG docker deploy
```

Clone the release tag, create `/opt/mediflow/.env` from `.env.example`, and set:

```dotenv
ENVIRONMENT=production
SECRET_KEY=<64 random characters from a secret manager>
POSTGRES_PASSWORD=<strong unique password>
COOKIE_SECURE=true
CORS_ORIGINS=https://hms.example.com
APP_PORT=8080
```

Never commit `.env`. Back up the database and storage volume before upgrades.

## 2. TLS and reverse proxy

Terminate TLS at the host nginx or a load balancer and proxy to the compose
nginx on port 8080. Example host snippet:

```nginx
server {
    listen 443 ssl http2;
    server_name hms.example.com;
    ssl_certificate     /etc/letsencrypt/live/hms.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/hms.example.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        client_max_body_size 12m;
    }
}
```

## 3. Build and start

```bash
cd /opt/mediflow
docker compose pull            # if using published images
docker compose up --build -d
docker compose run --rm backend alembic upgrade head
```

Do **not** run the demo seed in production. Create the first organization and
platform administrator through a reviewed, one-off admin command or by
registering an organization and promoting the intended platform admin via a
controlled database change recorded in the change log.

## 4. Health checks

```bash
curl -fsS https://hms.example.com/health
docker compose ps
docker compose logs --tail=100 backend
```

## 5. Releases and rollback

1. Tag the release, run CI, and build versioned images.
2. Take a PostgreSQL dump and a copy of the storage volume.
3. Deploy the new images; run migrations.
4. Health-check and smoke test login, patient search and one read-only report.
5. If unhealthy: stop the new stack, restore the previous image tag. If a
   migration is not backward compatible, restore the database dump taken in
   step 2 (the documented rollback path).

```bash
docker compose exec -T postgres pg_dump -U mediflow mediflow > backup-$(date +%F).sql
docker compose down
git checkout <previous-tag> && docker compose up --build -d
```

## 6. Operations checklist

- Automated nightly PostgreSQL backups with restore drills.
- Volume backup for documents.
- Log aggregation and uptime monitoring of `/health`.
- Rotate secrets via the secret manager; never hardcode credentials.
- Subscribe to dependency security alerts; run the Security CI weekly.
- Review audit logs for platform-admin actions.
- Configure SMTP/SMS providers before enabling patient notifications.
- Scale Celery workers separately from the API.
