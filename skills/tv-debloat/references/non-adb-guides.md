# Non-ADB TV Settings & Network-Only Guides

When a TV runs **Samsung Tizen**, **LG webOS**, **Roku OS**, **Apple tvOS**, **Hisense VIDAA**, or **Vizio SmartCast**, it cannot be debloated over ADB without violating no-root rules. State this limit plainly, apply every native privacy setting below, and add the DNS network layer.

## Samsung Tizen
**Real OS Wall:** No ADB, no third-party launchers, and the Smart Hub ribbon cannot be removed completely.
1. **Turn off ACR (Viewing Information Services):** `Settings → All Settings → General & Privacy → Terms & Privacy → Privacy Choices` → uncheck **Viewing Information Services**.
2. **Turn off Personalized Ads:** In the same menu, disable **Interest-Based Advertisements** (and **Voice Recognition Services** if unused).
3. **Stop Smart Hub Auto-Launch:** `Settings → All Settings → General & Privacy → Smart Features` → disable **Autorun Smart Hub** and **Autorun Last App**.
4. **Network Layer:** Apply `tizen` blocklist via `tv_debloat.py dns-config --platform tizen` + router port 53/853 DNAT (Samsung TVs frequently fall back to `8.8.8.8`).

## LG webOS
**Real OS Wall:** No ADB without root/homebrew. Native home screen can be simplified but not replaced.
1. **Turn off ACR (Live Plus):** `Settings → General → System → Additional Settings` → disable **Live Plus**.
2. **Turn off Home Promotions & Ad Recommendations:** `Settings → General → System → Additional Settings → Home Settings` → turn off **Home Promotion** and **Content Recommendation**; optionally turn off **Home Auto Launch**.
3. **Limit Ad Tracking:** `Settings → General → System → Additional Settings → Advertisement` → enable **Limit AD Tracking** and **Reset AD ID**.
4. **User Agreements:** `Settings → Support → Privacy & Terms → User Agreements` → uncheck **Viewing Information** and **Interest-Based & Cross-Device Advertising**.
5. **Network Layer:** Apply `webos` blocklist via `tv_debloat.py dns-config --platform webos` + router port 53/853 DNAT.

## Roku OS
**Real OS Wall:** Closed OS, no ADB, no custom launcher. Blocking ad domains removes ad content, though an empty placeholder tile may remain on the right side of the home screen.
1. **Turn off ACR:** `Settings → Privacy → Smart TV Experience` → uncheck **Use info from TV inputs** and **Enable auto notifications**.
2. **Turn off Personalized Ads:** `Settings → Privacy → Advertising` → check **Personalized ads** OFF / **Limit ad tracking** ON, then **Reset advertising identifier**.
3. **Turn off Voice/Usage Data:** `Settings → Privacy → Voice` → disable microphone data collection if unused.
4. **Hide Sponsored Home Shortcuts:** `Settings → Home screen` → hide **Featured Free**, **Recommendations**, **Live TV**, **What to Watch**, and **Backdrop** if unused.
5. **Network Layer:** Apply `roku` blocklist via `tv_debloat.py dns-config --platform roku` + router port 53/853 DNAT (Roku hardcodes Google DNS `8.8.8.8`/`8.8.4.4`).

## Apple TV (tvOS)
**Real OS Wall:** No ADB or custom launcher needed/available. Zero ACR and zero sponsored rows out of the box.
1. **Disable Analytics:** `Settings → General → Privacy & Security → Analytics & Improvements` → turn off **Share Apple TV Analytics** and **Improve Siri & Dictation**.
2. **Disable Personalized Ads:** `Settings → General → Privacy & Security → Apple Advertising` → turn off **Personalized Ads**.
3. **Disable Cross-App Tracking:** `Settings → General → Privacy & Security → Tracking` → turn off **Allow Apps to Ask to Track**.
4. **Optional Network Layer:** Apply `appletv` + HaGeZi Multi PRO in NextDNS / AdGuard Home / Pi-hole.

## Hisense VIDAA & Vizio SmartCast
- **VIDAA:** `Settings → System → Privacy / Terms` → disable **Viewing Information / ACR** and **Personalized Ads**; apply `androidtv` + HaGeZi Multi PRO DNS blocklist.
- **Vizio SmartCast:** `Settings → System → Reset & Admin → Viewing Data` → turn **OFF**; `Advertising → Limit Ad Tracking` → **ON**; apply DNS blocklist + router DNAT.

## The "Dumb Monitor" Option (Maximum Privacy for Locked Smart TVs)
If a Tizen/webOS/Roku/VIDAA/SmartCast TV still shows unavoidable home-screen chrome:
1. Update firmware once, then disconnect the TV from Wi-Fi/Ethernet (or block its WAN access on your router).
2. Plug in an **Apple TV** or a debloated **Android TV / Google TV** box and enable **Power On to Last HDMI Input**.
