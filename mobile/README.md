# Student Records for Android

Run the Django backend first. From this directory, run `flutter pub get` and `flutter run --flavor demo` on an Android Studio emulator. The default API URL is `http://10.0.2.2:8000/api/`.

For a physical device, open **Server settings** on the demo sign-in screen and enter the backend computer’s reachable LAN URL, such as `http://YOUR_COMPUTER_IP:8000`. Include the IP in Django's `ALLOWED_HOSTS`. To set the default at build time, use `--dart-define=API_BASE_URL=http://YOUR_COMPUTER_IP:8000/api/`.

Run `flutter analyze` and `flutter test` for local checks. The device integration test uses synthetic accounts from the backend’s seed command. Set a test-only demo password before running it.

```powershell
flutter test integration_test/workflow_test.dart -d emulator-5556 --flavor demo --dart-define="DEMO_PASSWORD=$env:DEMO_PASSWORD"
```

Replace the device ID with the one shown by `flutter devices`. The integration test creates a released and a rejected request in the demo database.

See [Windows setup and Android signing](../documentation/INSTALLATION.md) for release builds.
