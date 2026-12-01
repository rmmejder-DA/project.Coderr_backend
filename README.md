# Coderr Backend 👶

Welcome to **Coderr Backend**!

Imagine Coderr is a big online marketplace. People can offer services like creating logos, building websites, or writing texts. Other people can buy these services.

This backend is the brain of the website. It stores information and makes sure everything works correctly.

## 🛠️ What do you need?

- Python 3.14.2
- The frameworks and packages listed in `requirements.txt`, including:
  - **Django 5.2** (web framework)
  - **Django REST Framework** (builds the API)
  - django-cors-headers, python-dotenv, pillow

You install them with one command (see "How do you start the project?" below).

## 🔑 Secret Settings (.env)

The project needs some secret information.

Copy the template file. Run this command in the project folder (the folder with `manage.py`):

```powershell
cp .env.template .env
```

Important:
- Never upload your `.env` file to GitHub.
- It should only be visible on your own computer.

## 🚀 How do you start the project?

Open a terminal in the project folder. This is the folder that contains `manage.py`:

```powershell
cd C:\path\to\project.Coderr_backend
```

Then run:

```powershell
python -m venv .venv                 # Create the toolbox 🧰
.venv\Scripts\activate               # Activate the toolbox 🔌
python manage.py makemigrations      # Write instructions for database changes 📝
python manage.py migrate             # Build the database tables 📦
python manage.py runserver           # Start the server 🚀
```

After that, the project will be running here:

`http://127.0.0.1:8000/api/`

## 📦 What is the project made of?

### 🔐 auth_app
Handles user login and registration.

### 👤 profile_app
Stores information about users.

### 💼 offers_app
Manages service offers.

### 📋 orders_app
Handles customer orders.

### ⭐ reviews_app
Stores customer reviews.

### 📊 base_info_app
Provides public platform statistics.

### ⚙️ core
The control center of the project. It contains important settings and shared functionality.

## 🔒 Authentication

Some features require you to be logged in.

After logging in, you receive a token. Think of a token as a VIP pass.

You send it with protected requests:

```text
Authorization: Token YOUR_TOKEN
```

## 🚦 Too many requests?

To prevent abuse, there are limits:

- Login: maximum 5 attempts per minute
- Registration: maximum 10 attempts per hour

If you exceed these limits, you will receive a **429 error**.

## 🌐 What can the API do?

### Login
- Sign in
- Receive an authentication token
- Endpoint : POST `http://127.0.0.1:8000/api/auth/login/`

### Registration
- Create a new account
- Endpoint : POST `http://127.0.0.1:8000/api/auth/registration/`

### Profiles
- View users
- Update your own profile
- Endpoint : GET/PATCH `http://127.0.0.1:8000/api/profile/{pk}`
             GET `http://127.0.0.1:8000/api/profile/buisness` or `customer/`

### Offers
- Create offers
- Edit offers
- Delete offers
- View offers
- Endpoint : GET/POST `http://127.0.0.1:8000/api/offers/`
             GET/PATCH/DELETE `http://127.0.0.1:8000/api/offers/{id}`
             GET `http://127.0.0.1:8000/api/offerdetail/{id}`

### Orders
- Place orders
- Update order status
- Endpoint : GET/POST `http://127.0.0.1:8000/api/orders/` 
             PATCH `http://127.0.0.1:8000/api/orders/{id}`
             GET `http://127.0.0.1:8000/api/order-count/{business_user_id}/` 
             GET `http://127.0.0.1:8000/api/completed-order-count/{business_user_id}/`
### Reviews
- Create reviews
- Edit reviews
- Delete reviews
- Endpoint : GET/POST `http://127.0.0.1:8000/api/reviews/`
             PATCH/DELETE `http://127.0.0.1:8000/api/reviews/{id}`

### Statistics
- Number of offers
- Number of reviews
- Average rating
- Endpoint : GET `http://127.0.0.1:8000/api/base-info/`

## 🎁 Finding offers

You can search and filter offers by:

- Creator
- Keywords
- Delivery time
- Price
- Date

## 📏 Rules

- A revision value of `-1` means unlimited revisions.
- Every offer must include:
  - Basic
  - Standard
  - Premium
- A customer can review a business only once.
- Existing orders never change when an offer is updated later.

## 🧪 Running tests

```powershell
python manage.py test
```

For test coverage:

```powershell
python -m coverage run --source=. manage.py test
python -m coverage report -m
```

## 👨‍💼 Admin Area

Create an administrator account:

```powershell
python manage.py createsuperuser
```

Then open:

`http://127.0.0.1:8000/admin/`

## 🎉 In Short

Coderr is like a digital marketplace:

- Businesses create offers 💼
- Customers buy services 🛒
- Customers leave reviews ⭐
- The backend keeps everything organized and working ⚙️