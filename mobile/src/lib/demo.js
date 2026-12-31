// Demo mode: a small pretend backend that lives in memory.
// It answers the same addresses as backend/app_*.py, so every screen can be tried in a
// browser with no server and no account. Nothing is sent anywhere and nothing is kept.
// Only used when the app is built or started with `--mode demo`.

const wait = (ms = 220) => new Promise((resolve) => setTimeout(resolve, ms));
const id = () => Math.random().toString(16).slice(2, 10) + Math.random().toString(16).slice(2, 10);
const now = () => new Date().toISOString();
const minutesAgo = (m) => new Date(Date.now() - m * 60000).toISOString();

// api.js turns these into the same ApiError a real server answer would give.
class DemoError extends Error {
  constructor(status, code, message) { super(message); this.status = status; this.code = code; this.demo = true; }
}
const fail = (status, code, message = '') => { throw new DemoError(status, code, message); };

// A drawn silhouette stands in for a camera photo.
function silhouette(label, colour) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 640"><rect width="480" height="640" fill="${colour}"/>`
    + '<circle cx="240" cy="250" r="88" fill="#e6ecea"/><path d="M92 640c0-120 62-200 148-200s148 80 148 200z" fill="#e6ecea"/>'
    + `<text x="24" y="44" font-family="sans-serif" font-size="22" fill="#fff">${label}</text></svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}

const CATEGORIES = [
  { id: 'capas', name: 'Capas', name_en: 'Cases' },
  { id: 'peliculas', name: 'Películas e vidros', name_en: 'Screen protectors' },
  { id: 'carregadores', name: 'Carregadores', name_en: 'Chargers' },
  { id: 'cabos', name: 'Cabos', name_en: 'Cables' },
  { id: 'audio', name: 'Áudio', name_en: 'Audio' },
  { id: 'suportes', name: 'Suportes', name_en: 'Holders and stands' },
  { id: 'outros', name: 'Outros acessórios', name_en: 'Other accessories' },
];

const product = (category, brand, models, name, name_en, price, description, description_en, extra = {}) => ({
  id: id(), category, brand, models, name, name_en, price_cents: price, compare_at_cents: null, max_qty: 10, images: [],
  color: '', description, description_en, featured: false, ...extra,
});

function seed() {
  const products = [
    product('capas', 'Apple', ['iPhone 15'], 'Capa de silicone para iPhone 15', 'Silicone case for iPhone 15', 1290,
      'Capa de silicone macio com interior em microfibra. Protege os cantos e a câmara.', 'Soft silicone case with a microfibre lining. Protects the corners and the camera.', { featured: true, color: 'Preto' }),
    product('capas', 'Apple', ['iPhone 14', 'iPhone 13'], 'Capa transparente para iPhone 14 / 13', 'Clear case for iPhone 14 / 13', 990,
      'Capa transparente e fina, com cantos reforçados.', 'Thin clear case with reinforced corners.', { compare_at_cents: 1290, color: 'Transparente' }),
    product('capas', 'Samsung', ['Galaxy S24'], 'Capa antichoque para Samsung Galaxy S24', 'Shockproof case for Samsung Galaxy S24', 1490,
      'Capa reforçada com dupla camada para quedas do dia a dia.', 'Reinforced two-layer case for everyday drops.', { color: 'Preto' }),
    product('capas', 'Samsung', ['Galaxy A55', 'Galaxy A54'], 'Capa tipo livro para Samsung Galaxy A55 / A54', 'Wallet case for Samsung Galaxy A55 / A54', 1390,
      'Capa tipo livro com espaço para cartões e fecho magnético.', 'Wallet case with card slots and a magnetic clasp.', { max_qty: 0, color: 'Azul' }),
    product('capas', 'Xiaomi', ['Redmi Note 13'], 'Capa de silicone para Xiaomi Redmi Note 13', 'Silicone case for Xiaomi Redmi Note 13', 990,
      'Capa de silicone flexível, fácil de colocar e retirar.', 'Flexible silicone case, easy to fit and remove.', { color: 'Verde' }),
    product('peliculas', 'Apple', ['iPhone 15', 'iPhone 15 Pro'], 'Película de vidro temperado para iPhone 15', 'Tempered glass screen protector for iPhone 15', 990,
      'Vidro temperado 9H com cantos arredondados.', '9H tempered glass with rounded edges.', { featured: true }),
    product('peliculas', 'Apple', ['iPhone 14', 'iPhone 13'], 'Película de privacidade para iPhone 14 / 13', 'Privacy screen protector for iPhone 14 / 13', 1490,
      'Vidro temperado que escurece o ecrã para quem está ao lado.', 'Tempered glass that darkens the screen for people beside you.'),
    product('peliculas', 'Samsung', ['Galaxy S24'], 'Película de vidro temperado para Samsung Galaxy S24', 'Tempered glass screen protector for Samsung Galaxy S24', 990,
      'Vidro temperado 9H compatível com o leitor de impressões digitais.', '9H tempered glass that works with the fingerprint reader.', { max_qty: 2 }),
    product('peliculas', 'Apple', ['iPhone 15', 'iPhone 15 Plus'], 'Proteção de câmara em vidro para iPhone 15', 'Glass camera lens protector for iPhone 15', 790,
      'Vidro para as lentes da câmara traseira.', 'Glass for the rear camera lenses.'),
    product('carregadores', 'Universal', [], 'Carregador rápido USB-C 20 W', 'USB-C 20 W fast charger', 1490,
      'Carregador de parede USB-C de 20 W. Cabo não incluído.', 'USB-C 20 W wall charger. Cable not included.', { featured: true, color: 'Branco' }),
    product('cabos', 'Universal', [], 'Cabo USB-C para USB-C 1 m', 'USB-C to USB-C cable 1 m', 790,
      'Cabo entrançado de 1 metro para carregamento e dados.', '1 metre braided cable for charging and data.', { color: 'Preto' }),
    product('cabos', 'Apple', [], 'Cabo USB-C para Lightning 1 m', 'USB-C to Lightning cable 1 m', 990,
      'Cabo de 1 metro para iPhone com ficha Lightning.', '1 metre cable for iPhones with a Lightning port.', { color: 'Branco' }),
    product('audio', 'Universal', [], 'Auriculares com fio USB-C', 'USB-C wired earphones', 1290,
      'Auriculares com microfone e comando no cabo.', 'Earphones with a microphone and in-line remote.', { color: 'Branco' }),
    product('suportes', 'Universal', [], 'Suporte de telemóvel para carro', 'Car phone holder', 1290,
      'Suporte para a grelha de ventilação, ajustável a qualquer telemóvel.', 'Air-vent holder that adjusts to any phone.', { color: 'Preto' }),
  ];
  const user = { id: 'demo-user', name: 'Ana Demo', email: 'demo@glenntek.pt', phone: '+351 912 345 678', language: 'pt', marketing_consent: false,
    address: { line1: '', line2: '', postal_code: '', city: '' }, my_brand: 'Apple', my_model: 'iPhone 15', created_at: minutesAgo(60 * 24 * 40) };
  const device = { id: 'demo-device', name: 'Pixel 8 da Ana', platform: 'android', model: 'Google Pixel 8', lock_threshold: 3, siren_on_intruder: true,
    siren_on_sim: true, lost_message: 'Telemóvel perdido. Ligue 912 345 678.', contact_phone: '+351 912 345 678', locked: false, siren_active: false,
    created_at: minutesAgo(60 * 24 * 20), last_seen: minutesAgo(7), last_lat: 38.899, last_lng: -9.0386, last_accuracy: 14, last_located_at: minutesAgo(7),
    last_battery: 76, protection_ready: true, app_version: '1.0.0', os: 'Android 15', has_push: true,
    imei: '356938035643809', imei2: '', serial: '', purchase_date: '2026-03-14', purchase_store: 'Glenntek Alverca', passport_notes: '' };
  const events = [
    { id: 'demo-event-1', device_id: device.id, device_name: device.name, attempt_count: 3, source: 'unlock', latitude: 38.9012, longitude: -9.0351,
      has_photo: true, has_photo_back: true, triggered_lock: true, created_at: minutesAgo(60 * 51) },
    { id: 'demo-event-2', device_id: device.id, device_name: device.name, attempt_count: 4, source: 'unlock', latitude: 38.9012, longitude: -9.0351,
      has_photo: true, has_photo_back: false, triggered_lock: true, created_at: minutesAgo(60 * 24 * 9) },
  ];
  const order = { id: 'demo-order-1', number: 'GT-1012', status: 'ready', fulfilment: 'pickup', currency: 'EUR', payment_method: 'store', payment_status: 'pending',
    items: [{ product_id: products[5].id, qty: 1, name: products[5].name, name_en: products[5].name_en, price_cents: 990, image: '' },
      { product_id: products[0].id, qty: 1, name: products[0].name, name_en: products[0].name_en, price_cents: 1290, image: '' }],
    subtotal_cents: 2280, delivery_cents: 0, total_cents: 2280, address: null, contact: { name: user.name, phone: user.phone, email: user.email },
    notes: '', language: 'pt', history: [{ status: 'new', at: minutesAgo(60 * 26) }, { status: 'confirmed', at: minutesAgo(60 * 25) }, { status: 'ready', at: minutesAgo(60 * 3) }],
    created_at: minutesAgo(60 * 26), updated_at: minutesAgo(60 * 3) };
  const repair = { id: 'a1b2c3d4-demo', reference: 'A1B2C3D4', device: 'iPhone', brand: 'Apple', model: 'iPhone 13', issue: 'Ecrã',
    description: 'Caiu e o vidro partiu no canto.', status: 'in_repair', created_at: minutesAgo(60 * 30), updated_at: minutesAgo(50),
    history: [{ status: 'new', at: minutesAgo(60 * 30) }, { status: 'contacted', at: minutesAgo(60 * 29) }, { status: 'quote_sent', at: minutesAgo(60 * 28) },
      { status: 'booked', at: minutesAgo(60 * 22) }, { status: 'in_repair', at: minutesAgo(50) }] };
  const repairBefore = { id: 'e5f6a7b8-demo', reference: 'E5F6A7B8', device: 'Portátil', brand: 'Lenovo', model: 'IdeaPad 3', issue: 'Software',
    description: 'Demora muito a arrancar.', status: 'completed', created_at: minutesAgo(60 * 24 * 40), updated_at: minutesAgo(60 * 24 * 36),
    history: [{ status: 'new', at: minutesAgo(60 * 24 * 40) }, { status: 'quote_sent', at: minutesAgo(60 * 24 * 39) }, { status: 'booked', at: minutesAgo(60 * 24 * 38) },
      { status: 'in_repair', at: minutesAgo(60 * 24 * 38 - 90) }, { status: 'ready', at: minutesAgo(60 * 24 * 37) }, { status: 'completed', at: minutesAgo(60 * 24 * 36) }] };
  return {
    signedIn: true, password: 'glenntek-demo', user, products, orders: [order], repairs: [repair, repairBefore], guestRepairs: [], devices: [device], events,
    theft: [{ id: 'demo-theft-1', device_id: device.id, device_name: device.name, type: 'sim_removed', latitude: 38.9012, longitude: -9.0351, created_at: minutesAgo(60 * 24 * 9 - 40) }],
    contacts: [{ id: 'demo-contact-1', name: 'Rui (irmão)', email: 'rui@example.com', phone: '', created_at: minutesAgo(60 * 24 * 19) }],
    orderSeq: 1012,
  };
}

// Created on first use. The PURE mark tells the bundler that making this object does nothing by itself, so the
// real app (where demo mode is off and nothing here is used) is built without any of this file.
let store = null;
const db = /* @__PURE__ */ new Proxy({}, {
  get: (_, key) => { store = store || seed(); return store[key]; },
  set: (_, key, value) => { store = store || seed(); store[key] = value; return true; },
});
export const resetDemo = () => { store = seed(); };

const CONFIG = {
  store: { name: 'Glenntek', address: 'Avenida Cidade de Alverca 52, 2615-140 Alverca do Ribatejo', phone: '+351 928 489 086', whatsapp: '', email: '',
    hours: 'Todos os dias, das 10h00 às 21h00', hours_en: 'Every day, 10:00 to 21:00', opening_hours: 'Mo-Su 10:00-21:00',
    maps_url: 'https://www.google.com/maps/search/?api=1&query=Glenntek%20Alverca', lat: 38.899, lon: -9.0386 },
  shop: { enabled: true, pickup_enabled: true, delivery_enabled: false, delivery_fee_cents: 0, free_delivery_from_cents: 0,
    pickup_note: 'Pagamento na loja, no levantamento.', pickup_note_en: 'Pay in the shop when you collect.',
    delivery_note: 'A loja contacta-o para combinar o pagamento e a entrega.', delivery_note_en: 'The shop contacts you to arrange payment and delivery.' },
  features: { push: true, password_reset: true, theft_protection: true },
  legal: { privacy_url: 'https://glenntek.pt/privacidade/', terms_url: 'https://glenntek.pt/termos/', website: 'https://glenntek.pt' },
  app: { latest_version: '1.0.0', min_version: '1.0.0', download_url: '' },
};

const SITE = { pages: [
  { kind: 'blog', slug: 'blog/telemovel-caiu-na-agua', title: 'O telemóvel caiu na água. E agora?', title_en: 'Dropped your phone in water. What now?', created_at: '2026-12-10T09:00:00+00:00' },
  { kind: 'blog', slug: 'blog/quando-substituir-bateria-iphone', title: 'Quando deve substituir a bateria do iPhone?', title_en: 'When should you replace your iPhone battery?', created_at: '2026-12-03T09:00:00+00:00' },
  { kind: 'blog', slug: 'blog/macbook-nao-liga', title: 'O MacBook não liga: por onde começar?', title_en: 'MacBook will not turn on: where to start?', created_at: '2026-11-26T09:00:00+00:00' },
] };

function needUser(token) {
  if (!token || !db.signedIn) fail(401, 'auth_required');
  return db.user;
}

function catalog() {
  const counts = {};
  db.products.forEach((p) => { counts[p.category] = (counts[p.category] || 0) + 1; });
  const sorted = [...db.products].sort((a, b) => Number(b.featured) - Number(a.featured) || a.name.localeCompare(b.name));
  return { categories: CATEGORIES.map((c) => ({ ...c, count: counts[c.id] || 0 })), brands: [...new Set(db.products.map((p) => p.brand))].sort(),
    products: sorted, max_qty: 10 };
}

const state = (d) => ({ locked: d.locked, siren_active: d.siren_active, lock_now: false, lost_message: d.lost_message, contact_phone: d.contact_phone,
  threshold: d.lock_threshold, siren_on_intruder: d.siren_on_intruder });

function device(deviceId) {
  const found = db.devices.find((d) => d.id === deviceId);
  if (!found) fail(404, 'device_not_found');
  return found;
}

const routes = [
  ['GET', /^\/app\/config$/, () => CONFIG],
  ['GET', /^\/site$/, () => SITE],

  ['POST', /^\/app\/auth\/(register|login)$/, (m, body) => {
    if (m[1] === 'register') {
      if (!body.consent) fail(422, 'consent_required');
      db.user = { ...db.user, name: body.name, email: String(body.email).toLowerCase(), phone: body.phone || '', language: body.language || 'pt' };
      db.password = body.password;
    }
    db.signedIn = true;
    return { token: 'demo-token', user: db.user };
  }],
  ['POST', /^\/app\/auth\/logout$/, () => { db.signedIn = false; return { ok: true }; }],
  ['POST', /^\/app\/auth\/forgot$/, () => ({ ok: true })],
  ['POST', /^\/app\/auth\/reset$/, (m, body) => {
    if (body.code !== '123456') fail(400, 'bad_code');
    db.signedIn = true;
    return { token: 'demo-token', user: db.user };
  }],
  ['GET', /^\/app\/me$/, (m, body, token) => needUser(token)],
  ['PATCH', /^\/app\/me$/, (m, body, token) => { needUser(token); db.user = { ...db.user, ...body }; return db.user; }],
  ['POST', /^\/app\/me\/password$/, (m, body, token) => { needUser(token); return { ok: true }; }],
  ['POST', /^\/app\/me\/confirm$/, (m, body, token) => { needUser(token); return { ok: true }; }],
  ['POST', /^\/app\/me\/delete$/, (m, body, token) => { needUser(token); resetDemo(); db.signedIn = false; return { ok: true }; }],

  ['GET', /^\/app\/shop\/catalog$/, () => catalog()],
  ['GET', /^\/app\/shop\/orders$/, (m, body, token) => { needUser(token); return { items: db.orders }; }],
  ['GET', /^\/app\/shop\/orders\/([^/]+)$/, (m, body, token) => {
    needUser(token);
    return db.orders.find((o) => o.id === m[1]) || fail(404, 'not_found');
  }],
  ['POST', /^\/app\/shop\/orders$/, (m, body, token) => {
    needUser(token);
    const items = body.items.map((line) => {
      const p = db.products.find((x) => x.id === line.product_id);
      if (!p) fail(409, 'unavailable');
      if (p.max_qty < line.qty) fail(409, 'out_of_stock');
      p.max_qty -= line.qty;
      return { product_id: p.id, qty: line.qty, name: p.name, name_en: p.name_en, price_cents: p.price_cents, image: p.images[0] || '' };
    });
    const subtotal = items.reduce((sum, i) => sum + i.price_cents * i.qty, 0);
    db.orderSeq += 1;
    const order = { id: id(), number: `GT-${db.orderSeq}`, status: 'new', fulfilment: body.fulfilment || 'pickup', currency: 'EUR', payment_method: 'store',
      payment_status: 'pending', items, subtotal_cents: subtotal, delivery_cents: 0, total_cents: subtotal, address: body.address || null,
      contact: { name: body.name, phone: body.phone, email: db.user.email }, notes: body.notes || '', language: body.language || 'pt',
      history: [{ status: 'new', at: now() }], created_at: now(), updated_at: now() };
    db.orders.unshift(order);
    return order;
  }],
  ['POST', /^\/app\/shop\/orders\/([^/]+)\/cancel$/, (m, body, token) => {
    needUser(token);
    const order = db.orders.find((o) => o.id === m[1]);
    if (!order || order.status !== 'new') fail(409, 'cannot_cancel');
    order.status = 'cancelled';
    order.history.push({ status: 'cancelled', at: now() });
    return order;
  }],

  ['POST', /^\/app\/repairs$/, (m, body) => {
    const repairId = `${id()}-demo`;
    const repair = { id: repairId, reference: repairId.slice(0, 8).toUpperCase(), device: body.device, brand: body.brand || '', model: body.model || '',
      issue: body.issue, description: body.description || '', status: 'new', created_at: now(), updated_at: now(), history: [{ status: 'new', at: now() }] };
    if (db.signedIn) db.repairs.unshift(repair); else db.guestRepairs.push(repair);
    return { id: repairId, reference: repair.reference, status: 'received' };
  }],
  ['GET', /^\/app\/repairs$/, (m, body, token) => { needUser(token); return { items: db.repairs }; }],
  ['POST', /^\/app\/repairs\/claim$/, (m, body, token) => {
    needUser(token);
    const mine = db.guestRepairs.filter((repair) => (body.ids || []).includes(repair.id));
    db.guestRepairs = db.guestRepairs.filter((repair) => !mine.includes(repair));
    db.repairs.unshift(...mine);
    return { claimed: mine.length };
  }],
  ['GET', /^\/app\/repairs\/([^/]+)$/, (m, body, token) => {
    needUser(token);
    const repair = db.repairs.find((item) => item.id === decodeURIComponent(m[1]));
    if (!repair) fail(404, 'repair_not_found');
    return repair;
  }],

  ['GET', /^\/app\/protection$/, (m, body, token) => {
    needUser(token);
    return { devices: db.devices, events: db.events, theft_events: db.theft, contacts: db.contacts, push: true, mail: true,
      limits: { devices: 5, contacts: 5, keep_days: 90, view_days: 30 } };
  }],
  ['POST', /^\/app\/devices$/, (m, body, token) => {
    needUser(token);
    if (!body.consent) fail(422, 'consent_required');
    if (db.devices.length >= 5) fail(409, 'too_many_devices');
    const created = { id: id(), platform: 'android', model: '', lock_threshold: 3, siren_on_intruder: true, siren_on_sim: true, lost_message: '', contact_phone: '',
      imei: '', imei2: '', serial: '', purchase_date: '', purchase_store: '', passport_notes: '', ...body, locked: false, siren_active: false,
      created_at: now(), last_seen: now(), last_lat: null, last_lng: null, last_located_at: null, last_battery: null, protection_ready: false, has_push: true };
    delete created.consent;
    db.devices.unshift(created);
    return created;
  }],
  ['PUT', /^\/app\/devices\/([^/]+)$/, (m, body, token) => { needUser(token); const d = device(m[1]); Object.assign(d, body); delete d.consent; return d; }],
  ['DELETE', /^\/app\/devices\/([^/]+)$/, (m, body, token) => {
    needUser(token);
    db.devices = db.devices.filter((d) => d.id !== m[1]);
    db.events = db.events.filter((e) => e.device_id !== m[1]);
    db.theft = db.theft.filter((e) => e.device_id !== m[1]);
    return { ok: true };
  }],
  ['POST', /^\/app\/devices\/([^/]+)\/siren$/, (m, body, token) => { needUser(token); const d = device(m[1]); d.siren_active = !!body.active; return { device: d, push_sent: true }; }],
  ['POST', /^\/app\/devices\/([^/]+)\/lock$/, (m, body, token) => {
    needUser(token);
    const d = device(m[1]);
    if (d.platform === 'ios') fail(409, 'not_supported');
    d.locked = true;
    return { device: d, push_sent: true };
  }],
  ['POST', /^\/app\/devices\/([^/]+)\/lost$/, (m, body, token) => {
    needUser(token);
    const d = device(m[1]);
    if (!d.locked) db.theft.unshift({ id: id(), device_id: d.id, device_name: d.name, type: 'lost', latitude: d.last_lat, longitude: d.last_lng, created_at: now() });
    d.locked = true;
    return { device: d, push_sent: true };
  }],
  ['POST', /^\/app\/devices\/([^/]+)\/recover$/, (m, body, token) => { needUser(token); const d = device(m[1]); d.locked = false; d.siren_active = false; return { device: d, push_sent: true }; }],
  ['POST', /^\/app\/devices\/([^/]+)\/locate$/, (m, body, token) => {
    needUser(token);
    const d = device(m[1]);
    d.last_seen = now(); d.last_located_at = now(); d.last_lat = 38.899 + (Math.random() - 0.5) / 400; d.last_lng = -9.0386 + (Math.random() - 0.5) / 400;
    return { push_sent: true };
  }],
  ['POST', /^\/app\/devices\/([^/]+)\/ping$/, (m, body, token) => {
    needUser(token);
    const d = device(m[1]);
    d.last_seen = now();
    if (body.latitude != null) { d.last_lat = body.latitude; d.last_lng = body.longitude; d.last_located_at = now(); }
    if (body.battery != null) d.last_battery = body.battery;
    if (body.protection_ready != null) d.protection_ready = body.protection_ready;
    if (body.siren_stopped) d.siren_active = false;
    return { state: state(d) };
  }],
  ['POST', /^\/app\/devices\/([^/]+)\/theft-event$/, (m, body, token) => {
    needUser(token);
    const d = device(m[1]);
    if (body.type === 'alarm' || body.type === 'sim_removed') { d.locked = true; d.siren_active = true; }
    db.theft.unshift({ id: id(), device_id: d.id, device_name: d.name, type: body.type, latitude: body.latitude ?? d.last_lat, longitude: body.longitude ?? d.last_lng, created_at: now() });
    return { id: id(), type: body.type, state: state(d) };
  }],
  ['POST', /^\/app\/devices\/([^/]+)\/intruder$/, (m, body, token) => {
    needUser(token);
    const d = device(m[1]);
    const event = { id: id(), device_id: d.id, device_name: d.name, attempt_count: body.attempt_count || 1, source: body.source || 'unlock',
      latitude: d.last_lat, longitude: d.last_lng, has_photo: true, has_photo_back: true, triggered_lock: false, created_at: now() };
    db.events.unshift(event);
    return { event, state: state(d) };
  }],
  ['GET', /^\/app\/intruder-events\/([^/]+)\/photo\/(front|back)$/, (m) => (
    m[2] === 'front' ? silhouette('câmara frontal (demo)', '#344e5c') : silhouette('câmara traseira (demo)', '#60543c'))],
  ['DELETE', /^\/app\/intruder-events\/([^/]+)$/, (m, body, token) => { needUser(token); db.events = db.events.filter((e) => e.id !== m[1]); return { ok: true }; }],
  ['POST', /^\/app\/contacts$/, (m, body, token) => {
    needUser(token);
    if (db.contacts.length >= 5) fail(409, 'too_many_contacts');
    if (db.contacts.some((c) => c.email === String(body.email).toLowerCase())) fail(409, 'contact_exists');
    const contact = { id: id(), name: body.name, email: String(body.email).toLowerCase(), phone: body.phone || '', created_at: now() };
    db.contacts.push(contact);
    return contact;
  }],
  ['DELETE', /^\/app\/contacts\/([^/]+)$/, (m, body, token) => { needUser(token); db.contacts = db.contacts.filter((c) => c.id !== m[1]); return { ok: true }; }],
  ['POST', /^\/app\/push\/(register|unregister)$/, () => ({ ok: true, push: true })],
];

// Used by the simulated phone (native.js) when "Test capture" is pressed in the demo.
export function demoAddCapture(deviceId) {
  const d = db.devices.find((x) => x.id === deviceId);
  if (!d) return;
  db.events.unshift({ id: id(), device_id: d.id, device_name: d.name, attempt_count: d.lock_threshold, source: 'test', latitude: d.last_lat ?? 38.899,
    longitude: d.last_lng ?? -9.0386, has_photo: true, has_photo_back: true, triggered_lock: false, created_at: now() });
}

export async function demoRequest(method, path, body, token) {
  await wait();
  const clean = path.split('?')[0];
  for (const [verb, pattern, handler] of routes) {
    const match = verb === method ? clean.match(pattern) : null;
    if (match) {
      return JSON.parse(JSON.stringify(handler(match, body || {}, token)));
    }
  }
  throw new DemoError(404, 'not_found', `demo: ${method} ${path}`);
}
