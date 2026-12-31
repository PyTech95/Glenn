// What the whole app shares: language, the signed-in customer, the shop's details, the basket, short messages.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { Api, APP_API, setToken, whenSignedOut } from './api.js';
import { getItem, getJSON, setItem, setJSON } from './storage.js';
import { clearPhone, setPhoneAuth } from './native.js';
import { startPush, stopPush } from './push.js';
import { backHeld } from './guard.js';

// Repair requests made on this phone before signing in are added to the account, so they can be followed there.
// The phone keeps their ids until the server has taken them.
export function rememberGuestRepair(id) {
  setJSON('guest_repairs', [...getJSON('guest_repairs', []), id].slice(-10));
}
function claimGuestRepairs() {
  const waiting = getJSON('guest_repairs', []);
  if (!waiting.length) return;
  Api.claimRepairs(waiting).then(() => setJSON('guest_repairs', null)).catch(() => { /* tried again at the next start */ });
}

const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);

// Shown until the server answers (and if it cannot be reached): the shop's public contacts, as on glenntek.pt.
const FALLBACK = {
  store: { name: 'Glenntek', address: 'Avenida Cidade de Alverca 52, 2615-140 Alverca do Ribatejo', phone: '+351 928 489 086', whatsapp: '', email: '',
    hours: 'Todos os dias, das 10h00 às 21h00', hours_en: 'Every day, 10:00 to 21:00', opening_hours: 'Mo-Su 10:00-21:00',
    maps_url: 'https://www.google.com/maps/search/?api=1&query=Glenntek%20Alverca' },
  shop: { enabled: true, pickup_enabled: true, delivery_enabled: false, delivery_fee_cents: 0, free_delivery_from_cents: 0,
    pickup_note: 'Pagamento na loja, no levantamento.', pickup_note_en: 'Pay in the shop when you collect.', delivery_note: '', delivery_note_en: '' },
  features: { push: false, password_reset: false, theft_protection: true },
  legal: { privacy_url: 'https://glenntek.pt/privacidade/', terms_url: 'https://glenntek.pt/termos/', website: 'https://glenntek.pt' },
  app: { latest_version: '', min_version: '', download_url: '' },
};

function firstLanguage() {
  const saved = getItem('lang');
  if (saved === 'pt' || saved === 'en') return saved;
  const phone = (typeof navigator !== 'undefined' && navigator.language) || 'pt';
  return phone.toLowerCase().startsWith('pt') ? 'pt' : 'en';
}

