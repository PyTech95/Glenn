# Publishing on Google Play and the App Store

Both stores look closely at apps that use the camera and the location in the background. This file lists what
they will ask and what the honest answer is. Nothing here is legal advice: have the privacy text at the end read
by whoever looks after your legal texts before you publish.

## Before either store

- **Privacy policy.** Both stores require a public address for it. The app links to `https://glenntek.pt/privacidade/`.
  That page must describe what the app does with data; a draft of the missing part is at the end of this file.
  Add it in Admin > Conteúdos e SEO.
- **Account deletion.** Both stores require that an account can be deleted from inside the app. It can:
  Conta > Os meus dados > Eliminar a minha conta. It also erases every capture and location.
  Google Play also asks for a web address where the account can be deleted without the app (Data safety form >
  Data deletion). That address is `https://glenntek.pt/api/app/delete-account` (English: add `?lang=en`). The page
  says what is deleted and what the shop keeps, and deletes the account after the email and password are typed.
  It is under `/api/`, so search engines do not list it and the website's pages and sitemaps do not change.
- **A test account for the reviewers.** Create a customer account for them and give its email and password in the
  review notes, with one sentence on how to try protection ("Proteção > Proteger este telemóvel > Testar captura").
- **Screenshots.** `npm run build:preview` gives the app with made-up data; take the screenshots from it at a
  phone-sized window, or from the installed app.

## Google Play

Play Console > App content. The permissions that need a declaration:

| Permission | What to answer |
|---|---|
| Location in the background (`ACCESS_BACKGROUND_LOCATION`) | Core feature "find my lost or stolen phone": the phone reports its position while the app is closed, only after the owner switched protection on and accepted the notice the app shows first. Google asks for a short video: record Proteção > Proteger este telemóvel, the notice, and the device page with the position. |
| Foreground services | `camera`: photographs the person who gets the unlock code wrong (anti-theft), and again every five minutes for half an hour. `location`: reports the position while the phone is on alert. `mediaPlayback`: the anti-theft siren. `dataSync`: uploads the capture. Each takes seconds to minutes (the watch after wrong codes: half an hour) and starts only from the events above. |
| Device administrator | Used for two things only: being told about wrong unlock attempts, and locking the screen on the owner's order. It is switched on by the owner in the app and can be switched off there. |
| Full-screen notifications (`USE_FULL_SCREEN_INTENT`) | The "lost phone" screen over the lock screen while the siren sounds. If Google does not accept this use, nothing breaks: on Android 14 and later the owner allows it by hand from the app's setup list, which already offers that step. |
| `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` | Why it is needed: Android only lets an app that its owner exempted from battery saving start the siren or the tracking while the app is closed. Google allows the one-tap question only for some kinds of app. If it is refused, delete its `<uses-permission>` line from `native-android/AndroidManifest.xml`; the app notices and opens the phone's battery settings list instead, where the owner makes the same choice by hand. |
| "Display over other apps" (`SYSTEM_ALERT_WINDOW`) | Lets the "lost phone" screen open over the lock screen when the siren is started from afar. The app draws nothing over other apps. |

**Data safety form.** Collected and linked to the account: name, email, phone number, order history, approximate and
precise location, photos (the captures), device identifiers the customer types in (IMEI, serial number). Not shared
with other companies (alerts go to the trusted contacts the customer has named); sent encrypted; the customer can
delete everything in the app. Photos and location are collected only
if the customer switches protection on.

**Prominent disclosure.** Google requires that an app explains background location and camera use before asking.
The sheet "Antes de ativar" does this and asks for an explicit tick. Do not remove it.

**Target audience:** adults (the app has accounts and purchases). **Category:** Tools or Shopping.

### Where the Google Play listing stands (31 December 2026)

The app exists in Play Console under the developer account PyTech Digital: "Glenntek: Reparação e Proteção",
package `pt.glenntek.app`, free, default language Portuguese (Portugal).

Done: store listing (texts, icon, feature graphic, 8 phone screenshots; the feature graphic is labelled as made
with AI, the icon and screenshots are not), category Tools, contact details, privacy policy address, ads (none),
advertising ID (not used), government, financial and health declarations (none), trader status with the terms
address, content rating (PEGI 3, with the note "Shares Location"), full-screen intent (core function: other).
Version 1.0.0 (3) is published on the **internal testing** track; testers join at
`https://play.google.com/apps/internaltest/4701343938476518444` (list "Glenntek testers" in Play Console).
Nothing has been sent to Google for review.

Still open in Policy and programs > App content, in this order:

1. **Sign in details.** Answer "Yes" and add the reviewers' test account (its email and password) with the
   sentence from "A test account for the reviewers" above. It needs the app's API to be live, because the account
   is created on the server.
2. **Target audience and content** (opens only after 1). Age group: 18 and over. Not designed for children.
3. **Data safety.** Filled in and saved as a draft; it can be saved for good only after 2: open it, go to the last
   step (Preview) and press Save. Google warns about the account-deletion address until the server answers there.
4. **Location permissions.** Needs the link to a short YouTube video (30 seconds or less) recorded on a real phone:
   Proteção > Proteger este telemóvel, the notice "Antes de ativar", Android's question "Permitir sempre", and the
   device page with the position. The two texts to paste:
   - App purpose: "Glenntek is the app of a phone and computer repair shop in Alverca do Ribatejo, Portugal.
     Customers ask for repair quotes, follow their repairs, order accessories to collect in the shop, and can
     switch on an optional anti-theft protection for their own phone: see where it is, sound a siren from afar,
     and get a photo and the location when someone enters the wrong unlock code."
   - Location access: "Anti-theft protection (find my lost or stolen phone). After the owner switches it on in
     Proteção > Proteger este telemóvel and accepts the in-app notice "Antes de ativar", the phone reports its
     position to the owner's account while the app is closed, so the owner can see where it is from another device
     when the phone is lost or stolen. Without background access the phone could not be found once the app is closed."
