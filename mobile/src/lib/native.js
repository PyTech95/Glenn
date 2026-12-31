// The bridge to the phone itself: the "GlenntekNative" plugin.
//   Android  mobile/native-android/java/pt/glenntek/app/GlenntekNativePlugin.java
//   iPhone   mobile/native-ios/App/SceneDelegate.swift (class GlenntekNativePlugin; the phone side is GlenntekPhone in AppDelegate.swift)
// In a browser none of it exists, so every function here answers "not supported".
// In demo mode a pretend phone answers, so the protection screens can be tried.
import { Capacitor, registerPlugin } from '@capacitor/core';
import { demoAddCapture } from './demo.js';

const Plugin = registerPlugin('GlenntekNative');

export const isNative = () => !__DEMO__ && Capacitor.isNativePlatform();
export const platform = () => (__DEMO__ ? demo.platform : Capacitor.getPlatform());   // 'android' | 'ios' | 'web'
export const hasPhoneFeatures = () => __DEMO__ || Capacitor.isNativePlatform();

const NONE = { supported: false };

// ------------------------------------------------------------ the pretend phone (demo mode only)
const demo = {
  platform: 'android',
  listeners: new Set(),
  android: { supported: true, platform: 'android', sdk: 35, manufacturer: 'Google', model: 'Pixel 8', battery: 76, firebase: true, auth: true,
    enabled: true, device_id: 'demo-device', threshold: 3, plugged: true, admin_active: true, camera: true, location: true, background_location: false, overlay: true,
    battery_unrestricted: false, notifications: true, full_screen_intent: true, pending: false, siren_active: false },
  ios: { supported: true, platform: 'ios', model: 'iPhone 15', battery: 64, auth: true, enabled: false, device_id: '', location: 'not_determined',
    notifications: false, tracking: false, plugged: false, siren_active: false },
};
const demoStatus = () => ({ ...demo[demo.platform] });
export const demoPlatform = () => demo.platform;
export function setDemoPlatform(value) {
  demo.platform = value === 'ios' ? 'ios' : 'android';
  demo.listeners.forEach((fn) => fn());
}
export function onDemoPlatform(fn) {
  demo.listeners.add(fn);
  return () => demo.listeners.delete(fn);
}

// The functions that only an Android phone has (see GlenntekNativePlugin.java); on iPhone they answer "not supported".
const ANDROID_ONLY = ['openDeviceAdmin', 'removeDeviceAdmin', 'openOverlaySettings', 'requestIgnoreBatteryOptimizations', 'openFullScreenIntentSettings', 'testCapture', 'lockNow'];

async function call(method, args, fallback = NONE) {
  if (!Capacitor.isNativePlatform()) return fallback;
  if (Capacitor.getPlatform() !== 'android' && ANDROID_ONLY.includes(method)) return fallback;
  try {
    return (await Plugin[method](args || {})) || fallback;
  } catch {
    return fallback;
  }
}

// ------------------------------------------------------------ what the app asks the phone

export async function phoneStatus() {
  if (__DEMO__) return demoStatus();
  return call('getStatus');
}

// The phone's own service reports to the API by itself, so it needs the address and the account's token.
export async function setPhoneAuth(api, token) {
  if (__DEMO__) { demo.android.auth = demo.ios.auth = !!token; return; }
  await call('setAuth', { api, token: token || '' });
}

// { device_id, device_key, enabled, threshold, siren_on_intruder, siren_on_sim, lost_message, contact_phone, lang }
// device_key is given once, right after the phone is protected; later calls leave it out and the phone keeps it.
export async function setPhoneConfig(config) {
  if (__DEMO__) {
    const phone = demo[demo.platform];
    Object.assign(phone, { device_id: config.device_id ?? phone.device_id, enabled: config.enabled ?? phone.enabled, threshold: config.threshold ?? phone.threshold });
    if (demo.platform === 'ios') phone.tracking = !!phone.enabled && phone.location !== 'denied' && phone.location !== 'not_determined';
    return demoStatus();
  }
  return call('setConfig', config);
}

