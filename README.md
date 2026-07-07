# Content Maker AI

**Domain:** [content-maker-ai.com](https://content-maker-ai.com)

Subscription SaaS for content creators — YouTube transcription, Bangla translation, image-to-video, and admin billing.

## Architecture

```
content-maker-ai/
├── packages/ai/          # Shared AI pipeline (pip install -e .)
└── platform/             # FastAPI SaaS application
    ├── app/
    │   ├── api/          # HTTP routes (auth, billing, AI, pages, admin)
    │   ├── core/         # Config, database
    │   ├── domain/       # Models, schemas, plans, roles, menu
    │   ├── security/     # Auth, dependencies
    │   ├── services/     # Stripe, subscriptions, AI orchestration
    │   └── web/          # Templates + static assets
    ├── data/             # Runtime uploads & generated media (gitignored)
    ├── run.py
    └── start.sh
```

## Quick start

```bash
cd platform
cp .env.example .env   # configure MySQL, Stripe, etc.
./start.sh
```

Open **http://localhost:8000**

Default super admin (created on first run): `super_admin@gmail.com` / `super_admin@gmail.com`

## Development

```bash
cd platform
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e ..        # installs packages/ai
python run.py
```

See [platform/README.md](platform/README.md) for API endpoints, Stripe setup, and deployment.