5. **Foreground service permissions.** One answer and one video link for each of the four kinds (the same video
   can serve all, if it shows each of them). Choose "Other" each time and describe it with the words of the table
   above: camera (photograph after wrong unlock codes), data sync (upload of the capture), location (position while
   the phone is on alert), media playback (the anti-theft siren).

After these five, Publishing overview offers "Send app for review". Before pressing it: choose the countries
(Test and release > Production > Countries/regions), and make a production release from the bundle that is on
internal testing.

## App Store

- **Background modes.** The app declares `location`, `remote-notification` and `audio`. In the review notes say:
  location - reports the position of a phone its owner has protected, so it can be found when lost;
  audio - the anti-theft siren keeps sounding when the screen locks (Proteção > Alarme de movimento).
  If Apple objects to `audio`, remove it from the list in `scripts/apply-ios.cjs`; the movement alarm then stops
  sounding when the screen locks and the rest is unchanged.
- **Location texts.** iOS shows the app's two explanations when it asks; they are in Portuguese and English in
  `scripts/apply-ios.cjs`.
- **Privacy labels.** The same list as Google's data safety form, without photos (an iPhone takes none) and
  without IMEI unless the customer types it.
- **Payments.** Accessories are physical goods paid in the shop, so Apple's in-app purchase rules do not apply.
- **iPhone only.** The project is set to iPhone; on an iPad it runs in the iPhone layout.

### Where the App Store listing stands (31 December 2026)

- **App record:** "Glenntek", Apple ID 6854724963, bundle ID `pt.glenntek.app`, SKU `glenntek-app`, primary language
  Portuguese (Portugal), in the PyTech Digital team.
- **Build:** 1.0.0 (5), uploaded by the workflow "App - iPhone (TestFlight)", processed by Apple and attached to
  version 1.0.0. It has not run on a real iPhone yet: install it from TestFlight before sending it for review.
- **Filled in and saved:** subtitle, promotional text, description, keywords, support and marketing addresses,
  copyright, four screenshots (1179 x 2556, the size Apple asks for 6.1"/6.3" iPhones and uses for every iPhone),
  categories Utilities and Shopping, content rights (no third-party content), age rating 4+ (everything "none";
  shared location "yes", because trusted contacts are told where the phone is), price free, available in Portugal
  only, review contact and review notes, release "automatically after approval".
- **App Privacy, published:** name, email, phone, address, precise and coarse location, other user content,
  user ID, device ID and purchase history; each for app functionality, linked to the user, not used for tracking.
  Privacy policy https://glenntek.pt/privacidade/, privacy choices https://glenntek.pt/api/app/delete-account.
- **Still open:** the reviewer's account. Create an account in the app, type its email and password under
  App Review Information > Sign-In Information on the version page, save, then "Add for Review" and
  "Submit to App Review". The same account serves Google Play's "Sign in details".
- Apple opens the privacy address during review: the section about the app (draft below) should be on that page.
- Google Play's data safety draft does not list the postal address yet; add it there too (Personal info > Address).

## Draft for the privacy policy (Portuguese)

To be reviewed and adapted; it describes what the app does today.

> **Aplicação Glenntek**
>
> **Conta.** Para usar a loja, acompanhar reparações e a proteção contra roubo, cria uma conta com nome, email e
> telemóvel. A palavra-passe é guardada de forma protegida, que não nos permite lê-la.
>
> **Encomendas e pedidos de reparação.** Guardamos o que encomendou ou pediu, os contactos que indicou e o estado
> do pedido, para o tratar e para cumprir as obrigações legais de faturação.
>
> **Proteção contra roubo (opcional).** Só funciona depois de a ligar na aplicação e de aceitar o aviso que lhe é
> mostrado. A partir daí, o telemóvel protegido envia para a sua conta:
> a localização do telemóvel; em Android, fotografias tiradas pelas câmaras quando alguém erra o código de
> desbloqueio várias vezes ou retira o cartão SIM; e avisos de que o telemóvel foi desligado, ligado ou ficou sem SIM.
> Pode também guardar o IMEI, o número de série e os dados de compra do telemóvel, e indicar contactos de confiança
> (nome e email), que recebem um email quando há um alerta.
> Estes dados são seus: só a sua conta e os contactos que indicar lhes têm acesso, e a loja não os consulta.
> As fotografias e os alertas são apagados ao fim de 90 dias, o histórico de localizações ao fim de 30 dias, e a
> ligação enviada aos contactos deixa de funcionar ao fim de 30 dias. Pode apagar tudo antes, removendo o
> dispositivo ou eliminando a conta na própria aplicação.
> As fotografias podem mostrar outras pessoas. Use-as apenas para recuperar o seu telemóvel e para as entregar às
> autoridades.
>
> **Notificações.** Para lhe enviar notificações usamos os serviços da Google (Firebase Cloud Messaging) e da Apple
> (Apple Push Notification service), que recebem o identificador de notificações do seu telemóvel.
>
> **Os seus direitos.** Pode consultar e corrigir os seus dados na aplicação (Conta > Os meus dados), eliminar a
> conta no mesmo sítio, ou escrever-nos para o contacto de privacidade indicado nesta página.
