# Putting Istanbul Car Rental online (PythonAnywhere, free plan)

This guide takes the site from your PC to `https://<username>.pythonanywhere.com`.
Do the steps in order. Every account and password is yours: nobody else signs up or logs in for you.

Throughout, replace **`<you>`** with your GitHub username and **`<username>`** with your PythonAnywhere username.

---

## 1. Put the code on GitHub (on your PC)

0. Make sure all your work is committed. In PowerShell, in your project folder:

   ```powershell
   git status
   ```

   It should say `nothing to commit, working tree clean`. If it lists files, commit them first (the server only gets what is committed).
1. Sign in at <https://github.com> (or create an account) and click **New repository**.
   - Name: `turkey-car-rental`
   - **Public**
   - Do **not** add a README, .gitignore or licence (the project already has them).
2. In PowerShell, in your project folder, connect it and push:

   ```powershell
   git remote add origin https://github.com/<you>/turkey-car-rental.git
   ```
   ```powershell
   git push -u origin master
   ```

   The first push opens a GitHub sign-in window. When it finishes, refresh the GitHub page: you should see `carrental/`, `rentals/`, `manage.py`, this `DEPLOY.md` and `_bmad-output/`.

What stays private: `db.sqlite3` (your local bookings), `.venv/`, `test_db.sqlite3`, `staticfiles/` and the BMad tool folders (`.agents/`, `.claude/`, `_bmad/`, `skills-lock.json`) are all in `.gitignore`, so even `git add .` leaves them out.

> The development secret key in `carrental/settings.py` becomes public with the code. That's expected: the live site refuses to start with it and uses its own key (step 5).

## 2. Create the PythonAnywhere account

1. Go to <https://www.pythonanywhere.com/pricing/> and choose the free **Beginner** account.
2. Pick your username carefully: it becomes your address, `https://<username>.pythonanywhere.com`.
3. Confirm your email when asked.

## 3. Get the code onto PythonAnywhere

1. Open the **Consoles** tab → **Bash**.
2. Check Python 3.13 is there (Django 6.1 needs 3.12 or newer):

   ```bash
   python3.13 --version
   ```

   If it says "command not found", open **Account → System image** and switch to the newest image, then open a new Bash console.
3. Download the code:

   ```bash
   git clone https://github.com/<you>/turkey-car-rental.git
   ```

## 4. Install Django in a virtual environment

Still in the Bash console:

```bash
python3.13 -m venv ~/.virtualenvs/carrental
```
```bash
source ~/.virtualenvs/carrental/bin/activate
```
```bash
pip install -r ~/turkey-car-rental/requirements.txt
```

The prompt now starts with `(carrental)`. Then create the database (it gets the 5 sample cars automatically) and gather the CSS:

```bash
cd ~/turkey-car-rental
```
```bash
python manage.py migrate
```
```bash
python manage.py collectstatic --noinput
```

Create the **live** owner login (separate from the one on your PC). Choose the password yourself; nothing shows while you type:

```bash
python manage.py createsuperuser
```

## 5. Create the web app

1. Open the **Web** tab → **Add a new web app** → **Next**.
2. Choose **Manual configuration** (not "Django") → **Python 3.13** → **Next**.
3. On the web app page, fill in:
   - **Source code:** `/home/<username>/turkey-car-rental`
   - **Working directory:** `/home/<username>/turkey-car-rental`
   - **Virtualenv:** `/home/<username>/.virtualenvs/carrental`
4. Make a secret key for the live site. In the Bash console:

   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

   Copy the line it prints. Never put it in git or share it.
5. On the Web tab, click the **WSGI configuration file** link (`/var/www/<username>_pythonanywhere_com_wsgi.py`). Delete everything in it and paste this, filling in your username and the key:

   ```python
   import os
   import sys

   path = "/home/<username>/turkey-car-rental"
   if path not in sys.path:
       sys.path.insert(0, path)

   os.environ["DJANGO_SETTINGS_MODULE"] = "carrental.settings"
   # The live site's settings (see carrental/settings.py):
   os.environ["DJANGO_DEBUG"] = "False"
   os.environ["DJANGO_SECRET_KEY"] = "PASTE-THE-KEY-FROM-STEP-4-HERE"
   os.environ["DJANGO_ALLOWED_HOSTS"] = "<username>.pythonanywhere.com"

   from django.core.wsgi import get_wsgi_application

   application = get_wsgi_application()
   ```

   Click **Save**.
6. Back on the Web tab, under **Static files**, add one entry:
   - **URL:** `/static/`
   - **Directory:** `/home/<username>/turkey-car-rental/staticfiles`
7. Under **Security**, turn **Force HTTPS** on.
8. Click the big green **Reload** button at the top.

## 6. Check it works

1. Open `https://<username>.pythonanywhere.com`. You should see **Find a car for your trip** in the Taxi Signal design.
2. Search a few days ahead, reserve a car with your own name and email, and see the confirmation.
3. Open `https://<username>.pythonanywhere.com/admin/`, log in with the live owner login, and find that booking under **Reservations**. Delete it if it was just a test.
4. **The real test:** send the link to a friend who has never seen the app and time them. Booking a car should take under 2 minutes without help.

If you see **"Server Error (500)"**, **"Bad Request (400)"** or another plain error page: on the Web tab, open the **Error log** (bottom of the page), copy the last lines, and ask for help with them. A 400 usually means the address in `DJANGO_ALLOWED_HOSTS` doesn't match your site's address exactly.

**Optional safety check.** In the Bash console (with `(carrental)` active and inside `~/turkey-car-rental`), run Django's deployment check with the same three values as the WSGI file (paste your real key):

```bash
DJANGO_DEBUG=False DJANGO_SECRET_KEY="PASTE-YOUR-KEY" DJANGO_ALLOWED_HOSTS=<username>.pythonanywhere.com python manage.py check --deploy
```

It should list exactly two warnings (explained in the Notes at the end) and no errors.

## 7. Keep it online: the monthly "extend"

Free web apps stop after one month unless extended. About once a month, open the **Web** tab and click **Run until 1 month from today**. PythonAnywhere emails a reminder before it expires.

## 8. Updating the site later

After you commit and push new work from your PC (`git push`), in a PythonAnywhere Bash console:

```bash
cd ~/turkey-car-rental
```
```bash
git pull
```
```bash
source ~/.virtualenvs/carrental/bin/activate
```
```bash
pip install -r requirements.txt
```
```bash
python manage.py migrate
```
```bash
python manage.py collectstatic --noinput
```

Then click **Reload** on the Web tab.

---

### Notes

- `python manage.py check --deploy` with the live settings shows two warnings and no errors:
  - **HTTPS redirect (`SECURE_SSL_REDIRECT`)**: the **Force HTTPS** switch in step 5 does this for you.
  - **HSTS (`SECURE_HSTS_SECONDS`)**: an extra "always use HTTPS" signal to browsers. It's optional; it's left off because a mistake with it can lock browsers out of the site for months.
- The live database (`db.sqlite3` on PythonAnywhere) is separate from the one on your PC. Bookings made online stay online.
- Real car photos (later): add them to the grey photo slots, then commit, push and update as in step 8.