// Signing out: the phone forgets the account and stops protecting.
export async function clearPhone() {
  if (__DEMO__) {
    Object.assign(demo.android, { enabled: false, device_id: '', admin_active: false });
    Object.assign(demo.ios, { enabled: false, device_id: '', tracking: false });
    return;
  }
  await call('clear');
}

export async function requestPhonePermissions() {
  if (__DEMO__) {
    if (demo.platform === 'ios') { demo.ios.location = 'when_in_use'; demo.ios.tracking = demo.ios.enabled; } else Object.assign(demo.android, { camera: true, location: true });
    return demoStatus();
  }
  return call('askPermissions');
}

export async function requestAlwaysLocation() {
  if (__DEMO__) {
    if (demo.platform === 'ios') demo.ios.location = 'always'; else demo.android.background_location = true;
    return demoStatus();
  }
  return call('requestBackgroundLocation');
}

export async function requestNotifications() {
  if (__DEMO__) { demo[demo.platform].notifications = true; return demoStatus(); }
  return call('requestNotifications');
}

export const openAppSettings = () => (__DEMO__ ? Promise.resolve() : call('openAppSettings'));
export const pingNow = () => (__DEMO__ ? Promise.resolve({ ok: true }) : call('pingNow', {}, { ok: false }));
export const keepAwake = (on) => (__DEMO__ ? Promise.resolve() : call('keepAwake', { on: !!on }));
export const phoneInfo = () => (__DEMO__ ? Promise.resolve(demoStatus()) : call('getDeviceInfo'));

// The loud siren, played by the phone itself (alarm volume on Android; ignores the silent switch on iPhone).
export async function startSiren(options = {}) {
  if (__DEMO__) { demo[demo.platform].siren_active = true; return { ok: true }; }
  return call('startSiren', options, { ok: false });
}
export async function stopSiren() {
  if (__DEMO__) { demo[demo.platform].siren_active = false; return { ok: true }; }
  return call('stopSiren', {}, { ok: false });
}

// ---- Android only
export async function openDeviceAdmin() {
  if (__DEMO__) { demo.android.admin_active = true; return; }
  await call('openDeviceAdmin');
}
export async function removeDeviceAdmin() {
  if (__DEMO__) { Object.assign(demo.android, { admin_active: false, enabled: false }); return demoStatus(); }
  return call('removeDeviceAdmin');
}
export async function openOverlaySettings() {
  if (__DEMO__) { demo.android.overlay = true; return; }
  await call('openOverlaySettings');
}
export async function requestBatteryUnrestricted() {
  if (__DEMO__) { demo.android.battery_unrestricted = true; return; }
  await call('requestIgnoreBatteryOptimizations');
}
export async function openFullScreenSettings() {
  if (__DEMO__) { demo.android.full_screen_intent = true; return; }
  await call('openFullScreenIntentSettings');
}
export async function testCapture() {
  if (__DEMO__) { setTimeout(() => demoAddCapture(demo.android.device_id), 1500); return true; }
  const result = await call('testCapture', {}, null);
  return result !== null;
}
export const lockPhoneNow = () => (__DEMO__ ? Promise.resolve() : call('lockNow'));

// ---- events from the phone: 'chargerChange' { plugged }, 'sirenStopped' {}
// startSiren options: { ui: false } no lost-phone screen, { stoppable: false } no stop button on the phone, { seconds: 3 } stops by itself
export function onPhoneEvent(name, handler) {
  if (__DEMO__ || !Capacitor.isNativePlatform()) return () => {};
  let handle = null;
  let cancelled = false;
  Promise.resolve(Plugin.addListener(name, handler)).then((h) => { handle = h; if (cancelled) h.remove(); }).catch(() => {});
  return () => { cancelled = true; if (handle) handle.remove(); };
}

// ------------------------------------------------------------ is this phone protected?

