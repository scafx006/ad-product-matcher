# Ad Product Matcher

A small FastAPI + PostgreSQL service. Give it the landing page behind a competitor's ad: it finds the product image on the page, compares it with our product catalog, and creates a match proposal that a team member approves or rejects.

Built with Claude Code, following the rules in [`CLAUDE.md`](CLAUDE.md).

## How it works

1. **Catalog**: `POST /products` stores a product and a perceptual hash (dHash) of its image.
2. **Match**: `POST /match` with a `landing_page_url`:
   - fetches the page and picks the product image (`og:image`, then `twitter:image`, then the first `<img>`)
   - hashes that image and compares it to every catalog hash
   - if the best score is at or above the threshold (0.85), it saves a **pending** proposal
3. **Review**: `POST /proposals/{id}/approve` or `/reject` with a `reviewer`. A proposal can only be reviewed once.

A perceptual hash survives resizing and recompression, which is what happens when a competitor reuses your product photo.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/products` | Add a catalog product (`sku`, `title`, `image_url`) |
| GET | `/products` | List the catalog |
| POST | `/match` | Match a competitor landing page (`landing_page_url`) |
| GET | `/proposals?status_filter=pending` | List proposals |
| POST | `/proposals/{id}/approve` | Approve (`reviewer`) |
| POST | `/proposals/{id}/reject` | Reject (`reviewer`) |

Interactive docs at `/docs` when running.

## Run locally

```bash
docker compose up -d db
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && export $(cat .env)
uvicorn app.main:app --reload
```

## Tests

```bash
pytest
```

Runs against SQLite by default. CI (GitHub Actions) runs the same suite against PostgreSQL 16. Network calls are replaced with fakes in tests, so the suite is fast and deterministic.

## Project layout

```
app/
  matcher.py   image hashing and scoring, no framework imports
  scraper.py   fetch page, find product image
  models.py    SQLAlchemy models (Product, MatchProposal)
  schemas.py   Pydantic request/response models
  main.py      FastAPI routes
tests/         unit tests for matcher and scraper, API tests end to end
```

## Next steps

- Use a vision model (Claude or OpenAI) as a second check on borderline scores (0.75 to 0.85).
- Render JavaScript-heavy landing pages with Playwright.
- Alembic migrations instead of `create_all`.
