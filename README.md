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

## Local demonstration on this computer

The local Docker demo server listens at http://localhost:8000/. Sign in with demo_admin or demo_staff in the office console. Use demo_student or demo_staff in Android. The three synthetic accounts share the generated password in the ignored .env.demo-password file in this project directory.

Install artifacts/student-records-demo.apk on the Android Studio emulator. This package uses the development API address at 10.0.2.2 and a development signing key. If the local containers are stopped, start records-appdev5-db and records-appdev5-demo in Docker Desktop before opening the app.

## Quick start on Windows

Install Python 3.13 or later, PostgreSQL 17, Git, Flutter with the Android SDK, and Cursor. Open this project folder in Cursor. In PostgreSQL, use the SQL Shell as the local database administrator and create a dedicated login and database.

```sql
CREATE ROLE records LOGIN CREATEDB;
\password records
CREATE DATABASE records OWNER records;
```

`CREATEDB` is for the developer role so Django can create its test database. Use a separate production role and database.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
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

The Android emulator uses `http://10.0.2.2:8000/api/`. For a physical phone use the computer’s LAN address in Django's `ALLOWED_HOSTS` and pass `--dart-define=API_BASE_URL=http://YOUR_COMPUTER_IP:8000/api/`. Build or install the demo APK only for trusted development networks.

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
