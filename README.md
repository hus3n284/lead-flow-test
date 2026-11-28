# Lead-Flow (FYMCA college project)

Finds local businesses (restaurants, cafes, salons ...), removes duplicates, scores them against an
"ideal customer profile", and lets you save them as leads with a status and follow-up notes.

Data sources: a sample CSV (works offline) and OpenStreetMap (free, needs internet).
Map data (c) OpenStreetMap contributors, ODbL licence.

## Run the backend
    python -m venv venv
    venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    copy .env.example .env         # Mac/Linux: cp .env.example .env
    # open .env and set SECRET_KEY to your own value:
    #   python -c "import secrets; print(secrets.token_hex(32))"
    uvicorn app.main:app --reload

API docs open at http://localhost:8000/docs

## Run the frontend
Open `frontend/index.html` in the browser (or use the VS Code "Live Server" extension).
In `frontend/js/api.js`:  `MOCK: true` = fake data, no server needed;  `MOCK: false` = real backend.

## Run the tests
    pytest

## Project layout
    app/providers   data sources (csv, osm) - add new ones in registry.py
    app/processing  cleaning: normalize names/phones/websites, remove duplicates
    app/scoring     scoring rules + engine (every score comes with reasons)
    app/services    business logic       app/routers   URL endpoints
    app/models      database tables      frontend/     HTML + JS pages
