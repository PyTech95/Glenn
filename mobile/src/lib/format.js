// Money, dates and small text helpers. Prices arrive from the API in cents.

export function euros(cents, lang = 'pt') {
  const value = (Number(cents || 0) / 100).toFixed(2);
  return lang === 'en' ? `€${value}` : `${value.replace('.', ',')} €`;
}

export function dateTime(iso, lang = 'pt') {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleString(lang === 'en' ? 'en-GB' : 'pt-PT',
      { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  } catch { return ''; }
}

export function dateOnly(iso, lang = 'pt') {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleDateString(lang === 'en' ? 'en-GB' : 'pt-PT', { day: 'numeric', month: 'long', year: 'numeric' });
  } catch { return ''; }
}

// "há 7 minutos" / "7 minutes ago"
export function ago(iso, lang = 'pt') {
  if (!iso) return '';
  const seconds = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000));
  const en = lang === 'en';
  if (seconds < 90) return en ? 'just now' : 'agora mesmo';
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return en ? `${minutes} minutes ago` : `há ${minutes} minutos`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return en ? `${hours} ${hours === 1 ? 'hour' : 'hours'} ago` : `há ${hours} ${hours === 1 ? 'hora' : 'horas'}`;
  const days = Math.round(hours / 24);
  return en ? `${days} ${days === 1 ? 'day' : 'days'} ago` : `há ${days} ${days === 1 ? 'dia' : 'dias'}`;
}

export function mapsLink(latitude, longitude) {
  return `https://www.google.com/maps?q=${latitude},${longitude}`;
}

export const digits = (text) => String(text || '').replace(/\D/g, '');

// The last digit of an IMEI is a check digit (Luhn). Used only to warn about a typing mistake.
export function imeiLooksRight(value) {
  const d = digits(value);
  if (d.length !== 15) return false;
  let sum = 0;
  for (let i = 0; i < 15; i += 1) {
    let n = Number(d[i]);
    if (i % 2 === 1) { n *= 2; if (n > 9) n -= 9; }
    sum += n;
  }
  return sum % 10 === 0;
}

// "Mo-Su 10:00-21:00" (the website's opening_hours) -> is the shop open at this moment, Lisbon time?
export function openNow(openingHours, now = new Date()) {
  if (!openingHours) return null;
  const days = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
  let parts;
  try {
    parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Lisbon', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(now);
  } catch { return null; }
  const pick = (type) => parts.find((p) => p.type === type)?.value || '';
  const today = days.indexOf(pick('weekday').slice(0, 2));
  const minutes = Number(pick('hour')) * 60 + Number(pick('minute'));
  for (const rule of openingHours.split(',').map((r) => r.trim()).filter(Boolean)) {
    const match = rule.match(/^([A-Z][a-z])(?:-([A-Z][a-z]))? (\d\d):(\d\d)-(\d\d):(\d\d)$/);
    if (!match) return null;
    const from = days.indexOf(match[1]);
    const to = match[2] ? days.indexOf(match[2]) : from;
    const inDays = from <= to ? (today >= from && today <= to) : (today >= from || today <= to);
    const start = Number(match[3]) * 60 + Number(match[4]);
    const end = Number(match[5]) * 60 + Number(match[6]);
    if (inDays && minutes >= start && minutes < end) return { open: true, until: `${match[5]}:${match[6]}` };
  }
  return { open: false };
}
