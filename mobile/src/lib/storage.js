// A small key-value store that survives closing the app.
//   - in the Android/iOS app: Capacitor Preferences (kept by the system, not cleared with the web cache)
//   - in a browser: localStorage
//   - where neither works (a sandboxed preview): memory only
// Values are read into memory once at start, so the rest of the app reads them without waiting.
import { Capacitor } from '@capacitor/core';
import { Preferences } from '@capacitor/preferences';

const KEYS = ['token', 'lang', 'cart', 'device_id', 'alarm_pin', 'intro_seen', 'guest_repairs', 'last_user'];
const PREFIX = 'gt_';
const memory = new Map();
let mode = 'memory';

export async function initStorage() {
  if (__DEMO__) return;
  if (Capacitor.isNativePlatform()) {
    mode = 'native';
    await Promise.all(KEYS.map(async (key) => {
      try {
        const { value } = await Preferences.get({ key: PREFIX + key });
        if (value != null) memory.set(key, value);
      } catch { /* the key stays empty */ }
    }));
    return;
  }
  try {
    localStorage.setItem(PREFIX + 'probe', '1');
    localStorage.removeItem(PREFIX + 'probe');
    mode = 'web';
    KEYS.forEach((key) => {
      const value = localStorage.getItem(PREFIX + key);
      if (value != null) memory.set(key, value);
    });
  } catch {
    mode = 'memory';
  }
}

export function getItem(key) {
  return memory.has(key) ? memory.get(key) : null;
}

export function setItem(key, value) {
  if (value == null || value === '') memory.delete(key);
  else memory.set(key, String(value));
  const stored = memory.get(key);
  try {
    if (mode === 'native') {
      if (stored == null) Preferences.remove({ key: PREFIX + key });
      else Preferences.set({ key: PREFIX + key, value: stored });
    } else if (mode === 'web') {
      if (stored == null) localStorage.removeItem(PREFIX + key);
      else localStorage.setItem(PREFIX + key, stored);
    }
  } catch { /* kept in memory for this session */ }
}

export function getJSON(key, fallback) {
  try {
    const raw = getItem(key);
    return raw == null ? fallback : JSON.parse(raw);
  } catch {
    return fallback;
  }
}

export function setJSON(key, value) {
  setItem(key, value == null ? null : JSON.stringify(value));
}
