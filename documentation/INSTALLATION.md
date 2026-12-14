# Windows installation and deployment

## Preparation

1. Install Git and Cursor, then open the project directory in Cursor. Use a PowerShell terminal.
2. Install Python 3.13+ and run `python --version`. If Windows opens Microsoft Store instead, run `py -3.13 --version` or use the installed interpreter’s path.
3. Install PostgreSQL 17 including SQL Shell, or use an existing PostgreSQL server. Follow the database and virtual environment steps in the README.
4. Install Flutter and add its `bin` folder to your user PATH. Install Android Studio with the Android SDK, command-line tools, platform-tools, emulator, and an Android system image. Run `flutter doctor -v` and `flutter doctor --android-licenses`.
5. In Device Manager, create and start an AVD with a recent Android image. Confirm it appears in `flutter devices`. For a physical device, enable USB debugging, authorize the computer, and verify `adb devices`.
6. Copy `backend/.env.example` to `backend/.env`, enter the database name, login, password, host, and port, and run migrations, create an administrator, and optionally seed demo data.
7. Run the backend and Flutter commands from the README. Use Swagger or import the Postman collection to inspect endpoints.

## Troubleshooting

| Symptom | Check |
|---|---|
| PostgreSQL refused the connection | Verify the service is running and the database host and port are correct. Restart the server after updating the environment. |
| Test database permission denied | Grant the local test user CREATEDB or configure a dedicated test role. |
| Mobile network timeout | Use 10.0.2.2 on the Android Studio emulator. For physical hardware, check the LAN IP, Windows Firewall policy, and whether the server binds to 0.0.0.0. |
| HTTP 400 DisallowedHost | Add the host only, without protocol or port, to ALLOWED_HOSTS. |
| HTTP 401 | Sign in again. Refresh tokens rotate and logout revokes the most recent refresh token. |
| PDF cannot be opened on Android | Install a PDF viewer. Attachments open in a compatible local app from a protected API download. |
| Android SDK or Gradle error | Review flutter doctor, SDK licenses, disk space, and Android Studio’s bundled JDK. |
| Unstyled web pages or blank charts | Check access to jsDelivr. The web console retrieves Bootstrap and Chart.js there. |

## Production deployment

Point a real domain at a Linux host with Docker Compose and open ports 80 and 443. Copy the root `.env.example` to `.env`, set the domain and strong unique database and Django secrets, and run `docker compose up -d --build`. Caddy terminates HTTPS and serves public static assets. Gunicorn serves Django on the private network. Uploaded files live in the private media volume and require Django authorization. PostgreSQL uses its own persistent volume.

Run `docker compose exec web python manage.py createsuperuser` once. Use `docker compose exec web python manage.py check --deploy` and verify HTTPS, sign-in, private download, and backups before onboarding users. Back up the PostgreSQL database and media together. Confirm restore against an isolated environment. Schedule `python manage.py flushexpiredtokens` as part of production maintenance.

## Vercel deployment

Vercel hosts the Django web console and API. Deploy from `student_document_system/backend`, where `manage.py` lives. For a connected Git repository, select `backend` as the project's Root Directory. Keep the Django build and output settings at their defaults so Vercel can detect the WSGI application and collect static files. [Vercel Django guide](https://vercel.com/docs/frameworks/full-stack/django)

### Link the project and configure its services

In PowerShell, open `student_document_system/backend` and run:

```powershell
npx.cmd vercel@latest login
npx.cmd vercel@latest link
```

In the linked project's dashboard, connect hosted PostgreSQL through Vercel Storage. Neon provides a pooled connection URL for the application and a direct URL for maintenance. [Neon integration](https://vercel.com/marketplace/neon)

From the same project's **Storage** page, choose **Create Database → Blob**, select **Private**, and create a store named `student-records-attachments`. Connect it to the project for **Production**. Vercel makes the store credentials available to the app when you deploy. [Private Blob storage](https://vercel.com/docs/vercel-blob/private-storage)

Check these values on the project's **Environment Variables** page under **Production**. For preview deployments, connect a separate test database and private store to **Preview**.

| Variable | Value |
| --- | --- |
| `SECRET_KEY` | A strong random Django key. Generate it locally with `python -c "import secrets; print(secrets.token_urlsafe(64))"`. |
| `DATABASE_URL` | The hosted PostgreSQL URL. Use the pooled URL if available. |
| `BLOB_READ_WRITE_TOKEN` | Added by Vercel when you connect the private store. If the connection uses Vercel OIDC, the SDK can use the connected `BLOB_STORE_ID` instead. |
| `ALLOWED_HOSTS` | Optional comma-separated hostnames for additional custom domains, without `https://`. Keep Vercel's system environment variables enabled for its generated domains. |

### Initialize the database and deploy

From `backend`, use a fresh PowerShell window with your Python virtual environment active. Enter the hosted database's direct PostgreSQL URL with `sslmode=require` or your provider's stronger TLS setting. The temporary secret below is for the management commands in this shell. The running app uses the key saved in Vercel.

```powershell
python -m pip install -r requirements.txt
$databaseUrl = Read-Host 'Hosted PostgreSQL URL' -AsSecureString
$env:DATABASE_URL = [pscredential]::new('postgres', $databaseUrl).GetNetworkCredential().Password
$env:DEBUG = '0'
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(64))"
python manage.py migrate
python manage.py createsuperuser
```

Run `migrate` before deploying any release that adds database migrations. Run `createsuperuser` once for a new database. For an existing system, migrate the database and copy its media into the private store using the same pathnames stored in the database. Close the PowerShell window to clear the temporary environment variables.

From `backend`, run `npx.cmd vercel@latest deploy --prod`. Open `/login/` on the production URL and sign in with the administrator you created. Use the web console to add the document catalog and staff accounts. Test a submission and verify that authorized staff can download its attachment. Vercel deployments limit attachments to 4 MiB total per submission to leave room for multipart overhead. Downloading existing files larger than Vercel's 4.5 MB function response limit requires a separate download path. [Vercel Functions limits](https://vercel.com/docs/functions/limitations)

Build the Android APK separately from `mobile` using the production domain:

```powershell
flutter build apk --release --flavor production --dart-define=API_BASE_URL=https://your-project.vercel.app/api/
```

To offer the APK on the website, copy the signed APK to `backend/static/downloads/student-records.apk` before deploying from `backend` with the Vercel CLI. Vercel serves the APK as a static asset, and the sign-in page shows the download when the file is present. Repeat the copy when releasing a new APK. Use the demo flavor for testing and the production-signed APK for institutional distribution.

## Android release signing

For testing, `flutter build apk --release --flavor demo` builds a debug-key-signed, release-mode APK in `mobile/build/app/outputs/flutter-apk/`. The demo app ID ends with `.demo`.

For institutional use, create a private upload keystore with Android Studio or `keytool`. Copy `mobile/android/key.properties.example` to `mobile/android/key.properties` and supply the keystore values. Keep the file and keystore private. Build with:

```powershell
flutter build apk --release --flavor production --dart-define=API_BASE_URL=https://records.example.edu/api/
```

Verify the final artifact with Android SDK `apksigner verify --verbose`. Production release uses HTTPS. Confirm the university’s app ID and signing arrangements before distribution.

## GitHub

The workspace uses a local Git repository. Configure your GitHub remote and push only after checking the staged files for secrets. The backend environment file, uploaded media, and Android signing files are ignored.
