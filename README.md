# Coderr Backend

REST API for the Coderr freelance marketplace frontend, built with Django and Django REST Framework.
Businesses publish offers with three pricing tiers, customers order them, leave reviews, and the frontend reads public platform statistics.

## Requirements

- Developed and tested with Python 3.14.2
- Dependencies pinned in `requirements.txt`

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py runserver
```

The API is served at `http://127.0.0.1:8000/api/`.

### Environment variables

Configuration is read from a local `.env` file in the project root. `core/settings.py` loads it with `python-dotenv`, so you never have to type the variables into the shell.

1. Copy the template: `copy .env.template .env`
2. Generate a secret key (the command is also in the template) and paste it into `.env`.
3. Keep `DJANGO_DEBUG=1` locally. Use `0` in production.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | development key | Secret key used for signing. Set your own value in `.env`. |
| `DJANGO_DEBUG` | `1` | Debug mode. Enabled only when the value is exactly `1`. |

Values already set in the shell take precedence over `.env`. `.env` is git-ignored and must not be committed. With debug mode on, unhandled errors return Django's HTML debug page instead of JSON.

## Project structure

| App | Responsibility |
| --- | --- |
| `auth_app` | Login and registration; returns the API token |
| `profile_app` | User profiles, business and customer lists, role permissions |
| `offers_app` | Offers and their basic, standard and premium tiers |
| `orders_app` | Orders placed by customers and order counts |
| `reviews_app` | Customer reviews of business users |
| `base_info_app` | Public platform statistics |
| `core` | Settings, root URL configuration, shared helpers |

## Authentication

Protected endpoints expect the header `Authorization: Token <token>`.
Login and registration return the token together with `user_id` and `username`.

## Rate limiting

Login is limited to 5 requests per minute and registration to 10 requests per hour, per client IP.
Exceeding a limit returns HTTP 429. Limits are set in `DEFAULT_THROTTLE_RATES` in `core/settings.py`.
Counters use Django's default cache, which is per process; use a shared cache (e.g. Redis) in production with several workers.

## Endpoints

| Method | Path | Access | Notes |
| --- | --- | --- | --- |
| POST | `/api/login/` | Public | Returns `token`, `user_id`, `username`. 400 on wrong credentials. |
| POST | `/api/registration/` | Public | Fields: `username`, `email`, `password`, `repeated_password`, `type` (`business` or `customer`). Returns 201. |
| GET, PATCH | `/api/profile/<user_id>/` | Authenticated; PATCH by the owner | Flat profile. PATCH also updates `username`, `first_name`, `last_name`, `email`. |
| GET | `/api/profiles/business/` | Authenticated | Plain array of business profiles. |
| GET | `/api/profiles/customer/` | Authenticated | Plain array of customer profiles. |
| GET, POST | `/api/offers/` | Authenticated; POST by business users | Paginated list (6 per page). POST takes `title`, `description`, `details` with exactly one `basic`, `standard` and `premium` entry. |
| GET, PATCH, DELETE | `/api/offers/<id>/` | Authenticated; changes by the owner | PATCH takes the same `details` structure. DELETE returns 204. |
| GET | `/api/offerdetails/<id>/` | Authenticated | One pricing tier. |
| GET, POST | `/api/orders/` | Authenticated; POST by customers | POST takes `offer_detail_id`. The order copies the tier's title, revisions, delivery time, price and features. |
| PATCH | `/api/orders/<id>/` | Business user of the order | Body `{"status": "in_progress" \| "completed" \| "cancelled"}`. |
| GET | `/api/order-count/<business_user_id>/` | Authenticated | `{"order_count": n}` for in-progress orders. 404 if the user does not exist. |
| GET | `/api/completed-order-count/<business_user_id>/` | Authenticated | `{"completed_order_count": n}`. |
| GET, POST | `/api/reviews/` | Authenticated; POST by customers | Filters: `business_user_id`, `reviewer_id`. Ordering: `updated_at`, `rating` (prefix `-` for descending). |
| GET, PATCH, DELETE | `/api/reviews/<id>/` | Authenticated; changes by the reviewer | PATCH changes `rating` and `description`. DELETE returns 204. |
| GET | `/api/base-info/` | Public | `offer_count`, `review_count`, `business_profile_count`, `average_rating`. |

### Offer list parameters

- `creator_id`: only offers from this business user.
- `search`: matches title or description.
- `max_delivery_time`: lowest tier delivery time at most this many days.
- `ordering`: `updated_at`, `-updated_at`, `min_price`, `-min_price`.
- `page`: page number. Empty parameter values are ignored.

### Business rules

- A revision value of `-1` means unlimited revisions; `0` is allowed.
- Each offer must have exactly one tier of each type.
- A customer can review a business user only once and only business users can be reviewed.
- Orders keep a snapshot of the tier, so later offer edits do not change existing orders.

## Tests

```powershell
.venv\Scripts\python.exe manage.py test
.venv\Scripts\python.exe -m coverage run --source=. manage.py test
.venv\Scripts\python.exe -m coverage report -m
```

Test helpers for creating users and API clients are in `core/factories.py`.

## Admin

Create an admin user with `manage.py createsuperuser`, then open `http://127.0.0.1:8000/admin/`.
