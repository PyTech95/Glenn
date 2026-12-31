// Theft protection: this phone's own protection, the customer's devices, the captures, the trusted contacts.
import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { App as PhoneApp } from '@capacitor/app';
import { BatteryMedium, BellRing, Camera, CardSim, Check, ChevronRight, Circle, CircleCheck, Hand, ListChecks, MapPin, Plus, Power, ShieldAlert, ShieldCheck, Smartphone, Trash2, TriangleAlert, UserRound } from 'lucide-react';
import { Api, APP_API, errorText, getToken } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { ago, dateTime, mapsLink } from '../lib/format.js';
import {
  hasPhoneFeatures, isNative, onDemoPlatform, openAppSettings, openDeviceAdmin, openFullScreenSettings, openOverlaySettings, phoneProtected, phoneStatus,
  pingNow, platform, requestAlwaysLocation, requestBatteryUnrestricted, requestNotifications, requestPhonePermissions, setPhoneAuth, setPhoneConfig, setupSteps, testCapture,
} from '../lib/native.js';
import { linkPushToDevice } from '../lib/push.js';
import { Card, Check2, Field, Loading, Notice, SectionTitle, Sheet, Spinner } from '../components/ui.jsx';

// The phone's own state, read again whenever the app comes back to the front (the person may have just changed a setting).
export function usePhone() {
  const [status, setStatus] = useState(null);
  const refresh = useCallback(() => phoneStatus().then((value) => { setStatus(value); return value; }), []);
  useEffect(() => {
    refresh();
    const onVisible = () => { if (document.visibilityState === 'visible') refresh(); };
    document.addEventListener('visibilitychange', onVisible);
    const offDemo = __DEMO__ ? onDemoPlatform(refresh) : () => {};
    let handle;
    if (isNative()) PhoneApp.addListener('resume', refresh).then((h) => { handle = h; });
    return () => { document.removeEventListener('visibilitychange', onVisible); offDemo(); if (handle) handle.remove(); };
  }, [refresh]);
  return [status, refresh];
}

export function eventTitle(kind, t) {
  return {
    sim_removed: t('Cartão SIM retirado', 'SIM card removed'),
    power_off: t('Telemóvel desligado', 'Phone switched off'),
    device_booted: t('Telemóvel voltou a ligar', 'Phone switched on again'),
    alarm: t('Alarme de movimento', 'Movement alarm'),
    lost: t('Marcado como perdido', 'Marked as lost'),
  }[kind] || kind;
}
const EVENT_ICON = { sim_removed: CardSim, power_off: Power, device_booted: Power, alarm: Hand };

function Photo({ eventId, side, onOpen }) {
  const { t } = useApp();
  const [src, setSrc] = useState('');
  useEffect(() => {
    let alive = true;
    let made = '';
    Api.eventPhoto(eventId, side).then((url) => { made = url; if (alive) setSrc(url); }).catch(() => {});
    return () => { alive = false; if (made.startsWith('blob:')) URL.revokeObjectURL(made); };
  }, [eventId, side]);
  return (
    <button type="button" onClick={() => src && onOpen(src)} className="relative h-24 w-[4.5rem] shrink-0 overflow-hidden rounded-xl bg-bench" data-testid={`capture-photo-${side}`}
      aria-label={side === 'front' ? t('Fotografia da câmara frontal', 'Front camera photo') : t('Fotografia da câmara traseira', 'Back camera photo')}>
      {src ? <img src={src} alt="" className="h-full w-full object-cover" /> : <span className="grid h-full place-items-center text-mute"><Camera size={20} /></span>}
      <span className="absolute inset-x-0 bottom-0 bg-ink/60 py-0.5 text-center text-[10px] font-semibold text-white">{side === 'front' ? t('Frontal', 'Front') : t('Traseira', 'Back')}</span>
    </button>
  );
}

