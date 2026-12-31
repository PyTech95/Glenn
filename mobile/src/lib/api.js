// Every call the app makes to the Glenntek backend (backend/app_*.py), in one place.
// In demo mode (npm run dev:demo) nothing leaves the phone: demo.js answers instead.
import { demoRequest } from './demo.js';

const BASE = String(import.meta.env.VITE_API_URL || 'https://glenntek.pt').replace(/\/+$/, '');
export const API_ROOT = `${BASE}/api`;
export const APP_API = `${API_ROOT}/app`;   // the address the phone's own protection service reports to
export const SITE = BASE;

let token = null;
let onSignedOut = () => {};
export const setToken = (value) => { token = value || null; };
export const getToken = () => token;
export const whenSignedOut = (fn) => { onSignedOut = fn; };

export class ApiError extends Error {
  constructor(status, code, message, detail) {
    super(message || code || 'error');
    this.status = status;
    this.code = code;
    this.detail = detail;
  }
}

function readError(status, data) {
  const detail = data && data.detail;
  if (detail && typeof detail === 'object' && !Array.isArray(detail)) return new ApiError(status, detail.code || 'error', detail.message || '', detail);
  if (Array.isArray(detail)) {
    const text = detail.map((d) => String(d.msg || '').replace('Value error, ', '')).filter(Boolean).join('. ');
    return new ApiError(status, 'invalid', text, detail);
  }
  if (typeof detail === 'string') return new ApiError(status, status === 429 ? 'too_many' : 'error', detail);
  return new ApiError(status, status === 413 ? 'too_large' : 'error', '');
}

