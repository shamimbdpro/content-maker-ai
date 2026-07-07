# Content Maker AI — Platform

FastAPI subscription app for content-maker-ai.com.

## Features

- User registration & login (JWT + cookies)
- Subscription plans: **Free**, **Starter ($9/mo)**, **Pro ($29/mo)**
- Monthly AI credits per plan
- **Stripe** checkout, billing portal, webhooks
- **Demo billing mode** for local testing without Stripe
- AI tools: Speech to Text, YouTube → Bangla, Image to Video
- System admin panel (users, subscriptions)

## Quick start

```bash
cd platform
cp .env.example .env
./start.sh
```

Open **http://localhost:8000**

## Production deploy

1. Set environment variables from `.env.example`
2. Set `FRONTEND_URL=https://content-maker-ai.com`
3. Set `DEMO_BILLING=false`
4. Configure Stripe products/prices and webhook at `/api/webhooks/stripe`
5. Run behind nginx:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login |
| GET | `/api/auth/me` | Current user + subscription |
| POST | `/api/billing/checkout` | Start subscription checkout |
| POST | `/api/billing/portal` | Stripe billing portal |
| POST | `/api/webhooks/stripe` | Stripe webhooks |
| POST | `/api/ai/transcribe` | YouTube transcription (1 credit) |
| POST | `/api/ai/youtube-translate` | YouTube → Bangla (1 credit) |
| POST | `/api/ai/image-to-video` | Image to video (3 credits) |
| GET | `/api/ai/usage` | Usage history |

## App layout

```
app/
├── api/          # Route handlers
├── core/         # config.py, database.py
├── domain/       # models, schemas, plans, roles, menu
├── security/     # auth.py, deps.py
├── services/     # Business logic
└── web/
    ├── templates/
    └── static/
```

## Adding AI features

1. Implement core logic in `packages/ai/`
2. Add a route in `app/api/ai.py` and call `consume_credit()`
3. Add a page template under `app/web/templates/`
