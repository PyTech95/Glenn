// The movement alarm: arm it before putting the phone down, and it sounds the siren when someone picks it up,
// unplugs it or leaves this page. Only the PIN stops it. Works the same on Android and iPhone.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Delete, Hand, PlugZap, ShieldCheck, Siren, Timer, Volume2 } from 'lucide-react';
import { Api } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { getItem, setItem } from '../lib/storage.js';
import { holdBack } from '../lib/guard.js';
import { keepAwake, onPhoneEvent, phoneStatus, platform, startSiren, stopSiren } from '../lib/native.js';
import { Card, Screen, Sheet, Switch } from '../components/ui.jsx';

const ARM_SECONDS = 5;      // time to put the phone down
const ENTRY_SECONDS = 5;    // time the owner has to type the PIN after picking it up
const TILT_DEGREES = 10;    // how far the phone must be tilted from where it lay
const SHOVE = 1.8;          // or how hard it must be moved, in m/s² (after smoothing, so a vibration does not count)

function Pad({ value, onChange, dark = false, wrong = false, testId = 'pin' }) {
  const { t } = useApp();
  const press = (digit) => { if (value.length < 4) onChange(value + digit); };
  const key = `grid h-16 w-16 place-items-center rounded-full text-2xl font-bold num ${dark ? 'bg-white/10 text-white active:bg-white/25' : 'bg-bench text-ink active:bg-line'}`;
  return (
    <div className="flex flex-col items-center" data-testid={`${testId}-pad`}>
      <div className={`mb-5 flex gap-4 ${wrong ? 'animate-shake' : ''}`} role="status" aria-label={t(`${value.length} de 4 algarismos`, `${value.length} of 4 digits`)}>
        {[0, 1, 2, 3].map((index) => (
          <span key={index} className={`h-4 w-4 rounded-full border-2 ${dark ? 'border-white' : 'border-teal'} ${index < value.length ? (dark ? 'bg-white' : 'bg-teal') : ''} ${wrong ? '!border-alert !bg-alert' : ''}`} />
        ))}
      </div>
      <div className="grid grid-cols-3 gap-x-6 gap-y-3.5">
        {['1', '2', '3', '4', '5', '6', '7', '8', '9'].map((digit) => <button key={digit} type="button" className={key} onClick={() => press(digit)} data-testid={`${testId}-${digit}`}>{digit}</button>)}
        <span />
        <button type="button" className={key} onClick={() => press('0')} data-testid={`${testId}-0`}>0</button>
        <button type="button" className={`${key} !bg-transparent`} onClick={() => onChange(value.slice(0, -1))} aria-label={t('Apagar', 'Delete')} data-testid={`${testId}-back`}><Delete size={26} /></button>
      </div>
    </div>
  );
}

// Choosing the PIN: typed twice.
function PinSheet({ open, onClose, onSaved }) {
  const { t } = useApp();
  const [first, setFirst] = useState('');
  const [value, setValue] = useState('');
  const [wrong, setWrong] = useState(false);
  useEffect(() => { if (open) { setFirst(''); setValue(''); setWrong(false); } }, [open]);
  useEffect(() => {
    if (value.length < 4) return undefined;
    if (!first) { setFirst(value); setValue(''); return undefined; }
    if (value === first) { onSaved(value); return undefined; }
    setWrong(true);
    const timer = setTimeout(() => { setWrong(false); setFirst(''); setValue(''); }, 700);
    return () => clearTimeout(timer);
  }, [value]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <Sheet open={open} onClose={onClose} title={first ? t('Repita o PIN', 'Type the PIN again') : t('Escolha um PIN de 4 algarismos', 'Choose a 4-digit PIN')}>
      <p className="mb-5 text-mute">{wrong ? t('Os dois PIN são diferentes. Comece de novo.', 'The two PINs are different. Start again.')
        : t('É o que desliga o alarme. Não use o mesmo do ecrã de bloqueio.', 'It is what switches the alarm off. Do not reuse your lock-screen code.')}</p>
      <Pad value={value} onChange={setValue} wrong={wrong} testId="newpin" />
    </Sheet>
  );
}

