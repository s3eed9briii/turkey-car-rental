# Launching the marketplace (PythonAnywhere EU, MySQL, Brevo)

This guide takes the marketplace from your PC to your own domain over HTTPS.
Do the steps in order. Every account and password is yours: you sign up and log in yourself,
and secrets go only into PythonAnywhere, never into GitHub.

Replace **`<username>`** with your PythonAnywhere username and **`<domain>`** with your domain
(for example `istanbulcars.com`).

---

## 0. Before you start: the launch gate

The site can be **built and tested** now, but must not **open to the public** until these
open questions are answered (PRD OQ-5 to OQ-11, OQ-13):

- A lawyer checks the privacy notice and terms (pages `/privacy/` and `/terms/` say "Draft" until then),
  and how long tourist data is kept.
- Your business set-up and any permit you need to run a booking site; what offices must show.
- The domain name and the sender email address.

When the lawyer has approved the texts, set `DJANGO_LEGAL_TEXT_FINAL=true` (step 5) to remove "Draft".

## 1. Accounts you create (about €10/month in total)

1. **PythonAnywhere, EU system**: sign up at `https://eu.pythonanywhere.com` and choose the
   **Developer** plan (needed for your own domain and enough MySQL). EU keeps tourist data in Europe.
2. **Brevo** (`https://www.brevo.com`, free plan, 300 emails a day): for booking and office emails.
3. **A domain** from any registrar.

## 2. The database (MySQL 8.4)

1. PythonAnywhere → **Databases** tab → set a MySQL password (save it in your password manager).
2. Create a database named `cars`. Its full name is `<username>$cars`. Also create `test_cars`
   (full name `<username>$test_cars`) for step 7.
3. **Reminder: check the version.** Open a MySQL console from the Databases tab and run:

   ```sql
   SELECT VERSION();
   ```

   It must be **8.4 or newer** (Django 6.1 needs it). If it is lower, ask PythonAnywhere support to
   upgrade your account. If they can't, stop and choose with Claude: Postgres add-on or the US system.

## 3. Get the code

Open a **Bash console** on PythonAnywhere:

```bash
git clone https://github.com/<you>/turkey-car-rental.git
cd turkey-car-rental
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements-production.txt
```

`requirements-production.txt` adds the MySQL driver (mysqlclient) to Django and Pillow.

## 4. Brevo: sending email from your domain

1. Brevo → **Senders, domains** → add `<domain>` and add the **SPF, DKIM and DMARC** DNS records it
   shows at your registrar. Wait until Brevo says the domain is authenticated (it can take a few hours).
2. Add a sender, for example `hello@<domain>`.
3. Brevo → **SMTP & API** → create an **SMTP key**. Note the SMTP login it shows.

## 5. The settings (environment variables)

PythonAnywhere → **Web** tab → add a new web app → **Manual configuration**, Python 3.13.
Then open the **WSGI configuration file** link and put these lines **above** the Django lines.
Generate the secret key in the Bash console with
`python -c "import secrets; print(secrets.token_urlsafe(50))"`.

```python
import os
os.environ["DJANGO_SECRET_KEY"] = "PASTE-THE-LONG-RANDOM-KEY"
os.environ["DJANGO_ALLOWED_HOSTS"] = "<domain>,www.<domain>"
os.environ["DJANGO_SITE_URL"] = "https://www.<domain>"   # the address with the certificate (step 9)
os.environ["DJANGO_DB_NAME"] = "<username>$cars"
os.environ["DJANGO_DB_TEST_NAME"] = "<username>$test_cars"
os.environ["DJANGO_DB_USER"] = "<username>"
os.environ["DJANGO_DB_PASSWORD"] = "YOUR-MYSQL-PASSWORD"
os.environ["DJANGO_DB_HOST"] = "<username>.mysql.eu.pythonanywhere-services.com"
os.environ["DJANGO_EMAIL_HOST_USER"] = "YOUR-BREVO-SMTP-LOGIN"
os.environ["DJANGO_EMAIL_HOST_PASSWORD"] = "YOUR-BREVO-SMTP-KEY"
os.environ["DJANGO_DEFAULT_FROM_EMAIL"] = "Rota <hello@<domain>>"
os.environ["DJANGO_OWNER_EMAIL"] = "YOUR-OWN-EMAIL"
os.environ["DJANGO_CONTACT_EMAIL"] = "hello@<domain>"
os.environ["DJANGO_SITE_OPERATOR"] = "YOUR NAME OR BUSINESS NAME"
os.environ["DJANGO_MEDIA_ROOT"] = "/home/<username>/turkey-car-rental/media"
os.environ["GOOGLE_MAPS_EMBED_KEY"] = "YOUR-GOOGLE-MAPS-KEY"   # optional, see "Google Maps" below
# os.environ["DJANGO_LEGAL_TEXT_FINAL"] = "true"   # only after the lawyer approved the texts
```

The Bash console and the backup task need the same values. Put them, once more, in a private
file `~/.cars-env`, one per line as `export NAME="value"` (for example
`export DJANGO_SECRET_KEY="..."`), then make it readable only by you:

```bash
chmod 600 ~/.cars-env
source ~/.cars-env
```

Run `source ~/.cars-env` at the start of every Bash console session. Never commit these values to GitHub.

### Google Maps (optional)

Without a key the car page shows Rota's own map and a **Directions** button (opens Google Maps).
With a key it also offers **Show on Google Maps** (the office's street, zoom, Street View),
and the **Map tab** shows Google Maps instead of Rota's own district map.

Cost: the car page's map (**Maps Embed API**) is free with no limit. The Map tab
(**Maps JavaScript API**) is free up to Google's monthly limit (about 10,000 map opens when
this was written), then paid. Set a **budget alert** in Google Cloud → Billing → Budgets, and
a daily cap in APIs & Services → Maps JavaScript API → Quotas.

