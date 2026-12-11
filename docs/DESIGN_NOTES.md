# Design Notes

## Architecture
The project uses a small service layer over SQLite. `Database` owns connections and schema creation; `LibraryService` enforces business rules; `main.py` provides a command-line interface. Feature engineering and model evaluation are isolated in `lms/features.py`.

## Data model
- **books**: unique ISBN, title, author, total copies, available copies.
- **members**: unique email and member name.
- **loans**: book/member foreign keys, checkout/due/return dates, and active/returned state.

A checkout decrements available inventory in the same SQLite transaction that creates a loan. Returning an active loan records the return date and restores one copy. Repeated returns are rejected.

## Feature engineering choices
Date components (month and weekday) encode calendar effects. Ratios (`pages_per_loan_day`, `prior_loans_per_year`) normalize counts by exposure. Interaction terms (`page_count_x_prior_loans`, `weekend_x_prior_loans`) allow combined effects. `member_age_band` converts a continuous value into a coarse category. `late_days` is the regression target and `is_late` is a helper indicator.

The dataset is deliberately synthetic and its outcome is generated from known patterns plus noise. The held-out R-squared is a reproducible demonstration, not a promise of a particular score. In a real deployment, use consented, appropriate operational data, avoid sensitive or unfair proxies, prevent target leakage, and validate across time.

## Configuration
`config.json` contains defaults. Environment variables prefixed with `LMS_` override file values. Numeric settings are parsed and validated at startup.

## Reliability and edge cases
Inputs are validated before writes. Database uniqueness and foreign-key constraints provide a second validation layer. The service rejects duplicate ISBN/email, invalid email, non-positive copy counts or loan durations, unknown books/members/loans, unavailable stock, and duplicate returns.

## Known limitations / next steps
This is a learning project, not a production-ready circulation system. Add authentication/authorization, audit logging, backups, migrations, pagination, a web interface, concurrency/load tests, and a privacy review before real-world use. The ML experiment should be redesigned around a clearly defined operational prediction moment to avoid leakage: for example, features available at checkout should predict future lateness, without using `return_date`, `late_days`, or `is_late` as input features.