function Capture({ event, onOpen, onDelete }) {
  const { t, lang } = useApp();
  const what = event.source === 'test' ? t('Teste de captura', 'Test capture')
    : event.source === 'trail' ? t('Captura durante o alerta', 'Capture during the alert')
      : event.source === 'sim' ? t('Captura ao retirar o SIM', 'Capture when the SIM was removed')
        : t(`${event.attempt_count} códigos errados`, `${event.attempt_count} wrong codes`);
  return (
    <li className="flex gap-3 py-3.5" data-testid={`capture-${event.id}`}>
      <div className="flex gap-1.5">
        {event.has_photo && <Photo eventId={event.id} side="front" onOpen={onOpen} />}
        {event.has_photo_back && <Photo eventId={event.id} side="back" onOpen={onOpen} />}
        {!event.has_photo && !event.has_photo_back && <span className="grid h-24 w-[4.5rem] place-items-center rounded-xl bg-bench text-mute"><Camera size={20} /></span>}
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-base font-bold leading-tight">{what}</p>
        <p className="text-sm text-mute">{event.device_name}</p>
        <p className="text-sm text-mute">{dateTime(event.created_at, lang)}</p>
        <div className="mt-1 flex items-center gap-3">
          {event.latitude != null && <a href={mapsLink(event.latitude, event.longitude)} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-sm font-bold text-teal"><MapPin size={15} />{t('Ver no mapa', 'Open map')}</a>}
          <button type="button" className="ml-auto grid h-9 w-9 place-items-center rounded-full text-mute active:bg-bench" onClick={() => onDelete(event)} aria-label={t('Apagar captura', 'Delete capture')} data-testid={`capture-delete-${event.id}`}><Trash2 size={17} /></button>
        </div>
      </div>
    </li>
  );
}

// What switching protection on means, said before anything is collected.
function ConsentSheet({ open, onClose, onAccept, busy, ios }) {
  const { t } = useApp();
  const [agree, setAgree] = useState(false);
  useEffect(() => { if (open) setAgree(false); }, [open]);
  const points = ios ? [
    t('Regista onde está o iPhone e envia essa localização para a sua conta Glenntek, também com a app fechada se o permitir.', 'Records where the iPhone is and sends that location to your Glenntek account, also with the app closed if you allow it.'),
    t('Quando o marcar como perdido, os seus contactos de confiança recebem a última localização por email. Também pode fazer o iPhone tocar um alerta forte.', 'When you mark it as lost, your trusted contacts receive its last location by email. You can also make the iPhone sound a loud alert.'),
    t('A Apple não deixa nenhuma app fotografar quem erra o código nem bloquear o iPhone. Para isso use o Encontrar (Find My) da Apple.', 'Apple lets no app photograph someone who gets the passcode wrong, or lock the iPhone. Use Apple\u2019s Find My for that.'),
  ] : [
    t('Tira uma fotografia com a câmara frontal e outra com a traseira quando alguém errar o código de desbloqueio várias vezes.', 'Takes a photo with the front camera and one with the back camera when someone gets the unlock code wrong several times.'),
    t('Regista onde está o telemóvel nesses momentos, quando o cartão SIM é retirado e quando o marcar como perdido, também com a app fechada ou sem estar a ser usada.', 'Records where the phone is at those moments, when the SIM card is removed and when you mark it as lost, also when the app is closed or not in use.'),
    t('Envia as fotografias e a localização para a sua conta Glenntek e, por email, para os contactos de confiança que indicar.', 'Sends the photos and the location to your Glenntek account and, by email, to the trusted contacts you name.'),
  ];
  return (
    <Sheet open={open} onClose={onClose} title={t('Antes de ativar', 'Before you switch it on')}
      footer={<button type="button" className="btn btn-primary btn-block" disabled={!agree || busy} onClick={onAccept} data-testid="consent-accept">{busy ? <Spinner /> : t('Ativar a proteção', 'Switch protection on')}</button>}>
      <p className="mb-3 text-mute">{t('Com a proteção ligada, a app:', 'With protection on, the app:')}</p>
      <ul className="space-y-3">
        {points.map((point) => <li key={point} className="flex gap-3 text-base leading-snug"><Check size={19} className="mt-0.5 shrink-0 text-teal" strokeWidth={3} />{point}</li>)}
      </ul>
      <p className="my-4 rounded-2xl bg-bench px-4 py-3 text-sm text-mute">{t('As fotografias e localizações são suas: a loja não as vê. São apagadas ao fim de 90 dias e pode desligar a proteção quando quiser.', 'The photos and locations are yours: the shop cannot see them. They are deleted after 90 days and you can switch protection off whenever you like.')}</p>
      <Check2 checked={agree} onChange={setAgree} testId="consent-check">{t('Compreendo e aceito.', 'I understand and agree.')}</Check2>
    </Sheet>
  );
}

function ThisPhone({ status, refresh, devices, reload }) {
  const { t, lang, toast, setThisDevice, askForNotifications } = useApp();
  const navigate = useNavigate();
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState('');
  const ios = status.platform === 'ios';
  const bound = devices.find((d) => d.id === status.device_id);
  const steps = setupSteps(status, t);
  const ready = phoneProtected(status) && !!bound;

  // The phone keeps its own copy of the settings; bring it in line with the account.
  useEffect(() => {
    if (status.device_id && !bound) {
      // The device was removed from the account on another phone: stop protecting under its name.
      setPhoneConfig({ device_id: '', enabled: false }).then(refresh);
      setThisDevice('');
      return;
    }
    if (bound) {
      setPhoneAuth(APP_API, getToken());
      setPhoneConfig({ device_id: bound.id, enabled: true, threshold: bound.lock_threshold, siren_on_intruder: bound.siren_on_intruder, siren_on_sim: bound.siren_on_sim,
        lost_message: bound.lost_message || '', contact_phone: bound.contact_phone || '', lang });
      setThisDevice(bound.id);
      linkPushToDevice(bound.id);
      pingNow();
    }
  }, [bound?.id, bound?.lock_threshold, bound?.siren_on_intruder, bound?.siren_on_sim, bound?.lost_message, bound?.contact_phone, lang]); // eslint-disable-line react-hooks/exhaustive-deps

  const activate = async () => {
    setBusy('activate');
    try {
      const name = status.model ? `${status.manufacturer && !status.model.startsWith(status.manufacturer) ? `${status.manufacturer} ` : ''}${status.model}` : (ios ? 'iPhone' : t('O meu telemóvel', 'My phone'));
      const device = await Api.addDevice({ name: name.slice(0, 60), platform: ios ? 'ios' : 'android', model: (status.model || '').slice(0, 80), consent: true });
      await setPhoneAuth(APP_API, getToken());
      // device_key: the phone's own key for its reports, given this once (they go on after a password change).
      await setPhoneConfig({ device_id: device.id, device_key: device.device_key || '', enabled: true, threshold: device.lock_threshold, siren_on_intruder: true, siren_on_sim: true, lost_message: '', contact_phone: '', lang });
      setThisDevice(device.id);
      linkPushToDevice(device.id);
      setConsent(false);
      await Promise.all([reload(), refresh()]);
      toast(t('Telemóvel registado. Falta dar as permissões.', 'Phone registered. Now allow the permissions.'));
    } catch (problem) {
      toast(errorText(problem, t), 'error');
    } finally {
      setBusy('');
    }
  };

  const act = async (step) => {
    setBusy(step.id);
    try {
      if (step.id === 'permissions' || step.id === 'location') await requestPhonePermissions();
      else if (step.id === 'admin') await openDeviceAdmin();
      else if (step.id === 'overlay') await openOverlaySettings();
      else if (step.id === 'battery') await requestBatteryUnrestricted();
      else if (step.id === 'always') await requestAlwaysLocation();
      else if (step.id === 'fullscreen') await openFullScreenSettings();
      else if (step.id === 'notifications') { await requestNotifications(); await askForNotifications(); }
    } finally {
      setBusy('');
      setTimeout(refresh, 600);
    }
  };

  const tryCapture = async () => {
    setBusy('test');
    const started = await testCapture();
    if (!started) { setBusy(''); toast(t('Não foi possível iniciar a captura.', 'The capture could not be started.'), 'error'); return; }
    toast(t('A tirar as fotografias. Demora alguns segundos.', 'Taking the photos. This takes a few seconds.'));
    setTimeout(async () => { await reload(); setBusy(''); }, __DEMO__ ? 2200 : 11000);
  };

  if (!bound) {
    return (
      <Card className="overflow-hidden" data-testid="this-phone-off">
        <div className="bg-teal px-5 pb-5 pt-5 text-white">
          <ShieldCheck size={30} />
          <h2 className="mt-2 text-2xl font-extrabold leading-tight">{ios ? t('Saiba sempre onde está este iPhone', 'Always know where this iPhone is') : t('Fotografe quem tentar desbloquear este telemóvel', 'Photograph whoever tries to unlock this phone')}</h2>
          <p className="mt-2 text-sm leading-snug text-white/85">
            {ios ? t('Localização na sua conta, alerta sonoro à distância e aviso aos seus contactos quando o marcar como perdido.', 'Location in your account, a loud alert from afar, and a message to your contacts when you mark it as lost.')
              : t('Depois de códigos errados: fotografia das duas câmaras, localização, sirene e aviso aos seus contactos.', 'After wrong codes: a photo from both cameras, the location, a siren and a message to your contacts.')}
          </p>
        </div>
        <div className="p-4"><button type="button" className="btn btn-primary btn-block" onClick={() => setConsent(true)} data-testid="protect-this-phone">{t('Proteger este telemóvel', 'Protect this phone')}</button></div>
        <ConsentSheet open={consent} onClose={() => setConsent(false)} onAccept={activate} busy={busy === 'activate'} ios={ios} />
      </Card>
    );
  }

  const missing = steps.filter((step) => step.needed && !step.ok).length;
  return (
    <Card className="p-4" data-testid="this-phone-on">
      <div className="flex items-start gap-3">
        <span className={`grid h-12 w-12 shrink-0 place-items-center rounded-2xl ${ready ? 'bg-leaf-soft text-leaf' : 'bg-amber-soft text-amber'}`}>{ready ? <ShieldCheck size={26} /> : <ShieldAlert size={26} />}</span>
        <div className="min-w-0 flex-1">
          <h2 className="text-lg font-extrabold leading-tight" data-testid="this-phone-state">
            {ready ? t('Este telemóvel está protegido', 'This phone is protected') : t(missing === 1 ? 'Falta um passo para proteger este telemóvel' : 'Faltam passos para proteger este telemóvel', missing === 1 ? 'One step left to protect this phone' : 'A few steps left to protect this phone')}
          </h2>
          <p className="text-sm text-mute">{bound.name}</p>
        </div>
      </div>
      <ul className="mt-3 divide-y divide-line">
        {steps.map((step) => (
          <li key={step.id} className="flex items-center gap-3 py-3" data-testid={`step-${step.id}`} data-ok={step.ok ? 'yes' : 'no'}>
            {step.ok ? <CircleCheck size={22} className="shrink-0 text-leaf" /> : <Circle size={22} className={`shrink-0 ${step.needed ? 'text-amber' : 'text-line'}`} />}
            <span className="min-w-0 flex-1">
              <span className="block text-base font-semibold leading-tight">{step.title}{!step.needed && !step.ok && <span className="ml-2 text-xs font-semibold text-mute">{t('recomendado', 'recommended')}</span>}</span>
              {!step.ok && <span className="block text-sm leading-snug text-mute">{step.text}</span>}
            </span>
            {!step.ok && <button type="button" className="btn btn-soft btn-small shrink-0" onClick={() => act(step)} disabled={busy !== ''} data-testid={`step-do-${step.id}`}>{busy === step.id ? <Spinner size={16} /> : t('Permitir', 'Allow')}</button>}
          </li>
        ))}
      </ul>
      {!ios && status.pending && <p className="mt-1 text-sm text-amber">{t('Há uma captura à espera de internet para ser enviada.', 'One capture is waiting for an internet connection to be sent.')}</p>}
      <div className="mt-3 flex gap-2">
        {!ios && <button type="button" className="btn btn-quiet btn-small flex-1" disabled={!ready || busy !== ''} onClick={tryCapture} data-testid="test-capture">{busy === 'test' ? <Spinner size={16} /> : <Camera size={16} />}{t('Testar captura', 'Test capture')}</button>}
        <button type="button" className="btn btn-quiet btn-small flex-1" onClick={() => navigate(`/protection/device/${bound.id}`)} data-testid="this-phone-settings">{t('Definições', 'Settings')}</button>
      </div>
      {steps.some((step) => !step.ok) && <button type="button" className="mt-3 text-sm font-bold text-teal underline" onClick={openAppSettings}>{t('Abrir as definições da app no telemóvel', 'Open the app settings on the phone')}</button>}
    </Card>
  );
}

function DeviceRow({ device, isThis }) {
  const { t, lang } = useApp();
  const alert = device.locked || device.siren_active;
  return (
    <Link to={`/protection/device/${device.id}`} className="flex items-center gap-3 py-3.5 active:opacity-70" data-testid={`device-${device.id}`}>
      <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${alert ? 'bg-alert-soft text-alert' : 'bg-teal-soft text-teal-deep'}`}><Smartphone size={21} /></span>
      <span className="min-w-0 flex-1">
        <span className="flex items-center gap-2 text-base font-bold">
          <span className="truncate">{device.name}</span>
          {isThis && <span className="shrink-0 rounded-full bg-bench px-2 py-0.5 text-xs font-semibold text-mute">{t('este', 'this one')}</span>}
        </span>
        {alert
          ? <span className="block text-sm font-bold text-alert">{device.siren_active ? t('Sirene a tocar', 'Siren sounding') : t('Em alerta', 'On alert')}</span>
          : <span className="block text-sm text-mute">{device.last_seen ? t(`Visto ${ago(device.last_seen, lang)}`, `Seen ${ago(device.last_seen, lang)}`) : t('Ainda sem contacto', 'No contact yet')}</span>}
      </span>
      {device.last_battery != null && <span className="num flex shrink-0 items-center gap-1 text-sm text-mute"><BatteryMedium size={17} />{device.last_battery}%</span>}
      <ChevronRight size={20} className="shrink-0 text-mute" />
    </Link>
  );
}

function ContactSheet({ open, onClose, onSaved }) {
  const { t, toast } = useApp();
  const [form, setForm] = useState({ name: '', email: '' });
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open) setForm({ name: '', email: '' }); }, [open]);
  const ok = form.name.trim().length >= 2 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim());
  const save = async () => {
    setBusy(true);
    try {
      await Api.addContact({ name: form.name.trim(), email: form.email.trim().toLowerCase() });
      toast(t('Contacto adicionado', 'Contact added'));
      onSaved();
    } catch (problem) { toast(errorText(problem, t), 'error'); } finally { setBusy(false); }
  };
  return (
    <Sheet open={open} onClose={onClose} title={t('Novo contacto de confiança', 'New trusted contact')}
      footer={<button type="button" className="btn btn-primary btn-block" disabled={!ok || busy} onClick={save} data-testid="contact-save">{busy ? <Spinner /> : t('Adicionar contacto', 'Add contact')}</button>}>
      <p className="mb-4 text-mute">{t('Esta pessoa recebe um email com as fotografias e a localização quando houver um alerta. Recebe também um email a explicar porquê.', 'This person gets an email with the photos and the location when there is an alert. They also get an email explaining why.')}</p>
      <div className="space-y-3">
        <Field label={t('Nome', 'Name')}><input className="input" value={form.name} maxLength={80} onChange={(e) => setForm({ ...form, name: e.target.value })} data-testid="contact-name" /></Field>
        <Field label="Email"><input className="input" type="email" inputMode="email" autoCapitalize="none" value={form.email} maxLength={150} onChange={(e) => setForm({ ...form, email: e.target.value })} data-testid="contact-email" /></Field>
      </div>
    </Sheet>
  );
}

function Checklist({ open, onClose }) {
  const { t } = useApp();
  const ios = platform() === 'ios';
  const items = ios ? [
    [t('Ligue o Encontrar', 'Turn on Find My'), t('Nas Definições, toque no seu nome e em Encontrar. É o que permite localizar, bloquear e apagar o iPhone, e impede que outra pessoa o ative.', 'In Settings, tap your name, then Find My. It lets you locate, lock and erase the iPhone, and stops anyone else from activating it.')],
    [t('Ligue a Proteção de dispositivo roubado', 'Turn on Stolen Device Protection'), t('Nas Definições, em Face ID e código. Quem souber o seu código deixa de conseguir mudar a conta Apple longe de casa.', 'In Settings, under Face ID & Passcode. Someone who knows your passcode can no longer change your Apple account away from home.')],
    [t('Use um código de 6 algarismos', 'Use a 6-digit passcode'), t('E tape o ecrã ao escrevê-lo em público.', 'And cover the screen when you type it in public.')],
    [t('Ponha um PIN no cartão SIM', 'Put a PIN on the SIM card'), t('Sem PIN, o SIM funciona noutro telemóvel e recebe os seus códigos por SMS.', 'Without a PIN, the SIM works in another phone and receives your SMS codes.')],
  ] : [
    [t('Ligue a localização da Google', 'Turn on Google\u2019s device finder'), t('Nas Definições, procure "Localizar o meu dispositivo" (ou "Find Hub"). Permite localizar, bloquear e apagar o telemóvel em android.com/find.', 'In Settings, search for "Find Hub" (it used to be called "Find My Device"). It lets you locate, lock and erase the phone at android.com/find.')],
    [t('Ligue a Proteção contra roubo do Android', 'Turn on Android\u2019s Theft protection'), t('Nas Definições, procure "Proteção contra roubo". Bloqueia o ecrã se alguém arrancar o telemóvel da mão.', 'In Settings, search for "Theft protection". It locks the screen if someone snatches the phone from your hand.')],
    [t('Use um PIN de 6 algarismos ou impressão digital', 'Use a 6-digit PIN or your fingerprint'), t('Evite padrões simples: adivinham-se pelas marcas no ecrã.', 'Avoid simple patterns: they can be guessed from the marks on the screen.')],
    [t('Ponha um PIN no cartão SIM', 'Put a PIN on the SIM card'), t('Sem PIN, o SIM funciona noutro telemóvel e recebe os seus códigos por SMS.', 'Without a PIN, the SIM works in another phone and receives your SMS codes.')],
  ];
  items.push([t('Guarde o IMEI', 'Keep the IMEI'), t('Marque *#06# e guarde o número no passaporte do telemóvel, aqui na app. A polícia e o operador pedem-no.', 'Dial *#06# and save the number in the phone\u2019s passport, here in the app. The police and the operator ask for it.')]);
  return (
    <Sheet open={open} onClose={onClose} title={ios ? t('Segurança do iPhone', 'iPhone security') : t('Segurança do telemóvel', 'Phone security')}>
      <p className="mb-3 text-mute">{t('Cinco coisas do próprio telemóvel que valem a pena, além desta app.', 'Five things on the phone itself that are worth doing, besides this app.')}</p>
      <ul className="divide-y divide-line">
        {items.map(([title, text]) => (
          <li key={title} className="py-3"><p className="text-base font-bold">{title}</p><p className="text-sm leading-snug text-mute">{text}</p></li>
        ))}
      </ul>
    </Sheet>
  );
}

export default function Protection() {
  const { t, lang, user, toast } = useApp();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [status, refresh] = usePhone();
  const [photo, setPhoto] = useState('');
  const [adding, setAdding] = useState(false);
  const [checklist, setChecklist] = useState(false);
  const [removing, setRemoving] = useState(null);

  const reload = useCallback(async () => {
    try { setData(await Api.protection()); setError(''); } catch (problem) { setError(errorText(problem, t)); }
  }, [t]);
  useEffect(() => { if (user) reload(); else setData(null); }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  const deleteCapture = async () => {
    try { await Api.deleteEvent(removing.id); setRemoving(null); await reload(); toast(t('Captura apagada', 'Capture deleted')); } catch (problem) { toast(errorText(problem, t), 'error'); }
  };
  const removeContact = async (contact) => {
    try { await Api.removeContact(contact.id); await reload(); toast(t('Contacto removido', 'Contact removed')); } catch (problem) { toast(errorText(problem, t), 'error'); }
  };

  const phone = hasPhoneFeatures() && status && status.supported;
  const ios = platform() === 'ios';
  const inAlert = (data?.devices || []).filter((d) => d.locked || d.siren_active);

  return (
    <div className="h-full overflow-y-auto px-5 pb-10" style={{ paddingTop: 'calc(var(--top) + 14px)' }} data-testid="protection-screen">
      <h1 className="text-3xl font-extrabold">{t('Proteção', 'Protection')}</h1>

      {!user && (
        <>
          <Card className="mt-4 overflow-hidden">
            <div className="bg-teal px-5 py-6 text-white">
              <ShieldCheck size={32} />
              <h2 className="mt-2 text-2xl font-extrabold leading-tight">{t('Se o telemóvel desaparecer, saiba onde está e quem lhe pegou.', 'If your phone goes missing, know where it is and who picked it up.')}</h2>
            </div>
            <ul className="space-y-3 p-5 text-base">
              {(ios ? [
                t('Localização do iPhone na sua conta', 'The iPhone\u2019s location in your account'),
                t('Alerta sonoro à distância', 'A loud alert from afar'),
                t('Alarme de movimento para quando o pousa na mesa', 'A movement alarm for when you leave it on a table'),
                t('Passaporte do telemóvel: IMEI e fatura sempre à mão', 'The phone\u2019s passport: IMEI and receipt always at hand'),
              ] : [
                t('Fotografia de quem erra o código, com as duas câmaras', 'A photo of whoever gets the code wrong, from both cameras'),
                t('Aviso quando retiram o cartão SIM', 'A warning when the SIM card is removed'),
                t('Sirene, bloqueio e localização à distância', 'Siren, lock and location from afar'),
                t('Email automático para os seus contactos de confiança', 'An automatic email to your trusted contacts'),
              ]).map((line) => <li key={line} className="flex gap-3 leading-snug"><Check size={19} className="mt-0.5 shrink-0 text-teal" strokeWidth={3} />{line}</li>)}
            </ul>
            <div className="flex gap-3 px-5 pb-5">
              <button type="button" className="btn btn-primary flex-1" onClick={() => navigate('/account/login', { state: { next: '/protection' } })} data-testid="protection-login">{t('Iniciar sessão', 'Sign in')}</button>
              <button type="button" className="btn btn-quiet flex-1" onClick={() => navigate('/account/register', { state: { next: '/protection' } })}>{t('Criar conta', 'Create account')}</button>
            </div>
          </Card>
          <button type="button" className="mt-4 flex w-full items-center gap-3 rounded-tile border border-alert/25 bg-alert-soft px-4 py-3.5 text-left active:opacity-80" onClick={() => navigate('/protection/stolen')} data-testid="stolen-link">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-alert text-white"><TriangleAlert size={20} /></span>
            <span className="flex-1"><span className="block text-base font-extrabold leading-tight">{t('O meu telemóvel foi roubado', 'My phone was stolen')}</span><span className="block text-sm text-mute">{t('O que fazer, passo a passo', 'What to do, step by step')}</span></span>
            <ChevronRight size={20} className="text-alert" />
          </button>
        </>
      )}

      {user && error && <div className="mt-4"><Notice tone="alert" action={<button type="button" className="btn btn-quiet btn-small" onClick={reload}>{t('Tentar de novo', 'Try again')}</button>}>{error}</Notice></div>}
      {user && !data && !error && <Loading />}

      {user && data && (
        <>
          {inAlert.length > 0 && (
            <div className="mt-4">
              <Notice tone="alert" icon={BellRing} title={t(`${inAlert[0].name} está em alerta`, `${inAlert[0].name} is on alert`)}
                action={<button type="button" className="btn btn-alert btn-small" onClick={() => navigate(`/protection/device/${inAlert[0].id}`)} data-testid="alert-open">{t('Ver localização e opções', 'See location and options')}</button>}>
                {t('Veja onde está, toque a sirene ou marque-o como seguro.', 'See where it is, sound the siren or mark it as safe.')}
              </Notice>
            </div>
          )}

          {phone && <div className="mt-4"><ThisPhone status={status} refresh={refresh} devices={data.devices} reload={reload} /></div>}
          {!phone && data.devices.length === 0 && (
            <div className="mt-4"><Notice tone="info" icon={Smartphone}>{t('Para proteger um telemóvel, instale a app Glenntek nele e inicie sessão. Aqui pode depois ver onde está e as fotografias.', 'To protect a phone, install the Glenntek app on it and sign in. You can then see where it is and the photos here.')}</Notice></div>
          )}

          <div className="mt-4 space-y-2">
            <button type="button" className="flex w-full items-center gap-3 rounded-tile border border-alert/25 bg-alert-soft px-4 py-3.5 text-left active:opacity-80" onClick={() => navigate('/protection/stolen')} data-testid="stolen-link">
              <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-alert text-white"><TriangleAlert size={20} /></span>
              <span className="flex-1"><span className="block text-base font-extrabold leading-tight">{t('O meu telemóvel foi roubado', 'My phone was stolen')}</span><span className="block text-sm text-mute">{t('O que fazer, passo a passo', 'What to do, step by step')}</span></span>
              <ChevronRight size={20} className="text-alert" />
            </button>
            <div className="grid grid-cols-2 gap-2">
              {phone && (
                <button type="button" className="rounded-tile border border-line bg-white p-4 text-left active:bg-bench" onClick={() => navigate('/protection/alarm')} data-testid="alarm-link">
                  <Hand size={22} className="text-teal" />
                  <span className="mt-2 block text-base font-bold leading-tight">{t('Alarme de movimento', 'Movement alarm')}</span>
                  <span className="block text-sm text-mute">{t('Para quando o pousa na mesa', 'For when you put it down')}</span>
                </button>
              )}
              <button type="button" className={`rounded-tile border border-line bg-white p-4 text-left active:bg-bench ${phone ? '' : 'col-span-2'}`} onClick={() => setChecklist(true)} data-testid="checklist-link">
                <ListChecks size={22} className="text-teal" />
                <span className="mt-2 block text-base font-bold leading-tight">{t('Lista de segurança', 'Security checklist')}</span>
                <span className="block text-sm text-mute">{t('Cinco definições que valem a pena', 'Five settings worth changing')}</span>
              </button>
            </div>
          </div>

          {data.devices.length > 0 && (
            <>
              <SectionTitle>{t('Os meus dispositivos', 'My devices')}</SectionTitle>
              <Card className="divide-y divide-line px-4">
                {data.devices.map((device) => <DeviceRow key={device.id} device={device} isThis={phone && status.device_id === device.id} />)}
              </Card>
            </>
          )}

          <SectionTitle>{t('Capturas', 'Captures')}</SectionTitle>
          {data.events.length === 0 ? (
            <Card className="px-4 py-5 text-mute">{ios && data.devices.every((d) => d.platform === 'ios')
              ? t('As fotografias de quem erra o código só existem em telemóveis Android. No iPhone, a Apple não o permite.', 'Photos of someone getting the code wrong exist only on Android phones. On iPhone, Apple does not allow it.')
              : t('Quando alguém errar o código de um telemóvel protegido, as fotografias aparecem aqui.', 'When someone gets the code of a protected phone wrong, the photos appear here.')}</Card>
          ) : (
            <Card className="px-4"><ul className="divide-y divide-line">{data.events.map((event) => <Capture key={event.id} event={event} onOpen={setPhoto} onDelete={setRemoving} />)}</ul></Card>
          )}

          {data.theft_events.length > 0 && (
            <>
              <SectionTitle>{t('Alertas', 'Alerts')}</SectionTitle>
              <Card className="px-4">
                <ul className="divide-y divide-line">
                  {data.theft_events.slice(0, 12).map((event) => {
                    const Icon = EVENT_ICON[event.type] || TriangleAlert;
                    return (
                      <li key={event.id} className="flex items-center gap-3 py-3" data-testid={`theft-${event.type}`}>
                        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-amber-soft text-amber"><Icon size={19} /></span>
                        <span className="min-w-0 flex-1"><span className="block text-base font-semibold">{eventTitle(event.type, t)}</span><span className="block text-sm text-mute">{event.device_name}, {dateTime(event.created_at, lang)}</span></span>
                        {event.latitude != null && <a href={mapsLink(event.latitude, event.longitude)} target="_blank" rel="noopener noreferrer" className="grid h-10 w-10 shrink-0 place-items-center rounded-full text-teal" aria-label={t('Ver no mapa', 'See on the map')}><MapPin size={20} /></a>}
                      </li>
                    );
                  })}
                </ul>
              </Card>
            </>
          )}

          <SectionTitle action={data.contacts.length < data.limits.contacts ? <button type="button" className="btn btn-soft btn-small" onClick={() => setAdding(true)} data-testid="contact-add"><Plus size={16} />{t('Adicionar', 'Add')}</button> : null}>
            {t('Contactos de confiança', 'Trusted contacts')}
          </SectionTitle>
          {data.contacts.length === 0 ? (
            <Card className="px-4 py-5 text-mute">{t('Indique alguém da família ou um amigo. Recebe um email com as fotografias e a localização quando houver um alerta.', 'Name a relative or a friend. They get an email with the photos and the location when there is an alert.')}</Card>
          ) : (
            <Card className="divide-y divide-line px-4">
              {data.contacts.map((contact) => (
                <div key={contact.id} className="flex items-center gap-3 py-3" data-testid={`contact-${contact.email}`}>
                  <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-teal-soft text-teal-deep"><UserRound size={19} /></span>
                  <span className="min-w-0 flex-1"><span className="block truncate text-base font-semibold">{contact.name}</span><span className="block truncate text-sm text-mute">{contact.email}</span></span>
                  <button type="button" className="grid h-10 w-10 place-items-center rounded-full text-mute active:bg-bench" onClick={() => removeContact(contact)} aria-label={t('Remover contacto', 'Remove contact')} data-testid={`contact-remove-${contact.email}`}><Trash2 size={18} /></button>
                </div>
              ))}
            </Card>
          )}
          {!data.mail && <p className="mt-2 text-sm text-amber">{t('O envio de emails ainda não está configurado no servidor: os contactos não serão avisados.', 'Email is not set up on the server yet: contacts will not be told.')}</p>}
        </>
      )}

      <Sheet open={!!photo} onClose={() => setPhoto('')} title={t('Fotografia', 'Photo')}>
        {photo && <img src={photo} alt={t('Fotografia captada pelo telemóvel', 'Photo taken by the phone')} className="w-full rounded-2xl" data-testid="photo-large" />}
      </Sheet>
      <Sheet open={!!removing} onClose={() => setRemoving(null)} title={t('Apagar esta captura?', 'Delete this capture?')}
        footer={<div className="flex gap-3"><button type="button" className="btn btn-quiet flex-1" onClick={() => setRemoving(null)}>{t('Manter', 'Keep')}</button><button type="button" className="btn btn-alert flex-1" onClick={deleteCapture} data-testid="capture-delete-confirm">{t('Apagar', 'Delete')}</button></div>}>
        <p className="text-mute">{t('As fotografias são apagadas da sua conta e deixam de poder ser abertas pelos contactos.', 'The photos are deleted from your account and your contacts can no longer open them.')}</p>
      </Sheet>
      <ContactSheet open={adding} onClose={() => setAdding(false)} onSaved={() => { setAdding(false); reload(); }} />
      <Checklist open={checklist} onClose={() => setChecklist(false)} />
    </div>
  );
}
