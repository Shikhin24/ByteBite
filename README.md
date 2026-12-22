# ByteBite

[Try ByteBite](https://bytebiteapp.onrender.com/) · [Run locally](#run-locally) · [Development notes](docs/development.md)

I built ByteBite to explore both sides of a food order in Bengaluru. You can pick a restaurant, fill a cart and check out. On the other side, a manager can update a menu, change a photo and see the order come in.

The live demo runs on Render’s free tier, so the first visit after a quiet spell can take about a minute. Checkout uses a simulator or Razorpay test mode. No money changes hands and no food is delivered.

![ByteBite home page with Bengaluru restaurants and cuisine filters](docs/storefront.jpg)

## From menu to receipt

Try adding a couple of dishes before signing in. ByteBite carries them into your account if they fit the saved cart. If you already have food from another restaurant, it keeps that cart intact.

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

## Under the hood

Django serves the pages and handles orders. The frontend uses HTML, CSS and vanilla JavaScript. Render runs Gunicorn and WhiteNoise, and Neon hosts PostgreSQL.

- **Cart performance.** A 20-dish cart originally took 69 SQL statements to load. Fetching dishes and restaurants together brought that down to 3 in the [local benchmark](docs/development.md#measured-sql-statements-per-signed-in-request).
- **Order history.** Each receipt keeps the dish names and prices from checkout, even if a manager edits the menu later.
- **Sign-in.** Customers and managers use the same form. The server checks the account’s role before opening any management page.

## Run locally

With Python 3.13 and an active virtual environment, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python demo.py
```

Open [localhost:8018](http://127.0.0.1:8018/) and choose **Sign in** to try either demo role. The local demo uses an in-memory catalog and resets on restart. It needs no database credentials or payment keys.

Run the tests with `python manage.py test`. See the [setup and release guide](docs/development.md) for persistent storage, manager access and deployment.

[Food photography](FOOD-CREDITS.txt) · [Restaurant photos](docs/restaurant-photos.md) · [DM Sans license](delivery/static/DM-LICENSE.txt)
