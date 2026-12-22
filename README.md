# ByteBite

[Live demo](https://bytebiteapp.onrender.com/) · [Tech stack](#tech-stack) · [Screenshots](#from-menu-to-receipt) · [Run locally](#run-locally)

ByteBite is a full-stack food ordering app for Bengaluru. I built the customer storefront and the restaurant dashboard in Django so I could follow an order all the way from the first tap on **Add** to the receipt in the customer's account.

The live catalog has **41 restaurants and 244 dishes**. Try searching for a neighbourhood or filtering by cuisine. You can browse and build a cart without an account.

> This is a portfolio demo. Use sample details at checkout. Payments run in test mode and no food is delivered. The first visit after inactivity can take a little longer on Render’s free tier.

![ByteBite home page with Bengaluru restaurants and cuisine filters](docs/storefront.jpg)

## Tech stack

| Layer | Tools | What they do |
| --- | --- | --- |
| Frontend | HTML, CSS, JavaScript, Django templates | Responsive menus, instant cart updates, search, favourites and dark mode |
| Backend | Python 3.13, Django 6 | Form validation, session management, role checks and order processing |
| Database | PostgreSQL on Neon, Django ORM | Stores accounts, menus, carts, receipts and manager activity |
| Payments | Razorpay Checkout and Python SDK | Creates test orders and verifies payment signatures and captured amounts |
| Images | Pillow, WebP | Validates and compresses uploads. The editor also previews direct links and supported Google Maps photo URLs |
| Deployment | GitHub, Render, Gunicorn, WhiteNoise | Deploys from `main`, runs migrations and serves versioned static files |
| Testing | Django TestCase, SQLite, Playwright | Tests application logic and checks browser interactions on desktop and mobile |

## From menu to receipt

1. **Choose a meal.** Filter by cuisine, rating or neighbourhood, save a favourite, then open the menu to filter vegetarian and non-vegetarian dishes.
2. **Sign in with a cart.** Guest items carry over when they belong to the same restaurant as the saved cart. If the restaurants differ, ByteBite preserves the saved cart.
3. **Check out.** Simulate an order or try Razorpay test checkout. Each receipt keeps the original dish names and prices even after a menu changes.

Managers sign in through the same form. Their dashboard shows recent orders, restaurants with empty menus and a log of changes. They can add restaurants, edit prices and preview photos before saving.

| Browse | Review the cart | Open the receipt |
| :---: | :---: | :---: |
| ![Mobile storefront](docs/mobile.jpg) | ![Cart with three dishes](docs/cart.jpg) | ![Order history and itemised receipt](docs/receipt.jpg) |

<details>
<summary>More screenshots · menus, sign-in, checkout and the manager dashboard</summary>

| Restaurant menu | Dark mode |
| --- | --- |
| ![Pizza menu](docs/menu.jpg) | ![Paradise Biryani in dark mode](docs/dark-menu.jpg) |
| **Sign in** | **Checkout** |
| ![Shared customer and manager sign-in](docs/signin.jpg) | ![Simulated checkout](docs/checkout.jpg) |
| **Manager dashboard** | **Photo editor** |
| ![Manager overview](docs/manager.jpg) | ![Previewing a restaurant photo](docs/photo-editor.jpg) |

</details>

## What I improved

The first version made a separate database trip for nearly every dish in the cart. Fetching related records together cut a 20-dish cart from **69 SQL statements to 3** in the [local benchmark](docs/development.md#measured-sql-statements-per-signed-in-request). A fresh sign-in went from **10 statements to 5** after I removed a redundant session write and skipped the cart transaction for visitors with no guest items.

On a slow connection, the menu used to freeze while it saved a dish. Now it updates the quantity immediately, combines repeated taps and checks the saved cart if a response gets lost. The server still calculates the bill and enforces the one-restaurant rule.

## Run locally

Clone the repo and create a virtual environment with Python 3.13.

```sh
git clone https://github.com/Shikhin24/ByteBite.git
cd ByteBite
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux. Then run

```sh
python -m pip install -r requirements.txt
python demo.py
```

Open [localhost:8018](http://127.0.0.1:8018/) and choose **Sign in** to try either demo role. The local demo uses an in-memory catalog and resets on restart. It needs no database credentials or payment keys.

Run the tests with `python manage.py test`. See the [setup and release guide](docs/development.md) for persistent storage, manager access and deployment.

[Food photography](FOOD-CREDITS.txt) · [Restaurant photos](docs/restaurant-photos.md) · [DM Sans license](delivery/static/DM-LICENSE.txt)