1. `https://console.cloud.google.com` → create a project (Google asks for a card, but the
   **Maps Embed API is free with no limit**).
2. **APIs & Services → Library** → enable **Maps Embed API** and **Maps JavaScript API**.
3. **APIs & Services → Credentials → Create credentials → API key**. Then edit the key:
   - *Application restrictions*: **Websites** → add `https://<domain>/*` and `https://www.<domain>/*`.
   - *API restrictions*: **Restrict key** → only **Maps Embed API** and **Maps JavaScript API**.
4. Put the key in `GOOGLE_MAPS_EMBED_KEY` above (and in `~/.cars-env`), then reload the web app.

The key is visible in the page (that's how Google's embed works); the two restrictions are what
keep anyone else from using it.

## 6. Set up the database and files

In the Bash console (in `~/turkey-car-rental`, with `.venv` active and `source ~/.cars-env` done):

```bash
python manage.py check --deploy
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic
```

`check --deploy` must show **no errors** (two warnings about HSTS subdomains and the preload list are fine).
If it names a setting (rentals.E001 to E003), fix that line in step 5.
`createsuperuser` makes **your** owner login for `/admin/`; choose the password yourself.

## 7. Run the tests once against MySQL

The booking lock (`select_for_update`) only really runs on MySQL, so run the full suite there once.
`DJANGO_DEBUG=True` here only switches off the https redirect for the test run:

```bash
source ~/.cars-env
DJANGO_DEBUG=True python manage.py test rentals --keepdb
```

Everything must pass. (`--keepdb` reuses `<username>$test_cars`, which you created in step 2.)

## 8. The web app

PythonAnywhere → **Web** tab:

1. **Source code**: `/home/<username>/turkey-car-rental`; **Virtualenv**: `/home/<username>/turkey-car-rental/.venv`.
2. **Static files**: add two mappings:
   - URL `/static/` → `/home/<username>/turkey-car-rental/staticfiles`
   - URL `/media/` → `/home/<username>/turkey-car-rental/media`
3. **Force HTTPS**: on.
4. Click **Reload**.

## 9. Your domain and HTTPS

1. Web tab → **Add a new domain** `www.<domain>`. PythonAnywhere shows a CNAME target like
   `webapp-XXXX.eu.pythonanywhere.com`.
2. At your registrar: a **CNAME** record for `www` pointing to that target, and a redirect from
   `<domain>` to `www.<domain>` (most registrars offer "URL forwarding").
3. Back in the Web tab: **HTTPS certificate** → "Auto-renewing Let's Encrypt certificate".
4. Reload, then open `https://www.<domain>`: the search page appears with the padlock.

## 10. Daily backups

PythonAnywhere → **Tasks** tab → daily scheduled task (for example 03:00):

```bash
source ~/.cars-env && cd ~/turkey-car-rental && .venv/bin/python manage.py backup
```

It writes `db-DATE.sql.gz` and `media-DATE.tar.gz` into `~/backups/` and deletes backups older than
14 days. Without `source ~/.cars-env` the task stops with "The live settings are missing" instead of
backing up the wrong file. Check the task's log the morning after.

Fourteen days of photo archives use disk space: watch the quota on the Account page.

**Every week**: Files tab → `backups` → download the newest two files to your PC.

**Test a restore once before launch** (into the test database, so nothing live changes):

```bash
gunzip -c ~/backups/db-DATE.sql.gz | mysql -u <username> -h <username>.mysql.eu.pythonanywhere-services.com -p '<username>$test_cars'
mkdir -p ~/restore-test && tar -xzf ~/backups/media-DATE.tar.gz -C ~/restore-test
```

If both finish without errors and `~/restore-test/media/cars/` holds the photos, the backups work.

## 11. Before opening: a full walk-through

1. On your phone, open `/office/apply/` and apply as a test office with your own second email.
2. In `/admin/` → Offices: approve it. The approval email arrives; set the password.
3. Log in at `/office/login/`, add a car with a photo, block a weekend.
4. As a tourist, book that car for other dates: both emails arrive.
5. Cancel through the link in the email: both cancel emails arrive.
6. In the admin, check **Email logs**: nothing "Failed".
7. Remove the test office's car in the admin (Remove listing) and suspend the test office.

## 12. Moving off the v1 free site

1. The new site starts from migrations only: no v1 cars or bookings are copied (the sample cars are
   removed by migration 0011 anyway).
2. When the new domain works, delete the web app on the old free account
   (`saeedsabri.pythonanywhere.com`) so there are never two live sites.

## 13. Updating the site later

On your PC: commit and push. Then in the PythonAnywhere Bash console:

```bash
source ~/.cars-env && cd ~/turkey-car-rental && source .venv/bin/activate
git pull
pip install -r requirements-production.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Then **Reload** in the Web tab.

### Notes

- Car photos live in `~/turkey-car-rental/media/`: they are in the daily backup, not in GitHub.
- Failed emails: `/admin/` → Email logs → filter "Failed" → select → "Resend selected failed emails".
- A forgotten office password: `/admin/` → Offices → select → "Email a new set-password link".
- HSTS starts at 30 days. When HTTPS has worked on `www.<domain>` for a month, you may raise it:
  `DJANGO_HSTS_SECONDS="31536000"` (one year) in both the WSGI file and `~/.cars-env`.
