# Deploying to AWS

You have three reasonable AWS paths for a small internal Wagtail site. They differ mostly in price and how much infrastructure you have to babysit.

## Quick recommendation

For a team site with light-to-moderate traffic, **Lightsail Containers** is the simplest and cheapest. Move to **Elastic Beanstalk** or **App Runner** later if you need autoscaling.

| Option | Monthly cost (rough) | Effort | Best for |
| --- | --- | --- | --- |
| **Lightsail Containers** | $7–$40 | Lowest | Internal team site, predictable load |
| **App Runner** | $25–$80 | Low | Small site that may need to scale |
| **Elastic Beanstalk** | $30–$100+ | Medium | More configuration knobs, full VPC control |
| **ECS / Fargate** | $40+ | High | Custom networking, multi-service setups |

Whichever you pick, the supporting pieces are the same:

- **RDS Postgres (db.t4g.micro)** — the database. ~$15/mo.
- **S3 bucket** — where uploaded PDFs, images, and videos live. Pennies per GB.
- **(Optional) CloudFront** — CDN in front of S3 for faster downloads. Pennies per GB.
- **Route 53** — DNS, if you want a custom domain like `resources.lsc.example`.
- **AWS Certificate Manager** — free TLS certificate for HTTPS.

---

## Architecture diagram

```
   ┌────────────┐    HTTPS    ┌────────────────────────┐
   │  Browser   │────────────▶│  Lightsail / App Runner│  ← runs the Wagtail Docker image
   └────────────┘             │   (Django + gunicorn)   │
                              └─────┬───────────────┬───┘
                                    │               │
                          DB queries│               │ presigned S3 URLs
                                    ▼               ▼
                            ┌──────────────┐   ┌──────────┐
                            │  RDS Postgres │   │  S3 bucket│
                            └──────────────┘   └──────────┘
```

---

## Production environment variables

The `lsc_resources/settings/production.py` file expects these to be set:

```bash
DJANGO_SECRET_KEY=...                  # long random string, generate one
DJANGO_ALLOWED_HOSTS=resources.lsc.example
WAGTAILADMIN_BASE_URL=https://resources.lsc.example

DB_NAME=lsc_resources
DB_USER=lsc
DB_PASSWORD=...
DB_HOST=lsc-resources.xyz.us-east-1.rds.amazonaws.com
DB_PORT=5432

AWS_STORAGE_BUCKET_NAME=lsc-resources-media
AWS_S3_REGION_NAME=us-east-1
AWS_ACCESS_KEY_ID=...                  # use IAM role instead if possible
AWS_SECRET_ACCESS_KEY=...
```

To generate `DJANGO_SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

---

## A minimal Dockerfile (works for Lightsail, App Runner, or ECS)

Save this as `Dockerfile` in the project root:

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=lsc_resources.settings.production

WORKDIR /app

# System packages needed by Pillow and psycopg
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev libjpeg-dev zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["gunicorn", "lsc_resources.wsgi:application", \
     "--bind", "0.0.0.0:8000", "--workers", "3"]
```

Run migrations against your RDS database once, before launching:

```bash
docker run --rm --env-file .env <your-image> python manage.py migrate
docker run --rm --env-file .env <your-image> python manage.py bootstrap_site
docker run --rm -it --env-file .env <your-image> python manage.py createsuperuser
```

---

## Lightsail Containers (recommended path)

1. **Create the database**: AWS Console → RDS → Create database → PostgreSQL → Free tier or `db.t4g.micro`. Note the endpoint, username, and password.
2. **Create the S3 bucket**: AWS Console → S3 → Create bucket (e.g. `lsc-resources-media`). Block all public access. Create an IAM user with `AmazonS3FullAccess` scoped to that bucket only and save the access keys.
3. **Build and push the Docker image**: `docker build -t lsc-resources . && docker tag ... && docker push ...` to ECR, or just push the image directly to Lightsail with `aws lightsail push-container-image`.
4. **Create the Lightsail container service** (Console → Lightsail → Containers → Create), pick the cheapest plan, attach the image, and set all the env vars listed above.
5. **Point your domain** at the Lightsail public endpoint via Route 53.
6. **Run migrations + bootstrap** with `aws lightsail open-instance-public-ports` or, easier, by setting `RUN_MIGRATIONS_ON_BOOT=1` and adding `python manage.py migrate && python manage.py bootstrap_site &&` before `gunicorn` in the Dockerfile.

## Elastic Beanstalk

If you want a more "managed Django" feel without containers, EB Python platform works fine: `eb init`, `eb create`, set env vars in the console. You'll still create the RDS and S3 pieces by hand.

## App Runner

App Runner is similar to Lightsail Containers but autoscaling-by-default, billed per request. Good if traffic is spiky.

---

## Hardening checklist before sharing internally

- [ ] Set `DJANGO_DEBUG=False` in the production environment (it already is, in `production.py`).
- [ ] Use a real, randomly generated `DJANGO_SECRET_KEY`.
- [ ] Restrict the S3 bucket policy so only the Wagtail IAM user can read/write.
- [ ] Use signed URLs for media (`AWS_QUERYSTRING_AUTH = True` — already on).
- [ ] Put the site behind your VPN or restrict by IP if it must stay strictly internal.
- [ ] Set up daily RDS automated backups (it's a single checkbox on the RDS console).
- [ ] Set up a CloudWatch alarm on container CPU and on RDS free storage.
- [ ] Configure email so password resets work — easiest is Amazon SES with `EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"`.

---

## Cost ballpark for a 20-person team

- Lightsail container (Nano $7 or Micro $10) — **$7–$10**
- RDS db.t4g.micro Postgres — **$15**
- S3 storage (50 GB of media) — **$1**
- Route 53 hosted zone — **$0.50**
- CloudFront (optional) — **$1–$5**

≈ **$25–$35/month**, plus any Bedrock/SES usage if you wire those in later.
