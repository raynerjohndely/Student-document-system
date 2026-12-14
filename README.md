# Student Document Request, Processing, and Release Management System

Students submit and track academic document requests in an Android app. Administrators assign requests from the web console. Records personnel review attachments, process requests, and record release from either interface.

- [Project progress and completion checklist](PROJECT_PROGRESS.md)
- [Windows installation and deployment](documentation/INSTALLATION.md)
- [User manual and capstone demonstration](documentation/USER_MANUAL.md)
- [Requirements and manuscript draft](documentation/SRS.md)
- [Editable diagrams and wireframes](documentation/DIAGRAMS.md)
- [Database schema and data dictionary](documentation/DATABASE.md)
- [API guide](documentation/API.md) and [Postman collection](documentation/Records.postman_collection.json)
- [Test cases and execution results](documentation/TEST_RESULTS.md)

## Run the demo on this computer and an Android phone

**Web.** On this PC, open [http://localhost:8000/](http://localhost:8000/) and sign in as `Admin` or `marisol.villanueva`. Use the matching password in `.env.local-accounts`.

**Android.** Connect your phone to the same trusted Wi-Fi as the PC. Keep the PC awake and Docker Desktop open.

1. Download the updated APK from [http://192.168.254.105:8001/download/](http://192.168.254.105:8001/download/), or copy `artifacts/student-records-phone.apk` to your phone over USB.
2. Tap the downloaded file, then tap **Install** or **Update**. Open **Student Records** and sign in as `mateo.santos` or `camille.garcia` using the matching password in `.env.local-accounts`.
3. To check the connection, submit a student request in Android and look for it under **Requests** in the web console. Follow the [demonstration walkthrough](documentation/USER_MANUAL.md) for verification and release.

The phone APK starts with the current demo server address. To change it, open **Server settings** on the sign-in screen, enter the new server URL, and tap **Save**. The existing `artifacts/student-records-demo.apk` uses the Android Studio emulator address.

### Fictional accounts and records

On the web, `marisol.villanueva` can view the full queue, while `camille.garcia` and `daniel.torres` can review their assigned requests. Each account has a separate local password. The sample profiles, requests, and supporting images are fictional.

These fictional accounts are in the existing demo database. On a fresh database, `seed_data` creates `demo_admin`, `demo_staff`, and `demo_student`.

### Restart the demo

With Docker Desktop running, open PowerShell in the `student_document_system` directory:

```powershell
docker start records-appdev5-db
docker start records-appdev5-demo
$env:RECORDS_LAN_IP = '192.168.254.105'
docker compose -f compose.phone.yaml up -d
```

The phone service uses the existing `records-appdev5` Docker network, `records-appdev5-media` volume, and `backend/.env.phone-demo`. If the PC's Wi-Fi IPv4 address changes, find it with `ipconfig`, update `RECORDS_LAN_IP` before running Compose, and use the same address with port `8001` in **Server settings**. For a separate installation, use the Windows setup below.

## Optional Windows setup with a new PostgreSQL database

The Docker demo above already has PostgreSQL, migrations, and demo accounts. Follow this section only when setting up a separate, native Windows installation.

Install Python 3.13 or later, PostgreSQL 17, Git, Flutter with the Android SDK, and Cursor. Open this project folder in Cursor.

1. In the Windows Start menu, open **SQL Shell (psql)**. Connect to your local PostgreSQL server as the `postgres` administrator. Use the database password you set when installing PostgreSQL.
2. At the `postgres=#` prompt, enter the three commands below. When `\password records` prompts for a password, enter a new password for the `records` database user. The `sql` label denotes the code block's language and is not a command. These commands must run inside SQL Shell.

```sql
CREATE ROLE records LOGIN CREATEDB;
\password records
CREATE DATABASE records OWNER records;
```

`CREATEDB` is for the developer role so Django can create its test database. Use a separate production role and database.

After creating the role and database, switch back to PowerShell. The first two lines below enter the backend from either `APP_DEV5` or `student_document_system` and stop if the folder is missing. Run them before creating the virtual environment. Copy `.env.example` only on first setup. If `.env` already exists, edit it to point to your new PostgreSQL installation.

```powershell
$backend = if (Test-Path .\student_document_system\backend\manage.py) { '.\student_document_system\backend' } else { '.\backend' }
Set-Location -LiteralPath $backend -ErrorAction Stop
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Enter the PostgreSQL password in .env before continuing.
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
# Optional. Set a temporary demonstration password for all three demo accounts.
$env:DEMO_PASSWORD = Read-Host 'Demo password (12 or more characters)'
.\.venv\Scripts\python.exe manage.py seed_data
Remove-Item Env:DEMO_PASSWORD
.\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

Open `http://localhost:8000/` for the office console and `http://localhost:8000/api/docs/` for Swagger. The seeded user names are `demo_admin`, `demo_staff`, and `demo_student`.

In a second PowerShell terminal, start an emulator from Android Studio Device Manager and run:

```powershell
cd mobile
flutter pub get
flutter run --flavor demo
```

The Android emulator uses `http://10.0.2.2:8000/api/`. For a physical phone, add the computer's Wi-Fi address to Django's `ALLOWED_HOSTS` and enter `http://YOUR_COMPUTER_IP:8000` in the demo app's **Server settings**. To build a new APK with that address as the default, run this from the `mobile` directory:

```powershell
flutter build apk --release --flavor demo --dart-define=API_BASE_URL=http://YOUR_COMPUTER_IP:8000/api/
```

The APK is written to `mobile/build/app/outputs/flutter-apk/app-demo-release.apk`. Use the port your backend is actually listening on. The demo flavor uses a development signing key and allows local HTTP for testing on trusted networks.

## Verification commands

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py spectacular --validate --file ../documentation/openapi.yaml
cd ../mobile
flutter analyze
flutter test
flutter build apk --release --flavor demo
```
