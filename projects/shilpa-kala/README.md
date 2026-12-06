# Shilpa-Kala

New portfolio implementation of an offline Android product-photo branding tool. CameraX captures a product photo, a bitmap overlay adds the entered brand name, MediaStore saves the JPEG to the device gallery, and Room stores a list of recent exports. No backend, accounts or network access are required at runtime.

Open this directory in Android Studio with JDK 17, Android SDK 34 and Gradle 8.1.1. Sync and run on an Android 10+ device with a rear camera. From a configured Gradle installation, run `gradle :app:assembleDebug` to compile the debug APK.

Manual smoke test: allow camera access, enter a brand name, capture a portrait and landscape photo, and check the gallery and Recent exports after restarting the app. Also check that denying permission leaves the app usable.
