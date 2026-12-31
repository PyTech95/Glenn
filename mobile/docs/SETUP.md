# Setting the app up

Four parts, in this order. Each one works without the next, so you can stop after any of them and test.

1. [The server](#1-the-server) - 10 minutes. After this the app works, without push messages.
2. [Push messages](#2-push-messages) - lets "sound the siren" reach a phone in seconds instead of minutes.
3. [The Android app](#3-the-android-app)
4. [The iPhone app](#4-the-iphone-app)

## 1. The server

The app uses the website's own backend, so deploying the website deploys the app's server side. Follow
`../../DEPLOY.md` as always, with one addition:

- after `git pull` and **before restarting the backend**, install the new Python packages in the backend's
  environment: `pip install -r requirements.txt` (four were added: `pillow`, `google-auth`, `h2`, `cryptography`).
  If this is forgotten the website still runs, but the app's addresses stay off and the backend's log says
  `THE MOBILE APP API IS OFF`.

On start the backend creates what the app needs in the database (indexes only; no page, text or SEO setting is
touched). The usual `yarn build` of the frontend brings the admin panel's new page, "Loja e app".

**nginx: allow larger uploads on `/api`.** A product photo from the admin panel and a capture from a protected phone
are bigger than nginx's default limit of 1 MB. In the `location /api` block add:

    client_max_body_size 10m;

then `sudo nginx -t && sudo systemctl reload nginx`. Without it, photo uploads fail with "413".

**Check:** `https://glenntek.pt/api/app/config` answers with the shop's address and hours.

### Settings (environment variables of the backend service)

None is required. The app tells the customer plainly when something is not set up.

| Variable | What it turns on |
|---|---|
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | Emails from your own mail server: password reset codes, order emails, theft alerts to trusted contacts. If the website's email service for enquiries (`EMERGENT_EMAIL_KEY`) is already set, that is used and these are not needed. |
| `FCM_SERVICE_ACCOUNT_FILE` | Push messages to Android (part 2). Where the server has no place for files, `FCM_SERVICE_ACCOUNT_JSON` takes the file's whole text instead. |
| `APNS_KEY_FILE`, `APNS_KEY_ID`, `APNS_TEAM_ID` | Push messages to iPhone (part 2). `APNS_KEY_P8` takes the key's text instead of a file. `APNS_BUNDLE_ID` only if the app's id is ever changed from `pt.glenntek.app`. |
| `APNS_SANDBOX=1` | Only while testing an iPhone app installed straight from Xcode. Remove it for TestFlight and the App Store. (The server tries the other side by itself if Apple refuses, so a wrong value only costs a moment.) |
| `EMAIL_FROM_NAME`, `SITE_URL` | Optional: the sender name on emails (default "Glenntek") and the address used for links in them (default `https://glenntek.pt`). |
| `APP_ORIGINS` | Leave unset. Only needed if you also publish the app as a web page (see the end of this file). |
| `APP_MIN_VERSION`, `APP_LATEST_VERSION`, `APP_DOWNLOAD_URL` | Optional: lets the server tell old app versions that an update exists. |

### The shop's side

Sign in to `https://glenntek.pt/admin` and open **Loja e app**:

- **Produtos**: add your accessories, or press "Adicionar exemplos" for a starting list you can edit. Examples arrive
  as drafts with no stock; nothing shows in the app until you tick "À venda na app".
- **Definições**: the email that should hear about new orders, and whether delivery is offered (off by default:
  orders are collected and paid in the shop).
- **Encomendas**: each order made in the app. The customer gets a notification when you confirm it and when it is ready.

Repair requests made in the app arrive in **Pedidos de orçamento**, next to the website's, marked with origin "app".
The state you choose there is what the customer follows in the app, with a notification at each change:
Novo > Contactado > Orçamento enviado > Reparação marcada > **Em reparação** > **Pronto para levantar** > Concluído.
(The two in bold are new; "Perdido" closes a request that did not go ahead. Your internal notes are never shown.)

The shop's address, phone, WhatsApp number and opening hours shown in the app are the website's own, from
**Configurações**. The WhatsApp button only appears in the app once a WhatsApp number is filled in there.

## 2. Push messages

Without push, a protected phone still obeys: it checks in about every 15 minutes and whenever it is opened.
With push, orders arrive in seconds and customers get notifications about orders and repairs.

### Android: Firebase (free)

1. <https://console.firebase.google.com> > Add project (any name, Analytics not needed).
2. Add an **Android app** with the package name `pt.glenntek.app`. Download `google-services.json`.
   - Building on your computer: put it at `mobile/google-services.json`.
   - Building on GitHub: paste the file's whole text into the secret `GOOGLE_SERVICES_JSON`.
3. Project settings > Service accounts > **Generate new private key**. Put the downloaded file on the server
   (outside the website's folder, readable only by the backend's user) and set
   `FCM_SERVICE_ACCOUNT_FILE=/path/to/that-file.json`. Restart the backend.

### iPhone: Apple Push Notification service

1. <https://developer.apple.com/account> > Certificates, IDs & Profiles > **Keys** > "+" > tick
   "Apple Push Notifications service (APNs)". Download the `.p8` file (Apple offers it once) and note the **Key ID**.
2. Your **Team ID** is on the Membership page.
3. Put the `.p8` on the server like the Firebase file and set `APNS_KEY_FILE`, `APNS_KEY_ID`, `APNS_TEAM_ID`.
   Restart the backend.

**Check:** Admin > Loja e app > Definições, under "Estado da app", shows "A funcionar" next to the push line as soon
as one of the two is set up. To be sure of each, press "Tocar sirene" (Android) or "Tocar alerta" (iPhone) for a
protected phone from another phone: it should sound within seconds.

## 3. The Android app

### The easy way: let GitHub build it

1. Put this repository on GitHub (private is fine).
2. Actions tab > "App - Android" > Run workflow. A few minutes later the newest test APK is on the branch
   `test-apk` of the repository, as `Glenntek-test.apk`: open that file on GitHub, download it to an Android phone
   and open it to install. (The run also keeps it, zipped, under "Artifacts".) The workflow also runs by itself
   whenever something in `mobile/` changes on main.

That first APK needs no setup at all. The workflow file (`.github/workflows/app-android.yml`) lists the optional
secrets that add push messages and a signed release.

Every test APK is signed with the same test key (`native-android/test-signing/`), so a newer one installs over an
older one. A phone with a test APK cannot take the Google Play version on top of it: uninstall the test app first
(if protection is on, switch it off in the app before uninstalling).

### On your own computer

Needs Node 22+, JDK 21 and Android Studio (for the Android SDK).

    cd mobile
    npm install
    npm run android:apk        # -> android/app/build/outputs/apk/debug/app-debug.apk

To work on the Android code with Android Studio: `npm run android:add`, then open `mobile/android`. Edit the files
in `mobile/native-android/` (not the copies inside `android/`) and run `npm run android:sync` to copy them over.

### Signing (once, before Google Play)

    keytool -genkeypair -v -keystore glenntek-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias glenntek

Keep that file and its passwords somewhere safe and backed up: every future update must be signed with it.
Then either

- on your computer: copy the keystore to `mobile/android/` and create `mobile/android/keystore.properties`:

      storeFile=glenntek-release.jks
      storePassword=...
      keyAlias=glenntek
      keyPassword=...

  and run `npm run android:bundle` (for Google Play) or `npm run android:release` (an APK); or
- on GitHub: add the four `ANDROID_KEY...` secrets named in the workflow file; or
- without giving GitHub the key: every build without those secrets also puts the bundle on the branch `test-apk`
  as `Glenntek-play-unsigned.aab`. Download it and sign it on your computer:

      jarsigner -keystore glenntek-release.jks -sigalg SHA256withRSA -digestalg SHA-256 \
        -signedjar Glenntek.aab Glenntek-play-unsigned.aab glenntek

  Version 1.0.0 (3), the first one on Google Play, was signed this way. Google Play has registered that key as
  the app's upload key: every later bundle must be signed with the same keystore. The keystore and its password
  are with the owner of the Play Console account, not in this repository. If they are lost, Play Console >
  Test and release > App integrity > App signing has "Request upload key reset".

## 4. The iPhone app

Needs a Mac with Xcode 26 or newer (Capacitor 8 does not build with older ones) and your Apple developer account.

    cd mobile
    npm install
    npm run ios:add            # generates mobile/ios and adds the app's own Swift code
    npm run ios:open           # opens Xcode

In Xcode: select the **App** target > Signing & Capabilities > choose your team. Xcode then registers the app
(`pt.glenntek.app`) with what its entitlements file asks for: Push Notifications and Time Sensitive Notifications.
If Xcode reports a signing error that mentions one of them, press "+ Capability" on that page and add it by hand.
Plug in an iPhone and press Run.
For TestFlight and the App Store: Product > Archive.

After changing anything in `mobile/src` or `mobile/native-ios`: `npm run ios:sync`.

**Without a Mac.** The workflow "App - iPhone (TestFlight)" builds the signed app on a Mac at GitHub and sends it
to TestFlight. It needs four secrets and one app record in App Store Connect, all listed at the top of
`.github/workflows/app-ios-release.yml`. Start it by hand: Actions tab > "App - iPhone (TestFlight)" > Run workflow.
Each run gets its own distribution certificate and App Store profile from Apple, registers the bundle ID if it is
not there yet, and removes the certificate and profile once Apple has processed the build
(`mobile/scripts/ios-signing.py`). A run made before the app exists in App Store Connect builds and signs the app
and then stops with a message that says so.

The workflow "App - iPhone (compile check)" compiles the Swift code on a Mac at GitHub. It starts by itself only
when the iPhone code changes (Mac minutes at GitHub count for more than Linux ones); otherwise start it by hand:
Actions tab > "App - iPhone (compile check)" > Run workflow. Run it once before opening
Xcode: if something does not compile, its log says which line.

## Working on the app

    cd backend && pip install -r requirements-dev.txt && python dev_local.py     # the API with a throw-away database
    cd mobile && npm run dev                                                      # the app at http://localhost:5173

`dev_local.py` prints a ready-made customer and admin account. An installed app cannot use an address that starts
with `http://` (Android and iOS refuse it); point a test build at your real server or at an `https://` tunnel with
`VITE_API_URL`.

## Optional: the app as a web page

A customer whose only phone was stolen has no app to open. The trusted contacts still get the alert emails, and the
customer can sign in on any other phone that has the app. If you also want a web address for it, the app's own
`npm run build` output (`mobile/dist`) is a normal website: serve it at, say, `https://app.glenntek.pt`, and set
`APP_ORIGINS=https://localhost,capacitor://localhost,https://app.glenntek.pt` on the backend. It already tells search
engines not to list it, so it does not compete with glenntek.pt.
