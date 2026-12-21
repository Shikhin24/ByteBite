# ByteBite

A Bengaluru food-ordering portfolio project. Explore restaurants without creating an account, build a cart, then sign in to simulate checkout and revisit a receipt. All prices, menus and ratings are illustrative. No real orders or deliveries are placed.

![ByteBite storefront](docs/storefront.jpg)

[Mobile storefront](docs/mobile.jpg) · [Mobile cart](docs/cart.jpg) · [Manager overview](docs/manager.jpg)

## Run the disposable demo

Use Python 3.13. Create a virtual environment and activate it, then run these commands from the repository root.

~~~sh
python -m pip install -r requirements.txt
python demo.py
~~~

Open [the local demo](http://127.0.0.1:8018/). It starts with 40 restaurants and 160 sample dishes, using SQLite in memory. Stopping the server discards the demo database. Use a sample email, a fresh password and a fictional address. The default simulator works without Razorpay keys.

For quick access, open [Sign in](http://127.0.0.1:8018/signin) and choose **Customer** or **Admin**. These two accounts are shared by sessions in this single temporary process. Never enter personal details. The buttons use an in-memory mapping only created by the local demo launcher. They are absent from normal Django starts, static builds and the Render deployment. Sign out from the account menu to switch roles. Register a preview account to test email sign-in.

Try a search for pizza, save a restaurant, add two dishes, and sign up from the cart. The session keeps compatible guest items. Select simulated payment and open the receipt. Favourites stay in the browser on the current origin.

## Restaurant and dish photos

In the custom admin dashboard open Restaurants, then Edit or Menu. Choose **Upload** for a JPEG, PNG or WebP up to 5 MB and 16 megapixels. ByteBite rotates, downsizes and re-encodes the file as WebP. Compressed images live in a separate database table with a public cacheable URL. This is intended for a small portfolio catalog. Check database usage before expanding. Local preview uploads disappear on restart.

**Image link** accepts a direct HTTPS photo address including links without a file extension. The browser previews and loads linked images directly. Hosts can block requests or expire links. Use **Keep current** to leave the image unchanged. A Maps location link goes into the separate map field. Uploaded and manually linked images take priority over optional Places integration.

The banner cycles every 5.2 seconds while visible, supports touch or mouse swipes and includes a pause control. Reduced-motion preferences disable automatic movement initially. Custom dropdowns support arrow keys, typing and Escape.

### Photo sources

Every restaurant has a Google Maps link using its saved location or its name and neighbourhood. The sample catalog uses illustrative food images. Use **Surprise me** to choose among currently filtered restaurants, or swipe the featured banner.

Optional [Google Maps JavaScript Place Photos](https://developers.google.com/maps/documentation/javascript/place-photos) require a configured Google project and a confirmed branch for each photo. Before enabling, review Google’s [attribution requirements](https://developers.google.com/maps/documentation/places/web-service/policies), terms, privacy and billing requirements. Apply quotas and restrict the browser key to the permitted website origins and required Maps JavaScript and Places APIs. Never put server credentials in this setting.

1. Set GOOGLE_MAPS_BROWSER_KEY in the web service environment. This key is visible to browsers by design. Restart the application.
2. Use the [Place ID finder](https://developers.google.com/maps/documentation/places/web-service/place-id) to verify the exact branch, then edit that restaurant in the manager dashboard. Enter a Maps link such as `https://www.google.com/maps/search/?api=1&query=Restaurant+Area+Bengaluru&query_place_id=VERIFIED_ID` with the real verified ID.
3. Check both the card and the menu. Visible venues load their first available Google photo and returned author credits. Google chooses photo order and the first image may show food or interiors. No Google photo identifiers or files are saved. Missing coverage or unavailable requests leave the original image in place. The separate static storefront always uses the sample catalog.

## Application structure

| Area | Implementation |
| --- | --- |
| Discovery | Django templates, neighbourhood and cuisine filters, responsive WebP images, local DM Sans and browser favourites |
| Accounts | Custom customer table, Django password hashes, ID-based sessions, explicit manager grants and server-side form validation |
| Cart | Guest session or one database cart per customer, single restaurant, joined item reads and decimal prices |
| Orders | Transactional order snapshots preserve purchase-time names and prices. Payment confirmation checks the stored order, signature, captured amount, currency and customer. Only test keys are accepted. |
| Management | Private dashboard with paginated listings, edit forms, protected deletion, latest confirmed orders and activity history |
| Hosting | Gunicorn, WhiteNoise, Render web service and PostgreSQL via DATABASE_URL |

Routes live in delivery/urls.py, manager_urls.py and order_urls.py. The corresponding handlers are views.py, accounts.py, management_views.py and orders.py. App tables live in delivery/models.py. The custom manager dashboard and Django staff site use separate identities.

## Persistent development setup

Set SECRET_KEY to a private random value in your environment. Set DEBUG=True for local development. Leave DATABASE_URL unset for SQLite, and check the active environment and any ignored dotenv files before running commands that write data.

~~~sh
python manage.py migrate
python manage.py seed_data --dry-run
python manage.py seed_data
python manage.py runserver
~~~

Register an account through the site. To enable the custom manager dashboard, verify the account owner and run this trusted command against the intended database, substituting the exact registered email.

~~~sh
python manage.py grant_manager owner@example.com
~~~

Use the same command with --revoke to remove access. The manager link appears in the account menu. Existing accounts start without manager privileges. An account's display name never grants access. Provision a separate Django staff account via createsuperuser only if the built-in admin is needed.

## Verification

~~~sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
~~~

The suite exercises access control, guest cart transfer, duplicate display names, catalog changes, demo checkout, payment retries and receipt isolation. Payment API calls are mocked. A browser walkthrough covered guest discovery through order confirmation, profile registration and manager pages at 320, 390, 768 and 1440 CSS pixels.

### Measured SQL statements per signed-in request

| Different dishes | Original cart | New cart | Original quantity edit | New quantity edit |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 12 | 3 | 8 | 7 |
| 5 | 24 | 3 | 12 | 7 |
| 10 | 39 | 3 | 17 | 7 |
| 20 | 69 | 3 | 27 | 7 |

The baseline used commit e196bde. Both measurements used Django's test client and disposable SQLite databases with session reads included. The cart now reads related dishes and restaurants in one joined query. These numbers measure database round trips locally. Network latency and cold starts require separate measurements.

## Release checklist

1. Back up the target database and rehearse migrations 0022 and 0023 on a copy. Migration 0023 adds the catalog photo table and lengthens image URL fields. Migration 0022 introduces the order schema. It changes prices to decimals, adds orders and manager permissions, and enforces one cart per customer. Duplicate cart ownership stops migration for manual review.
2. Set DEBUG=False, SECRET_KEY and DATABASE_URL in Render. Optional RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET must be test credentials. Never commit credentials or grant access by display name. Check the actual Python runtime in the build logs.
3. The existing web service tracks main. Its build command is ./build.sh and its start command is gunicorn ByteBite.wsgi:application. Builds collect versioned static assets and run migrations. Do not merge until ready for automatic deployment.
4. Grant the verified manager account using the command above. For old demo data, preview python manage.py curate_menu --dry-run before running python manage.py curate_menu. This updates unchanged legacy sample dishes and prices, including items referenced by existing carts. It skips custom menus on conflicting names. Seeding and curation never run in the web build.
5. Verify a guest order, manager permissions and test gateway cancellation in a staging environment. No real card details or customer data are needed.

### Optional fast entry page for a sleeping Render service

After releasing the web app, create a separate [Render Static Site](https://render.com/docs/static-sites) from the same repository and release branch. Use the following settings.

| Setting | Value |
| --- | --- |
| Build command | `pip install -r requirements.txt && python demo.py --static` |
| Publish directory | `public` |
| Secrets | None |

The static site serves a searchable sample catalog from the CDN and requests /ready/ once on a visit. It contains no production database contents. Restaurant links resolve by name and area on the Django service, with a fallback to the current listing. Use the static URL on a resume. The Django service can still be starting when someone opens a menu immediately. The original web service URL still has [Render's idle-start behaviour](https://render.com/docs/free). Change the destination in demo.py if the web service hostname changes.

Food photography sources are listed in [FOOD-CREDITS.txt](FOOD-CREDITS.txt) under the [Unsplash license](https://unsplash.com/license). DM Sans is distributed with its [font license](delivery/static/DM-LICENSE.txt).
