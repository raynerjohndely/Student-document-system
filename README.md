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

Open the [office console](http://localhost:8000/) on this computer and sign in as `demo_admin` or `demo_staff`. The three demo accounts share the password saved in the local `.env.demo-password` file.

1. Connect your Android phone to the same trusted Wi-Fi as this computer.
2. On the phone, open [Download Student Records for Android](http://192.168.254.113:8001/download/). You can also copy `artifacts/student-records-phone.apk` from this workspace to the phone over USB.
3. Open the downloaded APK. If Android requests permission to install apps from your browser or Files app, enable it for the installation. Open Student Records and sign in as `demo_student` or `demo_staff`.
4. Submit a request in Android, then open **Requests** in the office console to assign it. Follow the [demonstration walkthrough](documentation/USER_MANUAL.md) for verification and release.

The phone APK uses the development server at `192.168.254.113:8001`. Keep Docker Desktop running and this computer awake while testing. The existing `artifacts/student-records-demo.apk` uses the Android Studio emulator address instead.

If the containers have stopped, open Docker Desktop or run the following from PowerShell:

```powershell
docker start records-appdev5-db
docker start records-appdev5-demo records-appdev5-phone
```

If this computer's Wi-Fi address changes, the phone APK and the `records-appdev5-phone` container must use the new address. See the Windows setup below for building an APK with a different address.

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

The Android emulator uses `http://10.0.2.2:8000/api/`. For a physical phone, add the computer's Wi-Fi address to Django's `ALLOWED_HOSTS`. For a direct Windows development server on port 8000, build from the `mobile` directory:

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
