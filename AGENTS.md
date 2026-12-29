# AGENTS.md

Guidance for coding agents working on Defang (Android launcher, Kotlin + Jetpack Compose).

Also read [CLAUDE.md](CLAUDE.md): never squash-merge the `weblate` branch.

## Layout

- `app/src/main/kotlin/com/defang/launcher/` — single app module.
  - `service/accessibility/DefangAccessibilityService.kt` — core runtime: foreground detection, gates, sessions, pause/resume, cooldowns, adaptive gate escalation.
  - `service/overlay/` — fullscreen gates, session HUD, end card, cooldown; drawn as accessibility overlays.
  - `service/accessibility/SessionRecovery.kt` — pure decision logic for a session left open after process death.
  - `data/` — Room DB (`local/db`, exported schemas in `app/schemas/`), DataStore prefs, repositories.
  - `domain/` — models and use cases.
  - `ui/` — launcher, onboarding, settings (Compose).
  - `util/` — helpers (browser URL extraction, math problems, grayscale, etc.).
- `app/src/test/` — JVM unit tests (`./gradlew testDebugUnitTest`); some use Robolectric.
- `docs/`, `fastlane/`, `README.md`, `defang-launcher-prd.md` — product/build docs.

## Build and test

Requires **JDK 21** (JDK 27 may not work with Gradle 8.13), Android SDK with `platforms;android-35` and `build-tools;35.0.0`.

```bash
# one-time local setup (local.properties is gitignored)
printf 'sdk.dir=/path/to/Android/Sdk\n' > local.properties

export JAVA_HOME=/path/to/jdk-21
export ANDROID_HOME=/path/to/Android/Sdk

./gradlew testDebugUnitTest --console=plain   # unit tests
./gradlew assembleDebug --console=plain       # debug APK
```

Debug APK: `app/build/outputs/apk/debug/app-debug.apk`. Debug builds use application ID
`com.defang.launcher.debug`, so they install alongside a release build of Defang (with separate
app data and separately enabled accessibility/notification permissions).

On this machine (if still present): JDK 21 is under `/tmp/opencode/jdk/21`, SDK at
`/home/ids/Android/Sdk`. `gradlew` is tracked without the executable bit; run `chmod +x gradlew`
(or `bash ./gradlew`) and avoid committing the mode change.

Install on a USB-debugging phone — **personal profile only**:

```bash
adb devices
adb install --user 0 -r app/build/outputs/apk/debug/app-debug.apk
```

**Never install, launch, or grant permissions for Defang in the Work profile.** The user's phone
has a Work profile (often user 10). A plain `adb install -r` can propagate the package to every
user, so always pass `--user 0` and verify afterwards:

```bash
adb shell pm list packages --user 10 | grep defang   # must be empty
```

Target user 0 for adb permission/appop/secure-settings commands too (e.g. `adb shell appops set
--user 0 ...`, `adb shell pm grant --user 0 ...`). If Defang ever lands in the Work profile,
uninstall it there immediately: `adb shell pm uninstall --user 10 com.defang.launcher.debug`
(and confirm the work profile has no Defang accessibility service bound in `dumpsys
accessibility`).

## Behavior notes that matter for changes

- **Sessions and pause** (`DefangAccessibilityService`): screen-off, Home, and switching to another
  app pause an active session instead of ending it. Returning to the same watched app/site within
  `PAUSE_GRACE_MS` (5 min) resumes the remaining time without showing the gate or bumping adaptive
  escalation. After the grace, the session ends at the pause moment (paused time is stored in
  `sessions.pausedMs` and excluded from usage). Leaving a watched browser page for a different
  (blocked or unblocked) URL in the same browser still ends the session immediately.
- **Adaptive gate** (`AdaptiveGateRepository`): records every gate *shown*; reopening the same
  gate key within 20 min raises wait time by `adaptiveGateStrength` seconds per level, decaying over
  time. It is keyed by package name for apps and watch pattern for sites.
- **Browser sites** are matched from the address bar via `BrowserUrlExtractor`; `currentWatchedPattern`
  is the watch key and cool-downs are stored on `WatchedUrlEntity`. Built-in adult domains are a
  fallback unless disabled.
- **Room schema changes** require a DB version bump, a migration, and a committed schema JSON in
  `app/schemas/` plus a migration test (`DefangDatabaseMigrationTest`). Never ship a schema change
  without a migration test.
- Gates/overlays are accessibility windows over the watched app; `grayscale` is enabled while a
  gate/session is active and disabled on Home/leaving/end.
- Keep user-facing strings in `app/src/main/res/values/strings.xml` (translations in `values-*`);
  shipped locales are listed in `app/build.gradle.kts` (`resourceConfigurations`).

## Conventions

- Kotlin official style, 4-space indentation, comments explain *why* (often referencing issue
  numbers and observed device behavior).
- Tests are plain JUnit (some Robolectric); name tests with backticks. Pure logic is extracted into
  small objects (e.g. `SessionRecovery`) so it can be tested without an Android service.
- Don't commit `local.properties`, `build/`, APKs, or signing secrets.
- Upstream repo is `upstream` (`Scandiking/Defang`); this fork's origin is the user's GitHub account.
- `fix/pause-session-on-app-switch` (tagged `pause-session-fix`) is the clean upstream candidate.
  Personal-only work lives on `personal/*` branches (e.g. `personal/quran-unlock`) and must never
  be proposed upstream.
- The personal Quran unlock uses an offline bundled corpus (`app/src/main/assets/quran_muyassar.tsv`,
  regenerated by `tools/fetch_quran_muyassar.py`): one record per Tafsir al-Muyassar passage (the
  ayah(s) sharing a tafsir), Arabic Uthmani text + التفسير الميسر, covering all 6236 ayat. No network
  permission or runtime fetch. Reading time = max(settings slider, words / 3), capped at 60s;
  it replaces the normal gate wait (shown immediately, one countdown only), and the adaptive-gate
  bonus extends the reading minimum. The reading view is scrollable, starts at the top, and hides
  gate chrome so Open/Back stay visible.
