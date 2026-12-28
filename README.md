# URL Shortener

A simple URL shortener built with Python and FastAPI. It takes a long URL, creates a shorter link, and redirects users to the original URL when they open it.

## Features

- Shortens valid URLs.
- Generates unique six-character short codes.
- Stores URL mappings in SQLite.
- Redirects users to the original URL.
- Handles invalid URLs and unknown short links.
- Provides a simple web interface.
- Supports a configurable base URL.

## Technology Stack

- Python
- FastAPI
- SQLite
- HTML
- CSS
- JavaScript
- unittest

## Project Structure

```text
url-shortener/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── validators.py
│   ├── shortener.py
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── style.css
│       └── script.js
├── tests/
│   └── test_main.py
├── .gitignore
└── requirements.txt
```

## Requirements

- Python 3.14.4
- pip

## Installation and Setup

Clone the repository:

```bash
git clone https://github.com/jayanthjinka/url-shortener.git
cd url-shortener
```

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Install the required packages:

```bash
pip install -r requirements.txt
```

## Environment Configuration

The application uses `BASE_URL` when creating short links.

By default, it uses:

```text
http://127.0.0.1:8000
```

To use a different base URL, set the environment variable before starting the application:

```bash
export BASE_URL="https://your-domain.com"
```

## Running the Application

Start the development server:

```bash
uvicorn app.main:app --reload
```

Open the application in your browser:

```text
http://127.0.0.1:8000
```

The API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Opens the home page. |
| POST | `/shorten` | Creates a short URL. |
| GET | `/{short_code}` | Redirects to the original URL. |

### Shorten a URL

Send a POST request to `/shorten` with a URL in JSON format:

```json
{
  "url": "https://example.com"
}
```

The application returns the short code and generated short URL:

```json
{
  "short_code": "abc123",
  "short_url": "http://127.0.0.1:8000/abc123"
}
```

### Open a Short URL

Open the generated short URL in a browser. The application looks up the corresponding original URL and redirects you to it.

## Running Tests

Run the automated test suite:

```bash
python -m unittest discover -s tests -v
```

The tests cover URL validation, short-code collisions, database operations, API responses, and the complete shortening and redirect flow.

## Database Structure

The application uses SQLite and creates a database file named `urls.db` in the project root.

The `url_mappings` table contains:

| Column | Type | Description |
|---|---|---|
| id | INTEGER | Primary key |
| short_code | TEXT | Unique short code |
| original_url | TEXT | Original URL |

The database table is created automatically when the application starts.

## Future Improvements

- User accounts
- Custom short URLs
- Click tracking and analytics
- QR code generation
- Link expiration