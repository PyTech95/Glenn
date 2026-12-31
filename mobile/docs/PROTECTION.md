# Theft protection: how it works, its limits, and what to test

## What the owner sees

In the app, under **Proteção**:

- **This phone**: a short list of permissions to allow. When all the needed ones are green, the phone is protected.
- **My devices**: every phone protected under the account. Opening one shows where it is, and the actions
  *Mark as lost*, *Sound siren*, *Lock* (Android), *Mark as safe*.
- **Captures**: the photographs taken on a protected Android phone, with the place. Only the customer sees them;
  the shop's admin panel has no access. They are deleted after 90 days.
- **Trusted contacts**: up to five people who get an email when there is an alert, with a link to the photographs
  and the place that works for 30 days.
- **Movement alarm**: arm it before putting the phone down; it screams when someone picks it up, unplugs it or
  leaves the page, until its PIN is typed.
- **My phone was stolen**: what to do, in order, with the Portuguese specifics (block the SIM, the bank and MB WAY,
  the police report, the IMEI block). The phone's "passport" (IMEI, serial number, receipt) is kept in the app so
  it is at hand on that day.

## What a protected Android phone does by itself

| When | What happens |
|---|---|
| Someone gets the unlock code wrong as many times as the owner chose (2 to 5) | A photograph with the front and the back camera, the position, the siren (if the owner left it on), an alert to the owner's other phones and an email to the trusted contacts. The phone is then "on alert": for half an hour it reports its position every 30 seconds and takes a photograph every 5 minutes; after that it reports about four times an hour. |
| The SIM card is taken out | Alert, siren, position and the emails, without waiting for wrong codes. A photograph only if the phone was already on alert after wrong codes (see the limits below). |
| The owner marks it as lost from another phone | It reports its position every 30 seconds for half an hour, then about four times an hour. No photographs. |
| The owner presses *Sound siren* or *Lock* on another phone | It happens within seconds with push messages set up, otherwise at the phone's next check-in (about 15 minutes). |
| The phone is switched on again | Reported, also before the code has been typed. |
| The phone is switched off | Reported if the app is running at that moment, which it is while the phone is on alert. Otherwise the server simply stops hearing from it. |
| There is no connection | The siren still sounds. The capture is kept and sent when the connection is back. |
| The account's password is changed on another phone | The phone goes on reporting. Each protected phone has a key of its own for its reports, so signing the account out everywhere, which is what a password change does, does not silence a stolen phone. |

The siren sounds at full alarm volume, also with the phone on silent; if someone turns it down with the volume
keys it is back at full within two seconds. It shows the owner's message and return number over the lock screen.
It stops when the phone is unlocked (only its owner can do that), when the owner stops it from another phone, or
by itself after 30 minutes.

Switching protection off on a phone, removing that phone from the account or signing out on it asks for the
account's password first: someone who grabbed the phone while it was unlocked does not know it.

## What an iPhone does

Apple does not let any app see wrong passcodes, use the camera from behind the lock screen, or lock the phone.
An iPhone therefore:

- reports where it is whenever it has moved a few hundred metres, also with the app closed; on alert, every
  25 metres for half an hour. This needs the location permission "Always", so the app only calls an iPhone
  protected once that is given. iOS asks for it once; after that the step in the app opens the Settings page;
- sounds an alert when its owner asks for it, as a notification with the app's siren sound, about 30 seconds long;
- runs the movement alarm.

For everything else the app sends the owner to Apple's Find My (Lost Mode, Play Sound, Erase), which does work
from the lock screen. The app says so plainly instead of pretending.

## Limits worth knowing

- **A phone that is switched off or wiped reports nothing.** No app can change that. The reports before it went
  dark, and the IMEI in its passport, are what is left.
- **Android opens the camera for a closed app at one moment only: while it reports a wrong unlock code.** The
  app starts its photograph and its half-hour watch right then, and both keep the camera for as long as they run.
  At any other moment (the SIM comes out of a phone that nobody tried to unlock, the owner marks it as lost)
  Android refuses the camera, and the report goes without a photograph.
