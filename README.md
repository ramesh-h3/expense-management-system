
# ExpenseTrack — Expense Management System

A full-stack personal expense management application built with Django to manage income, expenses, budgets and financial reports.

## Features

- Secure user registration and authentication
- User-specific financial records
- Income and expense CRUD operations
- Custom income and expense categories
- Interactive financial dashboard
- Transaction filtering, sorting and pagination
- Monthly budgets and overspending alerts
- Financial reports and CSV exports
- Automated unit and integration testing
- Database query optimization
- Multiple database engine support

## Technology Stack

- Python
- Django
- HTML5, CSS3 and JavaScript
- Bootstrap
- Chart.js
- MySQL (local development)
- PostgreSQL (cloud deployment)
- SQLite (development alternative)
- Git and GitHub

## Local Installation

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies using pip install -r requirements.txt.
4. Copy .env.example to .env.
5. Generate a secret key and configure the database.
6. Run python manage.py migrate.
7. Run python manage.py runserver.

## Testing

Run python manage.py test -v 2 to execute the automated test suite.

## Deployment

The application supports deployment using Render, Gunicorn, WhiteNoise and Neon PostgreSQL.

Live Demo: Add the verified deployed URL here.

## Privacy

Environment variables, database backups and personal financial records are excluded from version control.

The public application is intended for demonstration purposes only.

## Author

Ramesh