// Calls onMove once when the phone is tilted or shoved away from where it lay. `onSensor(false)` if the phone reports no movement at all.
function useMovement(active, onMove, onSensor) {
  useEffect(() => {
    if (!active) return undefined;
    const s = { g: null, base: null, start: Date.now(), fired: false, seen: false };
    const onMotion = (event) => {
      const a = event.accelerationIncludingGravity;
      if (!a || a.x == null || a.y == null || a.z == null) return;
      s.seen = true;
      const now = [a.x, a.y, a.z];
      s.g = s.g ? s.g.map((old, i) => old * 0.85 + now[i] * 0.15) : now;
      if (Date.now() - s.start < 1200) { s.base = s.g.slice(); return; }      // let it settle on the table first
      if (s.fired || !s.base) return;
      const shove = Math.hypot(s.g[0] - s.base[0], s.g[1] - s.base[1], s.g[2] - s.base[2]);
      const cosine = (s.g[0] * s.base[0] + s.g[1] * s.base[1] + s.g[2] * s.base[2]) / ((Math.hypot(...s.g) * Math.hypot(...s.base)) || 1);
      const tilt = (Math.acos(Math.max(-1, Math.min(1, cosine))) * 180) / Math.PI;
      if (tilt > TILT_DEGREES || shove > SHOVE) { s.fired = true; onMove(); }
    };
    window.addEventListener('devicemotion', onMotion);
    const check = setTimeout(() => onSensor(s.seen || __DEMO__), 2500);      // the preview pretends to be a phone
    return () => { window.removeEventListener('devicemotion', onMotion); clearTimeout(check); };
  }, [active]); // eslint-disable-line react-hooks/exhaustive-deps
}

