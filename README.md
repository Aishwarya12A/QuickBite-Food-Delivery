# QuickBite – User + Admin Food Delivery Website

## Features

### Customer
- Register and log in
- Browse, search and filter food items
- Add items to cart, change quantities and remove items
- Checkout with phone number and delivery address
- Place orders and view order history/status

### Admin
- Admin login and dashboard statistics
- Add, edit, enable/disable and delete menu items
- View all orders and customer details
- Update order status: Pending, Accepted, Preparing, Out for delivery, Delivered, Cancelled
- View and delete customer accounts

## Run locally (Windows PowerShell)
```powershell
cd path\to\QuickBite_Full_User_Admin
py -m venv venv
venv\Scripts\activate.bat
py -m pip install -r requirements.txt
py app.py
```
Open http://localhost:5000

## Demo admin login
- Email: `admin@quickbite.com`
- Password: `Admin@123`

Change this demo password and `SECRET_KEY` before any public deployment. This is an academic/demo project, not a production payment or delivery service.

## Run with Docker
```powershell
docker build -t quickbite:latest .
docker rm -f quickbite
docker run -d -p 5001:5000 --name quickbite quickbite:latest
```
Open http://localhost:5001

The SQLite database is created automatically as `quickbite.db`. For Docker persistence, use the included Compose file:
```powershell
docker compose up -d --build
```
The app stores orders and user accounts in SQLite. Payments are not integrated; checkout is a demo order placement.
