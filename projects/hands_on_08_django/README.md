# NetPulse Django Fundamentals (Hands-on 8)

An independent Django project for the NetPulse monitoring scenario. It does
not use the earlier FastAPI source or its SQLite database. This project uses
the workspace's single root Python virtual environment and its own ignored
`db.sqlite3`.

## Setup and migration workflow

From this directory, install the project dependency into the shared
environment, apply migrations, and verify the project:

```bash
../../.venv/bin/python -m pip install -r requirements.txt
../../.venv/bin/python manage.py check
../../.venv/bin/python manage.py makemigrations --check --dry-run
../../.venv/bin/python manage.py migrate
../../.venv/bin/python manage.py showmigrations devices
```

Create an administrator interactively; choose a local username and password
yourself. Do not share or commit those credentials:

```bash
../../.venv/bin/python manage.py createsuperuser
```

Run the app on the verified development port:

```bash
../../.venv/bin/python manage.py runserver 127.0.0.1:8085
```

Visit `/` for the dashboard, `/devices/` for the searchable inventory, and
`/admin/` for Django Admin. A stable production deployment should set
`DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, and `DJANGO_ALLOWED_HOSTS`; by default,
the local app generates a temporary development key and uses its own SQLite
database.

## Django project and app

`netpulse_django` is the project-level configuration: settings, root URL
routes, and WSGI/ASGI entry points. `devices` is the application containing
the Device model, Admin configuration, views, templates, static CSS, tests,
and seed management command.

The `Device` model defines a unique 20-character ID, name, Router/Switch/Server
type, validated IP address, Online/Offline status (Online by default),
location, and creation timestamp. The model's migration is
`devices/migrations/0001_initial.py`.

The dashboard derives total, online, offline, and distinct-location totals
from the ORM. The inventory supports a case-insensitive search across device
name, ID, IP address, and location, plus composable type and status filters.
The GET form preserves the selected safe filter values and does not change
database records. Both dashboard and inventory use URL reversing for the
Django Admin Add Device form.

### MTV request flow

The browser requests a URL; Django resolves it to a view; the view queries the
Device model through the ORM; the ORM reads SQLite; and the view passes results
to a Django template, which returns HTML to the browser. Templates extend
`base.html` and render the inventory with Django's `for` and `if` tags.

### ORM examples

Use the Django shell with `../../.venv/bin/python manage.py shell`:

```python
from devices.models import Device

Device.objects.all()                              # SELECT rows
Device.objects.count()                            # SELECT COUNT(*)
Device.objects.filter(status="Online")            # WHERE status = 'Online'
Device.objects.filter(device_type="Router")       # WHERE device_type = 'Router'
Device.objects.filter(location="Chennai")         # WHERE location = 'Chennai'
Device.objects.filter(device_name__icontains="server")  # case-insensitive text match
```

## Repeatable sample inventory

Seed exactly 15 example devices without resetting or overwriting learner
records:

```bash
../../.venv/bin/python manage.py seed_devices
../../.venv/bin/python manage.py seed_devices
```

The command uses `get_or_create(device_id=..., defaults=...)` and reports the
number created, already present, and the current total. A fresh database
reports 15 total devices: five of each type, 11 Online and four Offline, in
five locations. A second run creates zero rows. Existing records are preserved
and contribute to actual dashboard totals.

## Tests and screenshots

Run the focused tests and project checks with the shared environment:

```bash
../../.venv/bin/python manage.py check
../../.venv/bin/python manage.py test devices
```

The tests cover model defaults and uniqueness, string representation, Admin
registration/configuration, dynamic dashboard counts, inventory fields, all
search fields, combined filters, empty states, safe rendering, seed
idempotency, and preservation of learner-created data.

Final verification on the local database:

```text
Seed run 1: created=15, existing=0, current_total=15
Seed run 2: created=0, existing=15, current_total=15
manage.py check: no issues
makemigrations --check --dry-run: no changes detected
manage.py test: 14 tests passed
```

The browser checks covered the empty dashboard before seeding, seeded totals
of 15/11/4/5, the empty inventory, all six type/status combinations, search
by name/ID/IP/location, combined filters, and clearing filters. The Add Device
link resolves to Django Admin's creation URL. The active local database has
no superuser, so `/admin/` and Add Device correctly show the login screen;
create an account interactively with `manage.py createsuperuser` to use the
Admin CRUD UI. The test suite also verifies the authenticated changelist and
Add Device form with a temporary test-only account.

Project evidence is stored in
[`../../screenshots/hands_on_08_django`](../../screenshots/hands_on_08_django).
