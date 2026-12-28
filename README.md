# URL Shortener

A URL shortener built with FastAPI and PostgreSQL. It converts long URLs into short links and redirects users to their original destinations.

## Features

- Validate submitted URLs.
- Generate unique six-character short codes.
- Store URL mappings in PostgreSQL.
- Redirect short URLs to their original destinations.
- Handle invalid URLs and unknown short codes.

## Tech Stack

- **Backend:** Python, FastAPI
- **Database:** PostgreSQL (Neon)
- **Database Driver:** Psycopg
- **Validation:** Pydantic
- **Server:** Uvicorn
- **Testing:** unittest, FastAPI TestClient

## Project Structure

```text
url-shortener/
├── app/
│   ├── static/
│   ├── templates/
│   ├── database.py
│   ├── main.py
│   ├── shortener.py
│   └── validators.py
├── tests/
│   └── test_main.py
├── .gitignore
├── .python-version
├── requirements.txt
└── README.md
```

## Setup

Clone the repository:

```bash
git clone https://github.com/jayanthjinka/url-shortener.git
cd url-shortener
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file in the project root:

```env
DATABASE_URL=your_postgresql_connection_string
BASE_URL=http://127.0.0.1:8000
TEST_DATABASE_URL=your_test_database_connection_string
```

- `DATABASE_URL`: PostgreSQL connection string used by the application.
- `BASE_URL`: Base address used when generating short URLs.
- `TEST_DATABASE_URL`: Separate PostgreSQL connection string used by tests.

Keep `.env` out of version control.

## Run Locally

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

API documentation is available at:

`http://127.0.0.1:8000/docs`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Serves the application interface. |
| POST | `/shorten` | Validates a URL and returns a short URL. |
| GET | `/{short_code}` | Redirects to the original URL. |

### Shorten URL

**Request:**

```json
{
  "url": "https://example.com"
}
```

**Response:**

```json
{
  "short_code": "aB12xY",
  "short_url": "http://127.0.0.1:8000/aB12xY"
}
```

## Database Schema

**Table:** `url_mappings`

| Column | Type | Constraint |
|---|---|---|
| id | BIGINT | Primary key, identity |
| short_code | TEXT | NOT NULL, UNIQUE |
| original_url | TEXT | NOT NULL |

## Testing

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

Tests use the database configured through `TEST_DATABASE_URL`. Keep it separate from the production database.

## Live Application

https://url-shortener-4fm3.onrender.com
