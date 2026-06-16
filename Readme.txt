Little Lemon Capstone — API Paths for Review
===============================================

Setup
-----
1. pipenv install
2. Create a .env file (see .env.example) with your own SECRET_KEY and DB_PASSWORD
3. Create the MySQL database: CREATE DATABASE reservations;
4. pipenv shell
5. python manage.py makemigrations
6. python manage.py migrate
7. python manage.py createsuperuser
8. python manage.py runserver

Web pages
---------
/
/about/
/menu/
/menu_item/<id>/
/book/
/reservations/

Authentication (Djoser)
------------------------
/auth/users/                  (POST - register a new user)
/auth/users/me/               (GET  - current user info)
/auth/token/login/            (POST - get auth token)
/auth/token/logout/           (POST - destroy auth token)

REST API
--------
/api/categories
/api/menu-items
/api/menu-items/<id>

/api/groups/manager/users
/api/groups/manager/users/<id>

/api/groups/delivery-crew/users
/api/groups/delivery-crew/users/<id>

/api/cart/menu-items

/api/orders
/api/orders/<id>

Booking API (used by the booking page JS)
------------------------------------------
/bookings/?date=YYYY-MM-DD     (GET)
/bookings/                     (POST)

Notes for reviewers
--------------------
- Use the admin token (from /auth/token/login/ as a superuser) to test manager
  and delivery-crew group endpoints.
- Customers should register via /auth/users/, then log in via /auth/token/login/
  to get a token, then pass it as a header: Authorization: Token <token>
- Menu items can be filtered by category using ?category=<title> on /api/menu-items
- Menu items can be sorted using ?ordering=price or ?ordering=-price
