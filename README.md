# ShopSphere - Django + MySQL E-Commerce Platform

## 1. Create MySQL database

Open MySQL Workbench and run:

CREATE DATABASE ecommerce_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

If your MySQL root password is not `root`, change MYSQL_PASSWORD in the environment or in settings.py.

## 2. Create virtual environment

Windows CMD:
python -m venv venv
venv\Scripts\activate

PowerShell:
python -m venv venv
.\venv\Scripts\Activate.ps1

If PowerShell blocks activation, use Command Prompt or:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

## 3. Install packages

pip install -r requirements.txt

If mysqlclient fails on Windows, install a matching MySQL client/build environment or use PyMySQL. To use PyMySQL, install `pymysql` and add this to `shop_project/__init__.py`:

import pymysql
pymysql.install_as_MySQLdb()

Then remove mysqlclient from requirements.txt.

## 4. Run migrations

python manage.py makemigrations
python manage.py migrate

## 5. Create admin

python manage.py createsuperuser

Enter username, email and password.

## 6. Run server

python manage.py runserver

Open:
http://127.0.0.1:8000/

Admin:
http://127.0.0.1:8000/admin/

## 7. Add products

Login to Admin -> Categories -> Add categories.
Then Products -> Add products.

For product images, create/upload through the admin. The `media/` folder is created when uploads happen.

## 8. Test customer flow

Register -> Login -> Products -> Product Details -> Add to Cart -> Cart -> Checkout -> Order.

## 9. Razorpay

The project supports Razorpay if keys are configured.

Set environment variables before starting the server:

Windows CMD:
set RAZORPAY_KEY_ID=your_key_id
set RAZORPAY_KEY_SECRET=your_key_secret

PowerShell:
$env:RAZORPAY_KEY_ID="your_key_id"
$env:RAZORPAY_KEY_SECRET="your_key_secret"

If keys are absent, use Cash on Delivery.

IMPORTANT: Use test credentials while developing. Never commit API secrets to GitHub.

## Main features included

- User registration/login/logout
- Profile management
- Category and product catalog
- Search
- Category filter
- Price sorting
- Product detail pages
- Shopping cart
- Quantity update/remove
- Stock validation
- Checkout
- Cash on Delivery
- Optional Razorpay payment
- Order history/details
- Admin product/category/order management
- Wishlist
- Responsive Bootstrap UI
