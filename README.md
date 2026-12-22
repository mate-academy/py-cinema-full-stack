# Cinema Fullstack

A Cinema Shop application with a Django REST API backend and Vue 2 frontend.

## Connected services

- **Backend:** Django REST Framework and PostgreSQL, available at `http://127.0.0.1:8080`
- **Frontend:** Vue/Vite, available at `http://127.0.0.1:5173`
- **API documentation:** `http://127.0.0.1:8080/api/doc/swagger/`

The frontend reads its API address from `VITE_API_URL`. Django permits requests
from the Vite development server through CORS. Protected cinema endpoints require
a JWT access token, so the application starts on the sign-in page.

## Run locally

### 1. Start the backend and database

Docker Desktop must be running. Create a local environment file from the example:

```bash
cp .env.sample .env
```

For Docker Compose, use these values in `.env`:

```env
POSTGRES_HOST=db
POSTGRES_DB=cinema
POSTGRES_USER=cinema_user
POSTGRES_PASSWORD=cinema_password
```

Then build and start the services:

```bash
docker compose up --build
```

The backend waits for PostgreSQL and applies migrations automatically.

### 2. Start the frontend

Node.js 18+ is required. In a separate terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173` in your browser.

## Verify the application

```bash
# Backend tests
docker compose exec app python manage.py test

# Frontend production build
cd frontend
npm run build
```

Both commands should finish successfully. To stop the backend and database, run:

```bash
docker compose down
```

## Authentication and API use

Create an account on the frontend sign-up page, then sign in. The frontend stores
the JWT access token and sends it when it requests protected resources such as
movies, actors, genres, cinema halls, sessions, and orders. You can inspect each
request in your browser's Developer Tools → Network tab.
