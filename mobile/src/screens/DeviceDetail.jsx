// One protected device: where it is, what to do with it from afar, its settings and its "passport".
import { useCallback, useEffect, useState } from 'react';
import { Navigate, useNavigate, useParams } from 'react-router-dom';
import { BatteryMedium, BellRing, Copy, ExternalLink, Lock, MapPin, RefreshCw, ShieldCheck, TriangleAlert, VolumeX } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { ago, imeiLooksRight, mapsLink } from '../lib/format.js';
import { pingNow, removeDeviceAdmin, setPhoneConfig } from '../lib/native.js';
import { Card, Field, Loading, Notice, PasswordField, Screen, SectionTitle, Sheet, Spinner, Stepper, Switch } from '../components/ui.jsx';
import { usePhone } from './Protection.jsx';

const PHONE = /^\+?[\d\s()-]{7,24}$/;

export default function DeviceDetail() {
  const { id } = useParams();
  const { t, lang, user, toast, setThisDevice } = useApp();
  const navigate = useNavigate();
  const [device, setDevice] = useState(null);
  const [form, setForm] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const [confirm, setConfirm] = useState('');
  const [ownerPassword, setOwnerPassword] = useState('');
  useEffect(() => { setOwnerPassword(''); }, [confirm]);       // each question starts with an empty field
  const [status, refreshPhone] = usePhone();

  const load = useCallback(async () => {
    try {
      const data = await Api.protection();
      const found = data.devices.find((d) => d.id === id);
      if (!found) { setError(t('Este dispositivo já não existe na sua conta.', 'This device is no longer in your account.')); return; }
      setDevice(found);
      setForm((current) => current || { name: found.name, lock_threshold: found.lock_threshold, siren_on_intruder: found.siren_on_intruder, siren_on_sim: found.siren_on_sim,
        lost_message: found.lost_message || '', contact_phone: found.contact_phone || '', imei: found.imei || '', imei2: found.imei2 || '', serial: found.serial || '',
        purchase_date: found.purchase_date || '', purchase_store: found.purchase_store || '', passport_notes: found.passport_notes || '' });
    } catch (problem) { setError(errorText(problem, t)); }
  }, [id, t]);
  useEffect(() => { if (user) load(); }, [user, load]);
  // While the phone is on alert, keep the location fresh on screen.
  useEffect(() => {
    if (!device || !(device.locked || device.siren_active)) return undefined;
    const timer = setInterval(load, 20000);
    return () => clearInterval(timer);
  }, [device?.locked, device?.siren_active, load]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!user) return <Navigate to="/account/login" replace state={{ next: `/protection/device/${id}` }} />;
  if (error) return <Screen title={t('Dispositivo', 'Device')}><Notice tone="alert">{error}</Notice></Screen>;
  if (!device || !form) return <Screen title={t('Dispositivo', 'Device')}><Loading /></Screen>;

  const ios = device.platform === 'ios';
  const isThis = status && status.supported && status.device_id === device.id;
  const alert = device.locked || device.siren_active;
  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }));

  const run = async (name, action, done) => {
    setBusy(name);
    try {
      const result = await action();
      if (result && result.device) setDevice(result.device);
      if (isThis) pingNow();          // this very phone: let it hear the new order at once
      if (done) toast(typeof done === 'function' ? done(result) : done);
      await load();
    } catch (problem) { toast(errorText(problem, t), 'error'); } finally { setBusy(''); }
  };
  const sent = (yes, no) => (result) => (result && result.push_sent ? yes : no);
  const later = t('O telemóvel recebe a ordem assim que voltar a ter internet.', 'The phone gets the order as soon as it is online again.');

  const phoneOk = form.contact_phone === '' || PHONE.test(form.contact_phone.trim());
  const imeiOk = (value) => value === '' || /^\d{14,17}$/.test(value.replace(/[\s/-]/g, ''));
  const formOk = form.name.trim().length >= 1 && phoneOk && imeiOk(form.imei) && imeiOk(form.imei2);
  const save = () => run('save', async () => {
    const saved = await Api.updateDevice(device.id, { ...form, name: form.name.trim(), contact_phone: form.contact_phone.trim() });
    setForm(null);
    if (isThis) await setPhoneConfig({ device_id: saved.id, enabled: true, threshold: saved.lock_threshold, siren_on_intruder: saved.siren_on_intruder, siren_on_sim: saved.siren_on_sim, lost_message: saved.lost_message, contact_phone: saved.contact_phone, lang });
    return { device: saved };
  }, t('Definições guardadas', 'Settings saved'));

  const copyPassport = async () => {
    const lines = [`${t('Dispositivo', 'Device')}: ${device.name}${device.model ? ` (${device.model})` : ''}`, form.imei && `IMEI: ${form.imei}`, form.imei2 && `IMEI 2: ${form.imei2}`,
      form.serial && `${t('Número de série', 'Serial number')}: ${form.serial}`, form.purchase_date && `${t('Data de compra', 'Bought on')}: ${form.purchase_date}`,
      form.purchase_store && `${t('Loja', 'Shop')}: ${form.purchase_store}`,
      device.last_lat != null && `${t('Última localização', 'Last location')}: ${mapsLink(device.last_lat, device.last_lng)}`].filter(Boolean).join('\n');
    try { await navigator.clipboard.writeText(lines); toast(t('Dados copiados', 'Details copied')); } catch { toast(t('Não foi possível copiar.', 'Could not copy.'), 'error'); }
  };

  // Ending protection on the phone in your hand needs the account's password: whoever grabbed it unlocked does not know it.
  const ownerConfirmed = async () => {
    if (!isThis) return true;
    try {
      await Api.confirmPassword(ownerPassword);
      setOwnerPassword('');
      return true;
    } catch (problem) {
      toast(errorText(problem, t), 'error');
      return false;
    }
  };

  const turnOffHere = async () => {
    setBusy('off');
    if (!(await ownerConfirmed())) { setBusy(''); return; }
    await removeDeviceAdmin();
    await setPhoneConfig({ device_id: '', enabled: false });
    setThisDevice('');
    await refreshPhone();
    setBusy(''); setConfirm('');
    toast(t('Proteção desligada neste telemóvel', 'Protection switched off on this phone'));
  };
  const remove = async () => {
    setBusy('remove');
    if (!(await ownerConfirmed())) { setBusy(''); return; }
    try {
      if (isThis) { await removeDeviceAdmin(); await setPhoneConfig({ device_id: '', enabled: false }); setThisDevice(''); }
      await Api.removeDevice(device.id);
      toast(t('Dispositivo removido', 'Device removed'));
      navigate('/protection', { replace: true });
    } catch (problem) { toast(errorText(problem, t), 'error'); setBusy(''); }
  };

  return (
    <Screen title={device.name} footer={<button type="button" className="btn btn-primary btn-block" onClick={save} disabled={!formOk || busy !== ''} data-testid="device-save">{busy === 'save' ? <Spinner /> : t('Guardar definições', 'Save settings')}</button>}>
      {alert && (
        <div className="mb-4">
          <Notice tone="alert" icon={BellRing} title={device.siren_active ? t('Sirene a tocar', 'Siren sounding') : t('Em alerta', 'On alert')}
            action={<button type="button" className="btn btn-primary btn-small btn-block" disabled={busy !== ''} onClick={() => run('recover', () => Api.recover(device.id), t('Marcado como seguro', 'Marked as safe'))} data-testid="device-recover">{busy === 'recover' ? <Spinner size={16} /> : <ShieldCheck size={16} />}{t('Marcar como seguro', 'Mark as safe')}</button>}>
            {t('Se foi roubado, não tente recuperá-lo sozinho: dê a localização à polícia. Já o tem consigo?', 'If it was stolen, do not try to get it back on your own: give the location to the police. Do you have it back?')}
          </Notice>
        </div>
      )}

      <Card className="p-4" data-testid="device-location">
        <div className="flex items-start gap-3">
          <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-teal-soft text-teal-deep"><MapPin size={21} /></span>
          <div className="min-w-0 flex-1">
            {device.last_lat != null ? (
              <>
                <p className="text-base font-bold">{t(`Localizado ${ago(device.last_located_at, lang)}`, `Located ${ago(device.last_located_at, lang)}`)}</p>
                <p className="num text-sm text-mute">{device.last_lat.toFixed(5)}, {device.last_lng.toFixed(5)}{device.last_accuracy ? t(`, margem de ${Math.round(device.last_accuracy)} m`, `, within ${Math.round(device.last_accuracy)} m`) : ''}</p>
              </>
            ) : <p className="text-base font-bold">{t('Ainda sem localização', 'No location yet')}</p>}
            <p className="mt-0.5 flex items-center gap-3 text-sm text-mute">
              <span>{device.last_seen ? t(`Último contacto ${ago(device.last_seen, lang)}`, `Last contact ${ago(device.last_seen, lang)}`) : ''}</span>
              {device.last_battery != null && <span className="num flex items-center gap-1"><BatteryMedium size={16} />{device.last_battery}%</span>}
            </p>
          </div>
        </div>
        <div className="mt-3 flex gap-2">
          {device.last_lat != null && <a href={mapsLink(device.last_lat, device.last_lng)} target="_blank" rel="noopener noreferrer" className="btn btn-primary btn-small flex-1" data-testid="device-map"><ExternalLink size={16} />{t('Abrir no mapa', 'Open on the map')}</a>}
          <button type="button" className="btn btn-quiet btn-small flex-1" disabled={busy !== ''} data-testid="device-locate"
            onClick={() => run('locate', () => Api.locate(device.id), sent(t('Pedido enviado ao telemóvel', 'Request sent to the phone'), later))}>
            {busy === 'locate' ? <Spinner size={16} /> : <RefreshCw size={16} />}{t('Atualizar', 'Refresh')}
          </button>
        </div>
      </Card>

      {!device.locked && (
        <button type="button" className="btn btn-alert btn-block mt-3" disabled={busy !== ''} onClick={() => setConfirm('lost')} data-testid="device-lost">
          {busy === 'lost' ? <Spinner /> : <TriangleAlert size={19} />}{t('Marcar como perdido', 'Mark as lost')}
        </button>
      )}
      <div className={`mt-2 grid gap-2 ${ios ? '' : 'grid-cols-2'}`}>
        {device.siren_active ? (
          <button type="button" className="btn btn-quiet" disabled={busy !== ''} onClick={() => run('siren', () => Api.siren(device.id, false), t('Sirene parada', 'Siren stopped'))} data-testid="device-siren-stop">{busy === 'siren' ? <Spinner /> : <VolumeX size={19} />}{t('Parar sirene', 'Stop siren')}</button>
        ) : (
          <button type="button" className="btn btn-quiet" disabled={busy !== ''} onClick={() => setConfirm('siren')} data-testid="device-siren">{busy === 'siren' ? <Spinner /> : <BellRing size={19} />}{ios ? t('Tocar alerta', 'Sound alert') : t('Tocar sirene', 'Sound siren')}</button>
        )}
        {ios
          ? null
          : <button type="button" className="btn btn-quiet" disabled={busy !== ''} onClick={() => run('lock', () => Api.lock(device.id), sent(t('Ecrã bloqueado', 'Screen locked'), later))} data-testid="device-lock">{busy === 'lock' ? <Spinner /> : <Lock size={18} />}{t('Bloquear', 'Lock')}</button>}
      </div>
      {ios && (
        <p className="mt-3 text-sm leading-snug text-mute">
          {t('Bloquear ou apagar um iPhone só é possível com o Encontrar da Apple.', 'Locking or erasing an iPhone is only possible with Apple\u2019s Find My.')}{' '}
          <a href="https://www.icloud.com/find" target="_blank" rel="noopener noreferrer" className="font-bold text-teal underline" data-testid="device-findmy">{t('Abrir icloud.com/find e ativar o Modo Perdido', 'Open icloud.com/find and turn on Lost Mode')}</a>
        </p>
      )}
      {!device.has_push && <p className="mt-2 text-sm text-amber">{t('Este telemóvel ainda não recebe ordens imediatas. Abra a app nele e permita as notificações.', 'This phone does not get instant orders yet. Open the app on it and allow notifications.')}</p>}

      <SectionTitle>{t('Definições', 'Settings')}</SectionTitle>
      <div className="space-y-4">
        <Field label={t('Nome do dispositivo', 'Device name')}><input className="input" value={form.name} maxLength={60} onChange={(e) => set('name', e.target.value)} data-testid="device-name" /></Field>
        {!ios && (
          <Card className="divide-y divide-line px-4">
            <div className="flex items-center gap-3 py-3.5">
              <span className="flex-1"><span className="block text-base font-semibold">{t('Fotografar depois de', 'Take the photo after')}</span><span className="block text-sm text-mute">{t('códigos errados seguidos', 'wrong codes in a row')}</span></span>
              <Stepper value={form.lock_threshold} min={2} max={5} onChange={(value) => set('lock_threshold', value)} label={t('Códigos errados', 'Wrong codes')} />
            </div>
            <div className="flex items-center gap-3 py-3.5">
              <span className="flex-1"><span className="block text-base font-semibold">{t('Tocar a sirene nesse momento', 'Sound the siren at that moment')}</span><span className="block text-sm text-mute">{t('Desligado: só fotografa e avisa, em silêncio.', 'Off: it only takes the photo and tells you, silently.')}</span></span>
              <Switch checked={form.siren_on_intruder} onChange={(value) => set('siren_on_intruder', value)} label={t('Sirene com códigos errados', 'Siren on wrong codes')} testId="device-siren-intruder" />
            </div>
            <div className="flex items-center gap-3 py-3.5">
              <span className="flex-1"><span className="block text-base font-semibold">{t('Tocar a sirene se tirarem o SIM', 'Sound the siren if the SIM is removed')}</span></span>
              <Switch checked={form.siren_on_sim} onChange={(value) => set('siren_on_sim', value)} label={t('Sirene ao retirar o SIM', 'Siren on SIM removal')} testId="device-siren-sim" />
            </div>
          </Card>
        )}
        <Field label={t('Mensagem para quem o encontrar', 'Message for whoever finds it')} hint={ios ? t('Aparece na notificação quando tocar o alerta.', 'Shown in the notification when you sound the alert.') : t('Aparece no ecrã enquanto a sirene toca.', 'Shown on the screen while the siren sounds.')}>
          <textarea className="input !min-h-[84px]" value={form.lost_message} maxLength={160} onChange={(e) => set('lost_message', e.target.value)} placeholder={t('Ex.: Telemóvel perdido. Ligue para o 9XX XXX XXX.', 'E.g. Lost phone. Please call 9XX XXX XXX.')} data-testid="device-message" />
        </Field>
        <Field label={t('Número para devolução', 'Number to call to return it')} error={phoneOk ? '' : t('Número inválido', 'That number does not look right')}>
          <input className="input" type="tel" inputMode="tel" value={form.contact_phone} maxLength={24} onChange={(e) => set('contact_phone', e.target.value)} placeholder={t('De um familiar, não o deste telemóvel', 'A relative\u2019s, not this phone\u2019s')} data-testid="device-contact-phone" />
        </Field>
      </div>

      <SectionTitle action={<button type="button" className="btn btn-soft btn-small" onClick={copyPassport} data-testid="passport-copy"><Copy size={15} />{t('Copiar', 'Copy')}</button>}>{t('Passaporte do telemóvel', 'Phone passport')}</SectionTitle>
      <p className="mb-3 text-mute">{t('O que a polícia, o operador e a seguradora pedem depois de um roubo. Preencha agora, enquanto tem o telemóvel.', 'What the police, the operator and the insurer ask for after a theft. Fill it in now, while you have the phone.')}</p>
      <div className="space-y-3">
        <Field label="IMEI" hint={t('Marque *#06# no telemóvel para o ver. Tem 15 algarismos.', 'Dial *#06# on the phone to see it. It has 15 digits.')}
          error={!imeiOk(form.imei) ? t('O IMEI tem 15 algarismos.', 'An IMEI has 15 digits.') : form.imei.replace(/\D/g, '').length === 15 && !imeiLooksRight(form.imei) ? t('Confirme o número: um dos algarismos parece trocado.', 'Check the number: one digit looks wrong.') : ''}>
          <input className="input num" inputMode="numeric" value={form.imei} maxLength={20} onChange={(e) => set('imei', e.target.value)} data-testid="passport-imei" />
        </Field>
        <Field label={t('IMEI 2 (se tiver dois cartões)', 'IMEI 2 (if it takes two SIMs)')} error={imeiOk(form.imei2) ? '' : t('O IMEI tem 15 algarismos.', 'An IMEI has 15 digits.')}>
          <input className="input num" inputMode="numeric" value={form.imei2} maxLength={20} onChange={(e) => set('imei2', e.target.value)} data-testid="passport-imei2" />
        </Field>
        <Field label={t('Número de série', 'Serial number')}><input className="input" value={form.serial} maxLength={40} autoCapitalize="characters" onChange={(e) => set('serial', e.target.value)} data-testid="passport-serial" /></Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label={t('Data de compra', 'Bought on')}><input className="input" type="date" value={form.purchase_date} onChange={(e) => set('purchase_date', e.target.value)} data-testid="passport-date" /></Field>
          <Field label={t('Onde comprou', 'Where')}><input className="input" value={form.purchase_store} maxLength={80} onChange={(e) => set('purchase_store', e.target.value)} data-testid="passport-store" /></Field>
        </div>
        <Field label={t('Notas', 'Notes')} hint={t('Por exemplo, o número da fatura ou da apólice de seguro.', 'For example, the receipt or insurance policy number.')}>
          <textarea className="input !min-h-[84px]" value={form.passport_notes} maxLength={500} onChange={(e) => set('passport_notes', e.target.value)} data-testid="passport-notes" />
        </Field>
      </div>

      <div className="mt-8 space-y-2">
        {isThis && status.platform === 'android' && <button type="button" className="btn btn-quiet btn-block" onClick={() => setConfirm('off')} data-testid="device-off">{t('Desligar a proteção neste telemóvel', 'Switch protection off on this phone')}</button>}
        <button type="button" className="btn btn-quiet btn-block !text-alert" onClick={() => setConfirm('remove')} data-testid="device-remove">{t('Remover da minha conta', 'Remove from my account')}</button>
      </div>

      <Sheet open={confirm === 'lost'} onClose={() => setConfirm('')} title={t('Marcar como perdido?', 'Mark as lost?')}
        footer={<button type="button" className="btn btn-alert btn-block" data-testid="device-lost-confirm" onClick={() => { setConfirm(''); run('lost', () => Api.markLost(device.id), sent(t('Marcado como perdido', 'Marked as lost'), later)); }}>{t('Marcar como perdido', 'Mark as lost')}</button>}>
        <ul className="space-y-2.5 text-base leading-snug">
          <li>{ios
            ? t('O iPhone passa a indicar onde está sempre que mudar de sítio.', 'The iPhone reports where it is every time it moves.')
            : t('O telemóvel indica onde está de 30 em 30 segundos durante meia hora. Depois continua, cerca de quatro vezes por hora. (Fotografias, só quando alguém errar o código de desbloqueio.)', 'The phone reports where it is every 30 seconds for half an hour. After that it carries on, about four times an hour. (Photographs only when someone gets the unlock code wrong.)')}</li>
          <li>{t('Os seus contactos de confiança recebem um email com a última localização.', 'Your trusted contacts get an email with its last location.')}</li>
          <li>{t('Não toca nem mostra nada no ecrã: quem o tem não fica a saber.', 'It makes no sound and shows nothing on the screen: whoever has it will not know.')}</li>
        </ul>
      </Sheet>
      <Sheet open={confirm === 'siren'} onClose={() => setConfirm('')} title={ios ? t('Tocar o alerta neste iPhone?', 'Sound the alert on this iPhone?') : t('Tocar a sirene neste telemóvel?', 'Sound the siren on this phone?')}
        footer={<button type="button" className="btn btn-alert btn-block" data-testid="device-siren-confirm" onClick={() => { setConfirm(''); run('siren', () => Api.siren(device.id, true), sent(t('Sirene a tocar', 'Siren sounding'), later)); }}>{ios ? t('Tocar alerta', 'Sound alert') : t('Tocar sirene', 'Sound siren')}</button>}>
        <p className="text-mute">{ios
          ? t('O iPhone toca um alerta forte durante cerca de 30 segundos e mostra a sua mensagem. Com o iPhone em silêncio pode só vibrar: nesse caso use "Reproduzir som" no Encontrar da Apple.', 'The iPhone sounds a loud alert for about 30 seconds and shows your message. With the iPhone on silent it may only vibrate: in that case use "Play Sound" in Apple\u2019s Find My.')
          : t('Toca no volume máximo, mesmo em silêncio, e mostra a sua mensagem no ecrã. Só para aqui, ou no telemóvel depois de desbloqueado.', 'It sounds at full volume, even on silent, and shows your message on the screen. It stops only from here, or on the phone once it is unlocked.')}</p>
      </Sheet>
      <Sheet open={confirm === 'off'} onClose={() => setConfirm('')} title={t('Desligar a proteção?', 'Switch protection off?')}
        footer={<button type="button" className="btn btn-primary btn-block" onClick={turnOffHere} disabled={busy === 'off' || !ownerPassword} data-testid="device-off-confirm">{busy === 'off' ? <Spinner /> : t('Desligar', 'Switch off')}</button>}>
        <p className="mb-4 text-mute">{t('Este telemóvel deixa de fotografar e de avisar. As capturas já feitas ficam na sua conta.', 'This phone stops taking photos and sending alerts. Captures already made stay in your account.')}</p>
        <PasswordField label={t('Palavra-passe da conta Glenntek', 'Your Glenntek account password')} value={ownerPassword} onChange={setOwnerPassword}
          autoComplete="current-password" hint={t('Para confirmar que é o dono do telemóvel.', 'To confirm you are the phone\u2019s owner.')} testId="owner-password-off" />
      </Sheet>
      <Sheet open={confirm === 'remove'} onClose={() => setConfirm('')} title={t('Remover este dispositivo?', 'Remove this device?')}
        footer={<button type="button" className="btn btn-alert btn-block" onClick={remove} disabled={busy === 'remove' || (isThis && !ownerPassword)} data-testid="device-remove-confirm">{busy === 'remove' ? <Spinner /> : t('Remover e apagar os dados', 'Remove and delete its data')}</button>}>
        <p className="text-mute">{t('As capturas, as localizações e o passaporte deste dispositivo são apagados. Não pode ser desfeito.', 'This device\u2019s captures, locations and passport are deleted. This cannot be undone.')}</p>
        {isThis && (
          <div className="mt-4">
            <PasswordField label={t('Palavra-passe da conta Glenntek', 'Your Glenntek account password')} value={ownerPassword} onChange={setOwnerPassword}
              autoComplete="current-password" hint={t('Para confirmar que é o dono do telemóvel.', 'To confirm you are the phone\u2019s owner.')} testId="owner-password-remove" />
          </div>
        )}
      </Sheet>
    </Screen>
  );
}