export default function Alarm() {
  const { t, user, toast, thisDeviceId } = useApp();
  const [pin, setPin] = useState(() => getItem('alarm_pin') || '');
  const [mode, setMode] = useState('idle');          // idle | arming | armed | entry | siren
  const [count, setCount] = useState(0);
  const [entered, setEntered] = useState('');
  const [wrong, setWrong] = useState(false);
  const [charger, setCharger] = useState(() => getItem('alarm_charger') !== '0');
  const [plugged, setPlugged] = useState(false);
  const [sensor, setSensor] = useState(true);
  const [choosing, setChoosing] = useState(false);
  const [thenArm, setThenArm] = useState(false);
  const [testing, setTesting] = useState(false);
  const modeRef = useRef(mode); modeRef.current = mode;
  const chargerRef = useRef(charger); chargerRef.current = charger;
  const reported = useRef('');
  const ios = platform() === 'ios';

  const sound = useCallback(() => {
    if (modeRef.current === 'siren' || modeRef.current === 'idle') return;
    setMode('siren');
    setEntered('');
    setItem('alarm_active', '1');
    startSiren({ ui: false, stoppable: false });
    const id = thisDeviceId();
    if (user && id) { reported.current = id; Api.theftEvent(id, { type: 'alarm' }).catch(() => {}); }
  }, [user, thisDeviceId]);

  const trip = useCallback(() => {
    if (modeRef.current !== 'armed') return;
    setEntered('');
    setCount(ENTRY_SECONDS);
    setMode('entry');
  }, []);

  const disarm = useCallback(() => {
    const was = modeRef.current;
    setMode('idle');
    setEntered('');
    keepAwake(false);
    if (was === 'siren') {
      stopSiren();
      setItem('alarm_active', null);
      if (reported.current) Api.recover(reported.current).catch(() => {});
      reported.current = '';
      toast(t('Alarme desligado', 'Alarm switched off'));
    } else if (was !== 'idle') {
      toast(t('Alarme desarmado', 'Alarm disarmed'));
    }
  }, [t, toast]);

  // The siren was already sounding when this page opened (the app was closed and reopened): show the PIN pad.
  useEffect(() => {
    if (getItem('alarm_active') !== '1') return;
    phoneStatus().then((status) => {
      if (status.siren_active) { reported.current = thisDeviceId(); setMode('siren'); } else setItem('alarm_active', null);
    });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Countdowns: time to put the phone down, and time to type the PIN.
  useEffect(() => {
    if (mode !== 'arming' && mode !== 'entry') return undefined;
    if (count <= 0) { if (mode === 'arming') setMode('armed'); else sound(); return undefined; }
    const timer = setTimeout(() => setCount((value) => value - 1), 1000);
    return () => clearTimeout(timer);
  }, [mode, count, sound]);

  useMovement(mode === 'armed', trip, setSensor);

  // Unplugged from the charger, or the app left the screen (home button, power button, another app).
  useEffect(() => onPhoneEvent('chargerChange', (event) => {
    setPlugged(!!event.plugged);
    if (!event.plugged && chargerRef.current) trip();
  }), [trip]);
  useEffect(() => {
    const onHidden = () => { if (document.visibilityState === 'hidden' && (modeRef.current === 'armed' || modeRef.current === 'entry')) sound(); };
    document.addEventListener('visibilitychange', onHidden);
    return () => document.removeEventListener('visibilitychange', onHidden);
  }, [sound]);

  // The siren was stopped from somewhere else (the owner marked the phone as safe on another phone).
  useEffect(() => onPhoneEvent('sirenStopped', () => {
    if (modeRef.current !== 'siren') return;
    setItem('alarm_active', null);
    reported.current = '';
    keepAwake(false);
    setEntered('');
    setMode('idle');
  }), []);

  // While armed, the phone's back button does nothing, and the screen stays on.
  useEffect(() => (mode === 'idle' ? undefined : holdBack(() => true)), [mode]);
  useEffect(() => () => { if (modeRef.current !== 'idle' && modeRef.current !== 'siren') keepAwake(false); }, []);

  // The PIN, typed in full.
  useEffect(() => {
    if (entered.length < 4 || mode === 'idle' || mode === 'arming') return undefined;
    if (entered === pin) { disarm(); return undefined; }
    setWrong(true);
    const timer = setTimeout(() => { setWrong(false); setEntered(''); }, 600);
    return () => clearTimeout(timer);
  }, [entered]); // eslint-disable-line react-hooks/exhaustive-deps

  const arm = async () => {
    if (!pin) { setThenArm(true); setChoosing(true); return; }
    setSensor(true);
    // An iPhone asks its owner before it lets a page read the movement sensor.
    if (typeof DeviceMotionEvent !== 'undefined' && typeof DeviceMotionEvent.requestPermission === 'function') {
      try { if ((await DeviceMotionEvent.requestPermission()) !== 'granted') setSensor(false); } catch { setSensor(false); }
    }
    const status = await phoneStatus();
    setPlugged(!!status.plugged);
    keepAwake(true);
    setCount(ARM_SECONDS);
    setMode('arming');
  };

  const savePin = (value) => {
    setItem('alarm_pin', value);
    setPin(value);
    setChoosing(false);
    toast(t('PIN guardado', 'PIN saved'));
    if (thenArm) { setThenArm(false); setTimeout(() => document.querySelector('[data-testid="alarm-arm"]')?.click(), 50); }
  };

  const tryOut = async () => {
    setTesting(true);
    await startSiren({ ui: false, stoppable: true, seconds: 3 });
    setTimeout(() => setTesting(false), 3200);
  };

  if (mode !== 'idle') {
    const tone = mode === 'siren' ? 'animate-siren' : mode === 'entry' ? 'bg-amber' : 'bg-ink';
    const Icon = mode === 'siren' ? Siren : mode === 'entry' || mode === 'arming' ? Timer : ShieldCheck;
    return (
      <div className={`flex h-full flex-col items-center px-6 text-center text-white ${tone}`} style={{ paddingTop: 'calc(var(--top) + 28px)', paddingBottom: 'calc(var(--bottom) + 20px)' }} data-testid="alarm-active" data-mode={mode}>
        <Icon size={40} aria-hidden="true" />
        <h1 className="mt-3 text-3xl font-extrabold" role="status" data-testid="alarm-title">
          {mode === 'arming' && t(`A armar em ${count}`, `Arming in ${count}`)}
          {mode === 'armed' && t('Alarme armado', 'Alarm armed')}
          {mode === 'entry' && t(`A sirene toca em ${count}`, `Siren in ${count}`)}
          {mode === 'siren' && t('Alarme', 'Alarm')}
        </h1>
        <p className="mt-2 max-w-xs text-base text-white/85">
          {mode === 'arming' && t('Pouse o telemóvel e afaste-se.', 'Put the phone down and step away.')}
          {mode === 'armed' && (sensor
            ? (plugged && charger ? t('A vigiar o movimento e o carregador. Não feche esta página.', 'Watching movement and the charger. Keep this page open.') : t('A vigiar o movimento. Não feche esta página.', 'Watching movement. Keep this page open.'))
            : t('Este telemóvel não dá acesso ao sensor de movimento. O alarme dispara se desligarem o carregador ou saírem desta página.', 'This phone gives no access to its movement sensor. The alarm goes off if the charger is unplugged or this page is left.'))}
          {mode === 'entry' && t('Escreva o seu PIN para desarmar.', 'Type your PIN to disarm.')}
          {mode === 'siren' && t('Escreva o PIN para parar a sirene.', 'Type the PIN to stop the siren.')}
        </p>
        <div className="mt-auto">
          {mode === 'arming'
            ? <button type="button" className="btn bg-white/15 px-8 text-white" onClick={disarm} data-testid="alarm-cancel">{t('Cancelar', 'Cancel')}</button>
            : <Pad value={entered} onChange={setEntered} dark wrong={wrong} />}
        </div>
        {__DEMO__ && mode === 'armed' && <button type="button" className="mt-5 text-sm font-semibold text-white/70 underline" onClick={trip} data-testid="alarm-simulate">{t('Demonstração: simular que alguém pegou no telemóvel', 'Demo: pretend someone picked the phone up')}</button>}
        {__DEMO__ && mode === 'siren' && <p className="mt-5 text-sm text-white/80">{t('Na demonstração a sirene não tem som.', 'In the demo the siren makes no sound.')}</p>}
      </div>
    );
  }

  const willTell = !!user && !!thisDeviceId();
  return (
    <Screen title={t('Alarme de movimento', 'Movement alarm')} footer={<button type="button" className="btn btn-primary btn-block" onClick={arm} data-testid="alarm-arm"><ShieldCheck size={19} />{t('Armar alarme', 'Arm the alarm')}</button>}>
      <h2 className="text-2xl font-extrabold leading-tight">{t('Arme antes de pousar o telemóvel', 'Arm it before you put the phone down')}</h2>
      <p className="mt-2 text-mute">{t('Na mesa do café, na toalha da praia, a carregar numa tomada longe de si. Se alguém lhe pegar, toca a sirene, e só o seu PIN a para.', 'On the café table, on the beach towel, charging at a socket away from you. If someone picks it up, the siren sounds, and only your PIN stops it.')}</p>

      <Card className="mt-5 divide-y divide-line px-4">
        <div className="flex items-start gap-3 py-3.5"><Timer size={21} className="mt-0.5 shrink-0 text-teal" /><p className="text-base leading-snug">{t(`Depois de armar tem ${ARM_SECONDS} segundos para pousar o telemóvel.`, `After arming you have ${ARM_SECONDS} seconds to put the phone down.`)}</p></div>
        <div className="flex items-start gap-3 py-3.5"><Hand size={21} className="mt-0.5 shrink-0 text-teal" /><p className="text-base leading-snug">{t(`Quando lhe pegar, tem ${ENTRY_SECONDS} segundos para escrever o PIN.`, `When you pick it up, you have ${ENTRY_SECONDS} seconds to type the PIN.`)}</p></div>
        <div className="flex items-start gap-3 py-3.5"><ShieldCheck size={21} className="mt-0.5 shrink-0 text-teal" /><p className="text-base leading-snug">{t('O ecrã fica ligado e esta página aberta. Sair dela com o alarme armado também faz tocar a sirene.', 'The screen stays on and this page stays open. Leaving it while armed also sounds the siren.')}</p></div>
        {ios && <div className="flex items-start gap-3 py-3.5"><Volume2 size={21} className="mt-0.5 shrink-0 text-teal" /><p className="text-base leading-snug">{t('No iPhone, ponha o volume no máximo antes de armar: uma app não o consegue subir sozinha.', 'On iPhone, turn the volume all the way up before arming: an app cannot raise it by itself.')}</p></div>}
      </Card>

      <Card className="mt-3 divide-y divide-line px-4">
        <div className="flex items-center gap-3 py-3.5">
          <PlugZap size={21} className="shrink-0 text-teal" />
          <span className="flex-1 text-base font-semibold leading-snug">{t('Tocar se o desligarem do carregador', 'Sound if it is unplugged from the charger')}</span>
          <Switch checked={charger} onChange={(value) => { setCharger(value); setItem('alarm_charger', value ? '1' : '0'); }} label={t('Tocar ao desligar do carregador', 'Sound when unplugged')} testId="alarm-charger" />
        </div>
        <div className="flex items-center gap-3 py-3.5">
          <span className="flex-1"><span className="block text-base font-semibold">{t('PIN do alarme', 'Alarm PIN')}</span><span className="block text-sm text-mute">{pin ? t('Definido', 'Set') : t('Ainda por definir', 'Not set yet')}</span></span>
          <button type="button" className="btn btn-soft btn-small" onClick={() => { setThenArm(false); setChoosing(true); }} data-testid="alarm-pin">{pin ? t('Mudar', 'Change') : t('Definir', 'Set')}</button>
        </div>
        <div className="flex items-center gap-3 py-3.5">
          <span className="flex-1 text-base font-semibold">{t('Ouvir a sirene durante 3 segundos', 'Hear the siren for 3 seconds')}</span>
          <button type="button" className="btn btn-soft btn-small" onClick={tryOut} disabled={testing} data-testid="alarm-test"><Volume2 size={16} />{t('Ouvir', 'Play')}</button>
        </div>
      </Card>

      <p className="mt-4 text-sm leading-snug text-mute">
        {willTell ? t('Quando o alarme dispara, os seus contactos de confiança recebem um email com a localização.', 'When the alarm goes off, your trusted contacts get an email with the location.')
          : t('O alarme funciona sem conta. Para avisar também os seus contactos, proteja este telemóvel no separador Proteção.', 'The alarm works without an account. To tell your contacts too, protect this phone under the Protection tab.')}
      </p>
      <PinSheet open={choosing} onClose={() => { setChoosing(false); setThenArm(false); }} onSaved={savePin} />
    </Screen>
  );
}
