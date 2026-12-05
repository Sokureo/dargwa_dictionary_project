# DarLing — Dargwa Dictionary Project

A comparative lexicographic database of Dargwa languages and dialects, built for linguists and native speakers.

**Website:** https://lingconlab.ru/dargwa_dict/

## About

DarLing contains the vocabulary of several Dargwa languages and dialects (Aqusha, Itsari, Kadar, Mehweb Muira, Qunqi and Tanti), organised into comparative series. Every entry is given in Cyrillic (based on Dargwa orthography) and in transcription, together with its Russian and English translations, grammatical information (word forms, verb case frames, noun gender classes, etc.) and its data source.

Features:

- **Word search**: by Dargwa word (Cyrillic or transcription, including gender/class variants) or by Russian/English meaning, filtered by language/dialect and part of speech.
- **Morpheme search**: by morpheme, morpheme type and gloss.
- **Related words** on each entry page: synonyms, cognates in other languages and dialects (words sharing a root), and other words containing the same morpheme.
- **Export** of search results to `.xlsx` or `.csv`.
- **Audio and images** attached to entries.
- **Bilingual interface** (Russian / English) and an on-screen keyboard for Dargwa characters.
- **Admin panel** to edit entries, import dictionaries from Excel, export lexicons per language/dialect, delete a dictionary in bulk, upload media.

## Tech stack

- **Backend:** Python 3.10, Django 5.2
- **Database:** MySQL 8.0 (via `mysqlclient`)
- **Data processing:** pandas, NumPy, openpyxl (Excel import and export)
- **Configuration:** environs / python-dotenv (`.env` file)
- **Frontend:** Django templates, CSS, JavaScript, Bootstrap 3, jQuery
- **Deployment:** Docker, Docker Compose

## Prerequisites

To run with Docker (recommended):

- [Docker](https://docs.docker.com/get-docker/) with Docker Compose v2

To run without Docker:

- Python 3.10
- MySQL 8.0
- MySQL/MariaDB client headers and a C compiler, needed to build `mysqlclient` (for example `libmariadb-dev` or `default-libmysqlclient-dev`, `pkg-config`, `build-essential` on Debian/Ubuntu)

## Configuration

Copy the example environment file and fill in the values:

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `DB_NAME` | MySQL database name |
| `DB_USER` | MySQL user |
| `DB_PASSWORD` | MySQL user password |
| `DB_ROOTPASSWORD` | MySQL root password (Docker only; used by the `mysql` container) |
| `HOST` | Database host. With Docker this is also the hostname of the MySQL container, so any name works (e.g. `mysql_host`). Without Docker, use `localhost`. |
| `URL_PREFIX` | Optional URL prefix when the site is served from a subpath (e.g. `dargwa_dict/`). Leave empty for local development. |
| `CSRF_TRUSTED_ORIGINS` | Optional comma-separated list of origins, with scheme, allowed to send POST requests (e.g. `https://lingconlab.ru`). Needed in production when HTTPS is terminated by a reverse proxy. Leave empty for local development. |
| `DEBUG` | Optional, defaults to `True` |

## Running locally

### With Docker

```bash
docker compose up --build
```

This starts two containers:

- `dargwa_mysql`: MySQL 8.0, with data stored in the `sql_data` volume
- `dargwa_dictionary`: the Django app. Once MySQL is healthy, it runs migrations, collects static files and starts the development server.

The site is available at http://localhost:12501/.

Create an admin user to access the admin panel at http://localhost:12501/admin/:

```bash
docker compose exec dargwa python3 manage.py createsuperuser
```

The `./dargwa` directory is mounted into the container, so code changes are picked up without rebuilding the image.

### Without Docker

1. Create a MySQL database and user:

   ```sql
   CREATE DATABASE dbname CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'dbuser'@'localhost' IDENTIFIED BY 'dbpassword';
   GRANT ALL PRIVILEGES ON dbname.* TO 'dbuser'@'localhost';
   ```

2. Create `.env` in the repository root as described in [Configuration](#configuration), with `HOST=localhost`.

3. Install dependencies:

   ```bash
   python3.10 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

4. Apply migrations, create an admin user and start the server:

   ```bash
   cd dargwa
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

The site is available at http://127.0.0.1:8000/.

## Logs

Django errors are written to `errors.log` in the directory the server is started from (`dargwa/`).
