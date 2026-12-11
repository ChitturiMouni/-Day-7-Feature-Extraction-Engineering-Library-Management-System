# Library Management System — Feature Extraction Engineering (Level 7)

A runnable Python project that combines a lightweight SQLite library system with a reproducible synthetic-data feature-engineering experiment. It creates helper variables from dates, ratios, and components, then evaluates a regression model with R-squared.

## Features
- Add/list books and register/list members.
- Check out and return books with availability and validation checks.
- SQLite persistence; database tables are created automatically.
- Synthetic loan dataset with engineered calendar, duration, utilization, and interaction features.
- Train/test evaluation with R-squared, MAE, and RMSE.
- External configuration through `config.json` and optional environment variables.
- Unit tests for normal behavior and edge cases.

## Requirements
- Python 3.10+
- Install dependencies: `python -m pip install -r requirements.txt`

## Quick start
From the project directory:

```bash
python -m pip install -r requirements.txt
python main.py init
python main.py demo
python main.py train
python main.py stats
python -m unittest discover -s tests -v
```

`demo` inserts a few sample records and demonstrates checkout/return. Re-running it is safe: sample book/member records are inserted only when absent.

## CLI commands
```bash
python main.py init
python main.py add-book --isbn 9780000000001 --title "Example Book" --author "A. Writer" --copies 3
python main.py add-member --name "Alex Reader" --email "alex@example.com"
python main.py checkout --isbn 9780000000001 --member-id 1 --days 14
python main.py return-book --loan-id 1
python main.py list-books
python main.py list-members
python main.py stats
python main.py train
```

IDs depend on the contents of your local database. Use `list-members` and the checkout output to find IDs.

## Configuration
Settings live outside the source code in `config.json`. Environment variables override the matching values:
- `LMS_DATABASE_PATH`
- `LMS_SYNTHETIC_DATA_PATH`
- `LMS_MODEL_REPORT_PATH`
- `LMS_RANDOM_SEED`
- `LMS_SYNTHETIC_ROWS`
- `LMS_TEST_SIZE`

Copy `.env.example` as a reference. The project intentionally uses standard environment variables and does not require a dotenv package.

## Feature engineering
The synthetic dataset includes base fields such as checkout date, due date, return date, member age, book page count, and prior loans. The pipeline derives:
- `loan_days`, `due_month`, `due_weekday`, `checkout_month`, `checkout_weekday`
- `is_weekend_checkout`, `member_age_band`, `pages_per_loan_day`
- `prior_loans_per_year`, `late_days`, `is_late`
- `page_count_x_prior_loans`, `weekend_x_prior_loans`

The target is synthetic `late_days`. A decision-tree regressor is evaluated on a held-out test set. R-squared is reported rather than guaranteed: scores depend on the generated sample and should be interpreted as a demonstration, not real-world evidence. Feature engineering can improve signal when features encode useful relationships; adding arbitrary columns does not guarantee better performance.

## Project structure
```text
library_management_system/
├── config.json
├── .env.example
├── requirements.txt
├── main.py
├── lms/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── service.py
│   └── features.py
├── tests/
│   └── test_project.py
├── docs/
│   └── DESIGN_NOTES.md
├── data/                 # generated at runtime
└── reports/              # generated at runtime
```

## Design notes and limitations
See `docs/DESIGN_NOTES.md`. This is an educational starter project, not a production circulation platform. It does not include authentication, fines/payment processing, a web UI, or concurrent multi-branch inventory management. The prediction dataset is synthetic and must not be used to make decisions about real borrowers.
