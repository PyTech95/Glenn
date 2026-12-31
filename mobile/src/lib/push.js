// Notifications: order ready, repair status, theft alerts.
// The phone gets a token (Firebase on Android, Apple's own on iPhone) and the app hands it to
// the backend, which then knows where to send this account's messages.
import { PushNotifications } from '@capacitor/push-notifications';
import { Api } from './api.js';
import { isNative, platform, phoneStatus } from './native.js';

let lastToken = null;
let started = false;
let openHandler = () => {};

export const currentPushToken = () => lastToken;

async function send(deviceId) {
  if (!lastToken) return;
  try {
    await Api.registerPush({ token: lastToken, platform: platform(), device_id: deviceId || null });
  } catch { /* tried again at the next start */ }
}

// Called after sign-in and at every start while signed in. `getDeviceId()` returns the id of the
// protected device this phone is, if any, so that "sound the siren" reaches this phone and no other.
export async function startPush({ getDeviceId, onOpen, ask = false }) {
  if (!isNative()) return 'unsupported';
  openHandler = onOpen || openHandler;
  if (platform() === 'android') {
    // Without the Firebase file in the build there is no push on Android, and asking for a token would crash.
    const status = await phoneStatus();
    if (!status.firebase) return 'not_configured';
  }
  try {
    let permission = await PushNotifications.checkPermissions();
    if (permission.receive !== 'granted' && ask) permission = await PushNotifications.requestPermissions();
    if (permission.receive !== 'granted') return 'denied';
    if (!started) {
      started = true;
      await PushNotifications.addListener('registration', (token) => { lastToken = token.value; send(getDeviceId()); });
      await PushNotifications.addListener('registrationError', () => {});
      await PushNotifications.addListener('pushNotificationActionPerformed', (action) => {
        const data = (action && action.notification && action.notification.data) || {};
        if (data.open) openHandler(String(data.open));
      });
      if (platform() === 'android') {
        await PushNotifications.createChannel({ id: 'glenntek_alerts', name: 'Glenntek', description: 'Encomendas, reparações e alertas de proteção',
          importance: 4, visibility: 0, vibration: true });
      }
    }
    await PushNotifications.register();
    if (lastToken) send(getDeviceId());
    return 'ok';
  } catch {
    return 'error';
  }
}

// When this phone becomes a protected device, its token is tied to that device.
export const linkPushToDevice = (deviceId) => send(deviceId);

export async function stopPush() {
  if (!isNative() || !lastToken) return;
  try { await Api.unregisterPush({ token: lastToken, platform: platform() }); } catch { /* the server forgets it when the token dies */ }
}