async function request(method, path, body, options = {}) {
  if (__DEMO__) {
    try {
      return await demoRequest(method, path, body, token);
    } catch (error) {
      if (error && error.demo) throw new ApiError(error.status, error.code, error.message);
      throw error;
    }
  }
  const headers = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (token && options.auth !== false) headers.Authorization = `Bearer ${token}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), options.timeout || 20000);
  let response;
  try {
    response = await fetch(API_ROOT + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: controller.signal });
  } catch {
    throw new ApiError(0, 'network', '');
  } finally {
    clearTimeout(timer);
  }
  if (options.blob && response.ok) return response.blob();
  let data = null;
  try { data = await response.json(); } catch { /* no body */ }
  if (!response.ok) {
    const error = readError(response.status, data);
    if (response.status === 401 && token && error.code === 'auth_required') onSignedOut();
    throw error;
  }
  return data;
}

const get = (path, options) => request('GET', path, undefined, options);
const post = (path, body = {}, options) => request('POST', path, body, options);

// Pictures come as "/api/media/…"; the app needs the full address.
export function mediaUrl(path) {
  if (!path) return '';
  return /^(https?:|data:|blob:)/.test(path) ? path : BASE + path;
}

export const Api = {
  config: () => get('/app/config', { auth: false }),
  site: () => get('/site', { auth: false, timeout: 25000 }),

  register: (body) => post('/app/auth/register', body, { auth: false }),
  login: (body) => post('/app/auth/login', body, { auth: false }),
  logout: () => post('/app/auth/logout'),
  forgot: (email) => post('/app/auth/forgot', { email }, { auth: false }),
  reset: (body) => post('/app/auth/reset', body, { auth: false }),
  me: () => get('/app/me'),
  updateMe: (body) => request('PATCH', '/app/me', body),
  changePassword: (body) => post('/app/me/password', body),
  deleteAccount: (password) => post('/app/me/delete', { password }),
  confirmPassword: (password) => post('/app/me/confirm', { password }),

  catalog: () => get('/app/shop/catalog', { auth: false }),
  createOrder: (body) => post('/app/shop/orders', body),
  orders: () => get('/app/shop/orders'),
  order: (id) => get(`/app/shop/orders/${id}`),
  cancelOrder: (id) => post(`/app/shop/orders/${id}/cancel`),

  createRepair: (body) => post('/app/repairs', body),
  repairs: () => get('/app/repairs'),
  repair: (id) => get(`/app/repairs/${encodeURIComponent(id)}`),
  claimRepairs: (ids) => post('/app/repairs/claim', { ids }),

  protection: () => get('/app/protection'),
  addDevice: (body) => post('/app/devices', body),
  updateDevice: (id, body) => request('PUT', `/app/devices/${id}`, body),
  removeDevice: (id) => request('DELETE', `/app/devices/${id}`),
  siren: (id, active) => post(`/app/devices/${id}/siren`, { active }),
  lock: (id) => post(`/app/devices/${id}/lock`),
  markLost: (id) => post(`/app/devices/${id}/lost`),
  recover: (id) => post(`/app/devices/${id}/recover`),
  locate: (id) => post(`/app/devices/${id}/locate`),
  ping: (id, body) => post(`/app/devices/${id}/ping`, body),
  theftEvent: (id, body) => post(`/app/devices/${id}/theft-event`, body),
  deleteEvent: (id) => request('DELETE', `/app/intruder-events/${id}`),
  addContact: (body) => post('/app/contacts', body),
  removeContact: (id) => request('DELETE', `/app/contacts/${id}`),
  // A private photo: fetched with the account's token and handed to <img> as a local address.
  eventPhoto: async (id, side) => {
    const blob = await get(`/app/intruder-events/${id}/photo/${side}`, { blob: true });
    return typeof blob === 'string' ? blob : URL.createObjectURL(blob);
  },

  registerPush: (body) => post('/app/push/register', body),
  unregisterPush: (body) => post('/app/push/unregister', body),
};

// The words shown for an error. `t(pt, en)` picks the language.
export function errorText(error, t) {
  const known = {
    network: t('Sem ligação à internet. Verifique a rede e tente de novo.', 'No internet connection. Check your network and try again.'),
    auth_required: t('Inicie sessão para continuar.', 'Sign in to continue.'),
    bad_credentials: t('Email ou palavra-passe incorretos.', 'Wrong email or password.'),
    wrong_password: t('A palavra-passe não está correta.', 'That password is not right.'),
    email_taken: t('Já existe uma conta com este email. Inicie sessão.', 'There is already an account with this email. Sign in instead.'),
    too_many: t('Demasiadas tentativas. Aguarde alguns minutos.', 'Too many attempts. Wait a few minutes.'),
    bad_code: t('Código inválido ou expirado. Peça um novo.', 'That code is wrong or has expired. Ask for a new one.'),
    mail_unavailable: t('A recuperação por email não está disponível. Contacte a loja.', 'Password recovery by email is not available. Contact the shop.'),
    consent_required: t('É necessário aceitar para continuar.', 'You need to accept to continue.'),
    shop_closed: t('A loja online está fechada de momento.', 'The online shop is closed at the moment.'),
    out_of_stock: t('Um dos produtos esgotou entretanto. Reveja o carrinho.', 'One of the products has just sold out. Check your basket.'),
    unavailable: t('Um dos produtos já não está disponível. Reveja o carrinho.', 'One of the products is no longer available. Check your basket.'),
    delivery_off: t('A entrega ao domicílio não está disponível.', 'Home delivery is not available.'),
    pickup_off: t('O levantamento na loja não está disponível.', 'Collection at the shop is not available.'),
    address_required: t('Indique a morada completa para a entrega.', 'Enter the full address for delivery.'),
    cannot_cancel: t('Esta encomenda já não pode ser cancelada na app. Contacte a loja.', 'This order can no longer be cancelled in the app. Contact the shop.'),
    too_many_devices: t('Já tem o número máximo de dispositivos. Remova um para adicionar outro.', 'You already have the maximum number of devices. Remove one to add another.'),
    too_many_contacts: t('Já tem o número máximo de contactos de confiança.', 'You already have the maximum number of trusted contacts.'),
    contact_exists: t('Este contacto já está na lista.', 'This contact is already on the list.'),
    not_supported: t('Um iPhone só pode ser bloqueado pela Apple, em icloud.com/find.', 'An iPhone can only be locked by Apple, at icloud.com/find.'),
    device_not_found: t('Este dispositivo já não existe na sua conta.', 'This device is no longer in your account.'),
    repair_not_found: t('Este pedido não está na sua conta.', 'This request is not in your account.'),
    too_large: t('O pedido é demasiado grande.', 'The request is too large.'),
  };
  if (error instanceof ApiError) {
    if (known[error.code]) return known[error.code];
    if (error.message && error.code === 'invalid') return error.message;
    if (error.message) return error.message;
  }
  return t('Não foi possível concluir. Tente novamente.', 'Something went wrong. Please try again.');
}
