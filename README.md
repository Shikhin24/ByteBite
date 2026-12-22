# ByteBite

![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django 6.0](https://img.shields.io/badge/Django-6.0-0C4B33?logo=django&logoColor=white)
![PostgreSQL on Neon](https://img.shields.io/badge/PostgreSQL-Neon-336791?logo=postgresql&logoColor=white)
![Razorpay test mode](https://img.shields.io/badge/Razorpay-Test_mode-2455E6?logo=razorpay&logoColor=white)
[![Hosted on Render](https://img.shields.io/badge/Hosted_on-Render-46358C?logo=render&logoColor=white)](https://bytebiteapp.onrender.com/)

[Open ByteBite](https://bytebiteapp.onrender.com/) · [Screenshots](#screenshots) · [Run locally](#run-locally)

ByteBite is a food ordering website I built with Django. I used restaurants around Bengaluru for the menu, so you can look for dosa in Basavanagudi or see what’s available near Koramangala.

I wanted to build both sides of the app. As a customer, you can put together a meal and place a test order. As a manager, you can change the menu, update prices and see the orders that come in. Both use the same sign-in page.

![ByteBite home page with Bengaluru restaurants and cuisine filters](docs/storefront.jpg)

## Trying it out

The [live site](https://bytebiteapp.onrender.com/) has 41 restaurants and 244 dishes. Render’s free server goes to sleep when it’s idle, so the first visit may take a minute.

- **Browse as a guest.** Search by area or cuisine, filter the menu by diet and add dishes from one restaurant. Favourites are saved in your browser.
- **Place a test order.** Sign in or create an account, enter a sample address and choose simulated payment or Razorpay test checkout. Open **My orders** to see the receipt. No money changes hands and there’s no delivery.
- **Try the manager dashboard.** Run the [local demo](#run-locally) and choose **Admin** on the sign-in page. You can add a restaurant, edit dishes, preview photos and review the change log. The quick sign-in buttons are only available locally.

## Screenshots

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

## How it works

I used Django templates, CSS and plain JavaScript for the interface. Django renders the pages, and JavaScript handles things like searching the menu, changing quantities and switching themes without reloading the page.

| Part | Tools |
| --- | --- |
| Backend | Python 3.13, Django 6, Django ORM and sessions |
| Data | PostgreSQL on Neon for the live site, SQLite for the local demo |
| Checkout | Razorpay Checkout and the Razorpay Python SDK |
| Photos | Pillow for resizing uploads and converting them to WebP |
| Hosting | GitHub, Render, Gunicorn and WhiteNoise |
| Testing | Django’s test runner and browser checks with Playwright |

### What happens to the cart and the receipt?

- **Signing in with a cart.** If the guest cart and the saved cart are from the same restaurant, ByteBite combines them. If they’re from different restaurants, it keeps the saved cart.
- **Updating quantities.** The menu used to pause after every tap on Add. It now shows the new quantity straight away and groups extra taps while the first request is in progress. Django calculates the final total.
- **Keeping old receipts accurate.** Each order stores the dish names and prices at checkout. Changing a menu price tomorrow won’t change yesterday’s receipt.

One of the bigger slowdowns was loading the cart. I was fetching related records separately for each dish. Fetching them together brought a 20-dish cart from **69 SQL statements down to 3** in my [local tests](docs/development.md#measured-sql-statements-per-signed-in-request).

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

## A note on AI

I used ChatGPT and Codex to help with the redesign, debugging, performance improvements, testing and this README. I tried the changes on desktop and mobile and adjusted the design as I went.