export function AppProvider({ children, navigateRef }) {
  const [lang, setLangState] = useState(firstLanguage);
  const [config, setConfig] = useState(FALLBACK);
  const [online, setOnline] = useState(true);
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [cart, setCart] = useState(() => getJSON('cart', {}));
  const [catalog, setCatalog] = useState(null);
  const [toasts, setToasts] = useState([]);
  const deviceIdRef = useRef(getItem('device_id') || '');

  const t = useCallback((pt, en) => (lang === 'en' ? en : pt), [lang]);

  const toast = useCallback((text, kind = 'ok') => {
    const id = Math.random().toString(36).slice(2);
    setToasts([{ id, text, kind }]);
    setTimeout(() => setToasts((list) => list.filter((item) => item.id !== id)), kind === 'error' ? 5000 : 3200);
  }, []);

  const openFromPush = useCallback((path) => { if (navigateRef.current && path.startsWith('/') && !backHeld()) navigateRef.current(path); }, [navigateRef]);
  const pushOptions = useCallback((ask) => ({ getDeviceId: () => deviceIdRef.current, onOpen: openFromPush, ask }), [openFromPush]);

  // `keepProtecting`: the sign-in ended without anyone asking for it on this phone - the password was changed on
  // another phone, for example, which is just what the owner of a stolen phone does. The phone must then go on
  // protecting itself: it forgets the account's token and keeps reporting with its own key (see NativeStore.deviceKey).
  const dropSession = useCallback((keepProtecting = false) => {
    setToken(null);
    setItem('token', null);
    setUser(null);
    if (keepProtecting) {
      setPhoneAuth(APP_API, '');
    } else {
      setItem('device_id', null);
      deviceIdRef.current = '';
      clearPhone();
    }
  }, []);

  // Start: who is signed in, and what the shop says today.
  useEffect(() => {
    let alive = true;
    whenSignedOut(() => { if (alive) dropSession(true); });
    const saved = __DEMO__ ? 'demo-token' : getItem('token');
    if (saved) setToken(saved);
    const tasks = [
      Api.config().then((data) => { if (alive) { setConfig({ ...FALLBACK, ...data }); setOnline(true); } }).catch((error) => { if (alive && error.code === 'network') setOnline(false); }),
      saved
        ? Api.me().then((me) => {
          if (!alive) return;
          setUser(me);
          setItem('last_user', me.id);
          setPhoneAuth(APP_API, saved);
          startPush(pushOptions(false));
          claimGuestRepairs();
        }).catch(() => {})
        : Promise.resolve(),
    ];
    Promise.all(tasks).finally(() => { if (alive) setReady(true); });
    return () => { alive = false; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const setLang = useCallback((value) => {
    setLangState(value);
    setItem('lang', value);
    if (typeof document !== 'undefined') document.documentElement.lang = value;
    if (user) Api.updateMe({ language: value }).then(setUser).catch(() => {});
  }, [user]);

  const signIn = useCallback(async ({ token, user: me }) => {
    // Another account on a phone that was still protecting itself for the previous one: that protection ends here.
    const before = getItem('last_user');
    if (before && before !== me.id) {
      setItem('device_id', null);
      deviceIdRef.current = '';
      await clearPhone();
    }
    setItem('last_user', me.id);
    setToken(token);
    setItem('token', token);
    setUser(me);
    if (me.language && me.language !== lang) { setLangState(me.language); setItem('lang', me.language); }
    claimGuestRepairs();
    await setPhoneAuth(APP_API, token);
    startPush(pushOptions(true));
  }, [lang, pushOptions]);

  const signOut = useCallback(async () => {
    await stopPush();
    try { await Api.logout(); } catch { /* signed out on this phone anyway */ }
    dropSession(false);
  }, [dropSession]);

  const refreshUser = useCallback(() => Api.me().then((me) => { setUser(me); return me; }), []);

  const loadCatalog = useCallback(async (force = false) => {
    if (catalog && !force) return catalog;
    const data = await Api.catalog();
    setCatalog(data);
    return data;
  }, [catalog]);

  // The basket: { productId: quantity }. Kept on the phone until the order is placed.
  const saveCart = useCallback((next) => { setCart(next); setJSON('cart', next); }, []);
  const setQty = useCallback((productId, qty) => {
    setCart((current) => {
      const next = { ...current };
      if (qty > 0) next[productId] = qty; else delete next[productId];
      setJSON('cart', next);
      return next;
    });
  }, []);
  const cartCount = useMemo(() => Object.values(cart).reduce((sum, qty) => sum + qty, 0), [cart]);

  // Which protected device this very phone is (set by the Protection screen).
  const setThisDevice = useCallback((deviceId) => {
    deviceIdRef.current = deviceId || '';
    setItem('device_id', deviceId || null);
  }, []);

  const value = useMemo(() => ({
    lang, setLang, t, config, online, user, setUser, ready, signIn, signOut, refreshUser,
    catalog, loadCatalog, cart, setQty, clearCart: () => saveCart({}), cartCount,
    toast, toasts, thisDeviceId: () => deviceIdRef.current, setThisDevice,
    askForNotifications: () => startPush(pushOptions(true)),
  }), [lang, setLang, t, config, online, user, ready, signIn, signOut, refreshUser, catalog, loadCatalog, cart, setQty, saveCart, cartCount, toast, toasts, setThisDevice, pushOptions]);

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}
