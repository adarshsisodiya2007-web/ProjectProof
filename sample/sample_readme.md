# CampusBite

CampusBite is a web app that helps college students pre-order meals from campus canteens between classes so they can skip peak-hour queues. Students browse daily menus, reserve a pickup slot, and track order status in real time.

## Features

- Daily menu browsing filtered by canteen and dietary tag
- Time-slot pre-ordering with automatic slot capacity limits
- Order status board for canteen staff (`Queued`, `Preparing`, `Ready`)
- Simple order history view for students

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic
- **Database:** PostgreSQL
- **Frontend:** React, Tailwind CSS, Vite
- **Tooling:** Docker Compose, pytest

## Setup Instructions

1. Clone the repository:
   ```bash
   git clone https://github.com/student-example/campusbite.git
   cd campusbite
   ```
2. Copy `.env.example` to `.env` and fill in your local PostgreSQL connection string.
3. Start the database and backend:
   ```bash
   docker compose up -d db
   python -m venv .venv
   pip install -r requirements.txt
   ```
4. Install frontend packages:
   ```bash
   cd frontend
   npm install
   ```

## Usage

Run the API server and frontend dev server in two terminals:

```bash
uvicorn backend.main:app --reload
```

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser, pick a canteen, add items to your cart, and choose a 15-minute pickup slot. You can also inspect the interactive API docs at `http://localhost:8000/docs`.

## Testing

```bash
pytest
```
