# Signature for test builds

`glenntek-test.keystore` signs the **test** APK (`assembleDebug`), on GitHub and on any computer. Because every
test APK carries this same signature, a newer test APK installs over an older one without uninstalling first.
Without it, each build machine would sign with its own throw-away key and Android would refuse the update
("App not installed").

It is not a secret: store password `android`, key `androiddebugkey`, key password `android` (the usual values
for Android test keys). It must never sign the app that goes to Google Play. The store version is signed with
your own release keystore, which stays out of the repository (see `docs/SETUP.md`, "Signing").

A phone that has a test APK installed cannot be updated from Google Play later (the signatures differ): uninstall
the test app first.