- **Android needs "Allow all the time" for the location** to tell a closed app where the phone is. Without it
  "mark as lost" shows no position. The setup list marks it as needed, and so it does these two:
  - **"Unrestricted battery".** Without it Android does not let a closed app start the siren or the tracking by
    itself, and may put the app to sleep. On Xiaomi, Huawei, Oppo and some Samsung phones the owner may also have
    to allow "autostart" in the phone's own settings.
  - **"Display over other apps".** It lets the lost-phone screen appear over the lock screen.
- **After a restart, before the first unlock,** orders sent from another phone do not arrive: they wait until the
  phone has been unlocked once. Wrong codes are still photographed and the siren still sounds, because that part of
  the app is marked to run before the first unlock.
  This is the part most in need of a test on your own phones.
- **SIM removal** is announced by Android differently from phone to phone; the app also checks at every check-in.
  An eSIM cannot be pulled out, so there is nothing to raise for it.
- **iPhone on silent:** the alert notification may only vibrate. Apple allows sound on silent only to apps with a
  special permission ("Critical Alerts") that it grants case by case. If the app is open, the siren is heard.
- **iPhone, app swiped away by its user:** iOS stops delivering silent orders until the app is opened again.
  Location reports on movement should keep coming, because iOS restarts location apps for them; step 2 of the
  iPhone test list below checks exactly that.

## Test list for a real Android phone

Do this once on your own phone before giving the app to customers, ideally on two brands.

1. Install, create an account, Proteção > "Proteger este telemóvel", accept, allow every step in the list.
2. "Testar captura": within about 15 seconds a capture with two photographs and a map link appears.
3. Add yourself as a trusted contact with a second email address.
4. Lock the phone. Type a wrong code three times. Expect: the siren and the red "lost phone" screen; then unlock
   with the right code: the siren stops. In the app: a new capture. In the second mailbox: the alert email, whose
   button opens the photographs (emails need the server's email settings, see `SETUP.md`).
5. In the app, open the device and press "Marcar como seguro".
6. Sign in to the same account on a second phone. From there: "Tocar sirene" (and stop it), "Bloquear",
   "Atualizar" the position, "Marcar como perdido". Each should act on the first phone: within seconds once push
   messages are set up, otherwise within about 15 minutes.
7. Take the SIM card out: alert and siren, and the position on the second phone.
8. Restart the phone and, **before unlocking it**, type three wrong codes. After unlocking, check that the capture
   arrived. If it did not, tell whoever maintains the app: this is the direct-boot part mentioned above.
9. Movement alarm: arm it, put the phone down, pick it up, type the PIN. Arm it again and press the power button:
   the siren should sound.
10. Leave the phone untouched overnight; in the morning the device page should show a contact from the last
    half hour or so. If the last contact is from the evening, the phone's battery saver stopped the app.
11. On the second phone, change the account's password (Conta > Os meus dados). The first phone is now signed
    out. Lock it, type three wrong codes, and check on the second phone that the capture still arrives.
12. On the first phone, sign in again and try "Desligar a proteção neste telemóvel": it must ask for the
    account's password.

## Test list for a real iPhone

1. Install from Xcode or TestFlight, sign in, Proteção > protect this phone, allow location, then "Always", then
   notifications.
2. On a second phone with the same account, open the device: a position appears. Walk or drive a kilometre with
   the app closed: the position follows. Repeat once after swiping the app away in the app switcher.
3. "Marcar como perdido" from the second phone, then move: positions arrive more often.
4. "Tocar alerta" with the iPhone locked and the app closed: the notification with the siren sound. Try it with
   the ring switch on silent as well, to know what your customers will get.
5. Movement alarm: arm, put down, pick up, PIN. Arm again and press the side button: the siren should start and
   keep sounding with the screen off.
