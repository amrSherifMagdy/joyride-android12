# Android 12 build

This is a copy of [fundotinc/joyride](https://github.com/fundotinc/joyride) (MIT, see `LICENSE`)
changed so it installs and runs on Android 12 (API 31) instead of requiring Android 13 (API 33).

Version here: 0.1.22 (versionCode 23), same as the upstream release.

## What changed

`app/build.gradle.kts`

- `minSdk` 33 -> 31. `compileSdk`/`targetSdk` stay at 37.
- `isMinifyEnabled`/`isShrinkResources` off for the release build, and `lint.checkReleaseBuilds`
  off. Both are memory-heavy steps that need more heap than the machine used for this build has;
  they do not change behaviour. Turn them back on if you build somewhere with more RAM.
- The release signing config is unchanged: it is created from `SKYDROID_STORE` /
  `SKYDROID_PASSWORD` when those environment variables are set.

`kernel/service/src/inc/fun/joyride/skydive/SkydiveForeground.kt`

Two calls that only exist from API 33 are now gated, so the screen-sharing session starts on 12:

- `Intent.getParcelableExtra(String, Class)` -> on API 33+ keep the typed call, below that use the
  older `getParcelableExtra<Intent>(String)`. Without this the service throws
  `NoSuchMethodError` the moment a session starts.
- `registerReceiver(receiver, filter, RECEIVER_NOT_EXPORTED)` -> the flagged overload is API 33+;
  below that register with the two-argument form. `ACTION_SCREEN_OFF` is a protected system
  broadcast, so nothing extra is exposed.

`gradle.properties`

- Gradle heap lowered (`-Xmx1200m`), one worker, Kotlin compiler in-process: the build box has
  2 GB of RAM and the default 3 GB heap plus a separate Kotlin daemon gets OOM-killed.

## Manifest note

`android:foregroundServiceType="shortService"` (Android 14) and the other declared service types
are ignored by Android 12 rather than rejected, so the manifest is unchanged.

## Known limits on Android 12

- Notification permission is granted at install time on 12, so nothing extra is needed there; on
  Android 13+ the app does not request `POST_NOTIFICATIONS`, same as upstream.
- Everything else (accessibility controls, screen capture, voice, quick-settings tile, widget) uses
  APIs that exist on API 31.

## Build

```
echo "sdk.dir=/path/to/android-sdk" > local.properties
./gradlew assembleRelease
```

The APK lands in `app/build/outputs/apk/release/`.
