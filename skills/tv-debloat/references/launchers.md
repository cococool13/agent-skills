# Home Screen Launcher Options & Previews

Choose the launcher option that matches your TV's OS and hardware limits.

## 1. Stock but Clean (All Android TV / Google TV / Fire TV)
Keeps the built-in launcher, disables sponsored/recommendation services where possible (`com.google.android.tvrecommendations`, OEM ad feeds), enables Apps-Only mode on Google TV, and halves animation scales.

```text
+----------------------------------------------------------+
|  [ Search ]  [ Home ]  [ Apps ]         11:30  Settings  |
|                                                          |
|  YOUR APPS                                               |
|  +----------+  +----------+  +----------+  +----------+  |
|  | Netflix  |  | YouTube  |  |  Plex    |  |  HDMI 1  |  |
|  +----------+  +----------+  +----------+  +----------+  |
|                                                          |
|  (No sideloading required; zero risk on locked sets)     |
+----------------------------------------------------------+
```

- **Pros:** Works even on China-market locked sets (`INSTALL_FAILED_VERIFICATION_FAILURE`) or Android <8.0 (`minSdk < 26`).
- **Cons:** Stock Google TV / Fire TV launcher still uses ~180–200 MB RAM and may keep a top banner slot.

## 2. FLauncher — Lightweight Open-Source Grid (Android TV / Google TV)
Free, open-source (`me.efesser.flauncher`), zero ads, zero telemetry, tiny RAM footprint (~25–40 MB). Recommended by `@IntCyberDigest` / `tv.cobanov.dev`.

```text
+----------------------------------------------------------+
|  FAVORITES                                    11:30      |
|  +----------+  +----------+  +----------+  +----------+  |
|  | Netflix  |  | YouTube  |  |  Disney+ |  |  Spotify |  |
|  +----------+  +----------+  +----------+  +----------+  |
|                                                          |
|  APPS                                                    |
|  +----------+  +----------+  +----------+  +----------+  |
|  |  Plex    |  |  Twitch  |  |  Inputs  |  | Settings |  |
|  +----------+  +----------+  +----------+  +----------+  |
+----------------------------------------------------------+
```

- **Install:** Play Store or sideload APK (`pm install -r` if `adb install` hangs on Android 14).
- **Home takeover steps:**
  1. Confirm FLauncher is installed and launches.
  2. List HOME handlers: `cmd package query-activities -a android.intent.action.MAIN -c android.intent.category.HOME`
  3. Set default: `cmd package set-home-activity me.efesser.flauncher`
  4. Verify focus: `dumpsys activity activities | grep mFocusedApp`
  5. Only then disable stock launcher (`com.google.android.apps.tv.launcherx` or `com.google.android.tvlauncher`).
  6. Reboot and verify `com.google.android.tungsten.setupwraith` (Google TV Setup Wizard) did not reclaim Home; if it did, disable it too.

## 3. Projectivy Launcher — Customizable + HDMI Input Cards (Android TV / Google TV)
Fast, polished launcher (`com.spocky.projengmenu`) with built-in Accessibility-based Home button override (works without disabling the stock launcher) and first-class HDMI/game console input cards.

```text
+----------------------------------------------------------+
|  [ HDMI 1: PS5 ]  [ HDMI 2: Apple TV ]        11:30      |
|                                                          |
|  FAVORITE APPS                                           |
|  +-----------+ +-----------+ +-----------+ +-----------+ |
|  |  Netflix  | |  YouTube  | |   Plex    | |   Max     | |
|  +-----------+ +-----------+ +-----------+ +-----------+ |
+----------------------------------------------------------+
```

- **Pros:** Great if you switch HDMI inputs often or want Home override without touching stock launcher packages.
- **Note:** Free tier covers clean app rows and input cards; some wallpaper/cosmetic extras are paid.

## 4. Apple TV-Style Custom Launcher — CleanYourTV (Android TV / Google TV, SDK ≥ 26)
Minimalist native Android TV launcher inspired by Apple TV (`Gathin23/cleanyourtv`, `@gathint`, `@0900mihir`): ~80 MB RAM vs ~192 MB stock, rotating wallpapers, clean dock, zero sponsored rows.

```text
+----------------------------------------------------------+
|                                                          |
|             [ Clean Wallpaper / Hero Art ]               |
|                                                          |
|  +----------------------------------------------------+  |
|  | [Netflix] [YouTube] [Apple TV] [Plex] [HDMI 1] [⚙] |  |
|  +----------------------------------------------------+  |
+----------------------------------------------------------+
```

- **Requirements:** Android 8.0+ (`ro.build.version.sdk >= 26`) and APK sideloading allowed.
- **Safety check before building:** Test a harmless sideload check first; if the TV returns `INSTALL_FAILED_VERIFICATION_FAILURE` or refuses `HOME` intent without OEM signature, stop and keep the stock launcher cleanly debloated instead.

## Non-ADB TVs (Samsung Tizen, LG webOS, Roku, Apple TV, VIDAA, SmartCast)
Custom launchers cannot be installed without rooting/jailbreaking (forbidden).
- **Apple TV:** Already has a clean, ad-free Apple TV home screen.
- **Samsung / LG / Roku / VIDAA / SmartCast:** Clean up native home-screen settings + DNS blocklist, or use the **"Dumb Monitor" strategy** (disconnect TV from Wi-Fi after updates and plug in an Apple TV or debloated Android TV box).