// The steps the Protection screen shows for this phone. `needed` steps decide "protected"; the others make it more reliable.
export function setupSteps(status, t) {
  if (!status || !status.supported) return [];
  if (status.platform === 'ios') {
    return [
      { id: 'location', needed: true, ok: status.location === 'always' || status.location === 'when_in_use',
        title: t('Localização', 'Location'), text: t('Para mostrar onde está o iPhone quando o marcar como perdido.', 'To show where the iPhone is when you mark it as lost.') },
      // Needed, not just recommended: without "Always" an iPhone only reports while the app is open on screen,
      // which is exactly when a stolen phone is not.
      { id: 'always', needed: true, ok: status.location === 'always',
        title: t('Localização "Sempre"', '"Always" location'), text: t('Para o iPhone continuar a indicar onde está com a app fechada. Se o iPhone já não perguntar, mude em Definições > Localização.', 'So the iPhone keeps reporting where it is with the app closed. If the iPhone no longer asks, change it in Settings > Location.') },
      { id: 'notifications', needed: false, ok: !!status.notifications,
        title: t('Notificações', 'Notifications'), text: t('Para o iPhone tocar o alerta quando o pedir à distância.', 'So the iPhone sounds the alert when you ask it to from afar.') },
    ];
  }
  const steps = [
    { id: 'permissions', needed: true, ok: !!status.camera && !!status.location,
      title: t('Câmara e localização', 'Camera and location'), text: t('Para fotografar quem tenta desbloquear e saber onde está o telemóvel.', 'To photograph whoever tries to unlock it and to know where the phone is.') },
    // Needed, not just recommended: with the app closed, Android only tells an app where the phone is when the
    // owner chose "Allow all the time". That is what "mark as lost" from another phone relies on.
    { id: 'always', needed: true, ok: !!status.background_location,
      title: t('Localização "Permitir sempre"', '"Allow all the time" location'), text: t('Para o telemóvel indicar onde está com a app fechada, quando o marcar como perdido.', 'So the phone reports where it is with the app closed, when you mark it as lost.') },
    { id: 'admin', needed: true, ok: !!status.admin_active,
      title: t('Administrador do dispositivo', 'Device administrator'), text: t('É assim que o Android avisa a app de cada código errado, e permite bloquear o ecrã à distância.', 'This is how Android tells the app about each wrong code, and lets it lock the screen from afar.') },
    // Needed too: an app that Android may put to sleep cannot start the siren or the tracking by itself.
    { id: 'battery', needed: true, ok: !!status.battery_unrestricted,
      title: t('Bateria sem restrições', 'Unrestricted battery'), text: t('Sem isto, o Android não deixa a proteção arrancar com a app fechada e pára-a para poupar bateria.', 'Without it, Android will not let protection start with the app closed, and pauses it to save battery.') },
    { id: 'overlay', needed: true, ok: !!status.overlay,
      title: t('Sobrepor a outras apps', 'Display over other apps'), text: t('Para a sirene e o ecrã de telemóvel perdido aparecerem com o telemóvel bloqueado.', 'So the siren and the lost-phone screen can appear while the phone is locked.') },
    { id: 'notifications', needed: false, ok: !!status.notifications,
      title: t('Notificações', 'Notifications'), text: t('Para receber os alertas e mostrar o ecrã de telemóvel perdido.', 'To receive alerts and show the lost-phone screen.') },
  ];
  if ((status.sdk || 0) >= 34) {
    steps.push({ id: 'fullscreen', needed: false, ok: !!status.full_screen_intent,
      title: t('Notificações em ecrã inteiro', 'Full-screen notifications'), text: t('Mostra a mensagem de telemóvel perdido por cima do ecrã bloqueado.', 'Shows the lost-phone message over the lock screen.') });
  }
  return steps;
}

export function phoneProtected(status) {
  if (!status || !status.supported || !status.enabled || !status.device_id || !status.auth) return false;
  if (status.platform === 'ios') return status.location === 'always';
  return !!status.admin_active && !!status.camera && !!status.location && !!status.background_location && !!status.battery_unrestricted && !!status.overlay;
}
