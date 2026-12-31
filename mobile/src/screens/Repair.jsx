// Ask for a repair quote in four short steps: which device, what is wrong, a few details, how to reach you.
import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { Check, CircleCheck, ShieldCheck } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { rememberGuestRepair, useApp } from '../lib/store.jsx';
import { DEVICES, ISSUES, deviceByValue } from '../lib/options.js';
import { Check2, Field, Notice, Screen, Spinner, Trace } from '../components/ui.jsx';

const PHONE = /^\+?[\d\s()-]{7,24}$/;
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function Repair() {
  const { t, lang, user, config } = useApp();
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [done, setDone] = useState(null);
  const [form, setForm] = useState({ device: '', issue: '', brand: '', model: '', description: '', name: user?.name || '', phone: user?.phone || '',
    email: user?.email || '', preferred_contact: 'whatsapp', consent: false });
  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }));
  const device = deviceByValue(form.device);
  const issues = useMemo(() => ISSUES.filter((issue) => !issue.keyboardOnly || (device && device.keyboard)), [device]);
  const steps = [t('Equipamento', 'Device'), t('Problema', 'Problem'), t('Detalhes', 'Details'), t('Contacto', 'Contact')];

  const contactOk = form.name.trim().length >= 2 && PHONE.test(form.phone.trim()) && form.consent
    && (form.email === '' || EMAIL.test(form.email.trim())) && (form.preferred_contact !== 'email' || EMAIL.test(form.email.trim()));
  const canContinue = [!!form.device, !!form.issue, true, contactOk][step];

  const chooseDevice = (value) => {
    const chosen = deviceByValue(value);
    setForm((current) => ({ ...current, device: value, brand: chosen.brands.length === 1 ? chosen.brands[0] : '', issue: current.issue === 'Teclado' && !chosen.keyboard ? '' : current.issue }));
    setStep(1);
  };

  const send = async () => {
    setBusy(true); setError('');
    try {
      const result = await Api.createRepair({ name: form.name.trim(), phone: form.phone.trim(), email: form.email.trim() || null, device: form.device, brand: form.brand,
        model: form.model.trim(), issue: form.issue, description: form.description.trim(), preferred_contact: form.preferred_contact, consent: true, language: lang });
      if (!user) rememberGuestRepair(result.id);      // followed from the account once there is one
      setDone(result);
    } catch (problem) {
      setError(errorText(problem, t));
    } finally {
      setBusy(false);
    }
  };

  const again = () => { setDone(null); setStep(0); setForm((current) => ({ ...current, device: '', issue: '', brand: '', model: '', description: '', consent: false })); };

  if (done) {
    const how = { whatsapp: 'WhatsApp', phone: t('telefone', 'phone'), email: 'email' }[form.preferred_contact];
    return (
      <Screen title={t('Pedido enviado', 'Request sent')} back={false} tabbed>
        <div className="pt-4 text-center" data-testid="repair-success">
          <CircleCheck size={54} className="mx-auto text-leaf" strokeWidth={1.6} />
          <h2 className="mt-3 text-2xl font-extrabold">{t('Recebemos o seu pedido.', 'We have your request.')}</h2>
          <p className="mx-auto mt-2 max-w-xs text-mute">{t(`A loja analisa-o e responde por ${how}. Nada é reparado sem a sua aprovação.`, `The shop will look at it and reply by ${how}. Nothing is repaired without your approval.`)}</p>
        </div>
        <div className="ticket mt-6">
          <div className="flex items-baseline justify-between px-4 py-4">
            <span className="text-sm font-semibold text-mute">{t('Referência', 'Reference')}</span>
            <span className="num text-xl font-extrabold tracking-wider text-blue" data-testid="repair-reference">{done.reference}</span>
          </div>
          <div className="ticket-cut" />
          <p className="px-4 py-4 text-sm text-mute">{[device ? (lang === 'en' ? device.en : device.pt) : form.device, form.model].filter(Boolean).join(', ')}</p>
        </div>
        <div className="mt-6 space-y-3">
          {user
            ? <Link to="/repairs" className="btn btn-primary btn-block" data-testid="repair-see-mine">{t('Ver os meus pedidos', 'See my requests')}</Link>
            : <Link to="/account/register" className="btn btn-primary btn-block">{t('Criar conta para acompanhar o pedido', 'Create an account to follow the request')}</Link>}
          <button type="button" className="btn btn-quiet btn-block" onClick={again} data-testid="repair-again">{t('Fazer outro pedido', 'Make another request')}</button>
        </div>
      </Screen>
    );
  }

  return (
    <Screen title={t('Pedir orçamento', 'Request a quote')} back={step > 0} onBack={() => setStep(step - 1)} tabbed
      action={user ? <Link to="/repairs" className="mr-2 rounded-full px-3 py-2 text-sm font-bold text-teal" data-testid="repair-mine">{t('Os meus pedidos', 'My requests')}</Link> : null}
      footer={step > 0 ? (
        step < 3
          ? <button type="button" className="btn btn-primary btn-block" disabled={!canContinue} onClick={() => setStep(step + 1)} data-testid="repair-next">{t('Continuar', 'Continue')}</button>
          : <button type="button" className="btn btn-primary btn-block" disabled={!canContinue || busy} onClick={send} data-testid="repair-send">{busy ? <Spinner /> : t('Enviar pedido', 'Send request')}</button>
      ) : null}>
      <div className="pb-2 pt-1"><Trace steps={steps} current={step} /></div>

      {step === 0 && (
        <section className="pt-5" data-testid="repair-step-device">
          <h2 className="text-2xl font-extrabold leading-tight">{t('O que precisa de reparação?', 'What needs repairing?')}</h2>
          <div className="mt-4 grid grid-cols-2 gap-3">
            {DEVICES.map((item) => (
              <button type="button" key={item.value} onClick={() => chooseDevice(item.value)} data-testid={`repair-device-${item.value}`}
                className={`overflow-hidden rounded-tile border bg-white text-left active:bg-bench ${form.device === item.value ? 'border-teal ring-2 ring-teal/30' : 'border-line'}`}>
                <span className="block aspect-[4/3] bg-bench"><img src={item.picture} alt="" className="mx-auto h-full w-auto object-contain p-2" /></span>
                <span className="block px-3 py-2.5 text-base font-bold leading-tight">{lang === 'en' ? item.en : item.pt}</span>
              </button>
            ))}
          </div>
        </section>
      )}

      {step === 1 && (
        <section className="pt-5" data-testid="repair-step-issue">
          <h2 className="text-2xl font-extrabold leading-tight">{t('O que se passa?', 'What is wrong?')}</h2>
          <div className="mt-4 space-y-2">
            {issues.map(({ value, pt, en, icon: Icon }) => {
              const chosen = form.issue === value;
              return (
                <button type="button" key={value} onClick={() => set('issue', value)} aria-pressed={chosen} data-testid={`repair-issue-${value}`}
                  className={`flex w-full items-center gap-3 rounded-2xl border px-3.5 py-3 text-left ${chosen ? 'border-teal bg-teal-soft' : 'border-line bg-white'}`}>
                  <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl ${chosen ? 'bg-teal text-white' : 'bg-bench text-teal-deep'}`}><Icon size={20} /></span>
                  <span className="flex-1 text-base font-semibold">{lang === 'en' ? en : pt}</span>
                  {chosen && <Check size={20} className="text-teal" strokeWidth={3} />}
                </button>
              );
            })}
          </div>
        </section>
      )}

      {step === 2 && (
        <section className="space-y-5 pt-5" data-testid="repair-step-details">
          <h2 className="text-2xl font-extrabold leading-tight">{t('Conte-nos um pouco mais', 'Tell us a little more')}</h2>
          {device && device.brands.length > 1 && (
            <div>
              <span className="mb-2 block text-sm font-semibold">{t('Marca', 'Brand')}</span>
              <div className="flex flex-wrap gap-2">
                {[...device.brands, t('Outra', 'Other')].map((brand) => (
                  <button type="button" key={brand} className="chip" aria-pressed={form.brand === brand} onClick={() => set('brand', form.brand === brand ? '' : brand)} data-testid={`repair-brand-${brand}`}>{brand}</button>
                ))}
              </div>
            </div>
          )}
          <Field label={t('Modelo', 'Model')} hint={t('Se souber. Ajuda a confirmar a peça.', 'If you know it. It helps us check the part.')}>
            <input className="input" value={form.model} maxLength={100} onChange={(e) => set('model', e.target.value)} placeholder={device && device.model ? t(`Ex.: ${device.model}`, `E.g. ${device.model}`) : ''} data-testid="repair-model" />
          </Field>
          <Field label={t('O que aconteceu?', 'What happened?')} hint={t('Não escreva palavras-passe nem códigos de desbloqueio.', 'Do not write passwords or unlock codes.')}>
            <textarea className="input" value={form.description} maxLength={4000} onChange={(e) => set('description', e.target.value)}
              placeholder={t('Quando começou, se caiu, se apanhou água…', 'When it started, whether it was dropped or got wet…')} data-testid="repair-description" />
          </Field>
        </section>
      )}

      {step === 3 && (
        <section className="space-y-4 pt-5" data-testid="repair-step-contact">
          <h2 className="text-2xl font-extrabold leading-tight">{t('Como o contactamos?', 'How do we reach you?')}</h2>
          <Field label={t('Nome', 'Name')}><input className="input" value={form.name} maxLength={100} autoComplete="name" onChange={(e) => set('name', e.target.value)} data-testid="repair-name" /></Field>
          <Field label={t('Telemóvel', 'Phone')} error={form.phone && !PHONE.test(form.phone.trim()) ? t('Número inválido', 'That number does not look right') : ''}>
            <input className="input" type="tel" inputMode="tel" value={form.phone} maxLength={24} autoComplete="tel" placeholder="+351" onChange={(e) => set('phone', e.target.value)} data-testid="repair-phone" />
          </Field>
          <Field label={form.preferred_contact === 'email' ? 'Email' : t('Email (opcional)', 'Email (optional)')}>
            <input className="input" type="email" inputMode="email" value={form.email} maxLength={150} autoComplete="email" onChange={(e) => set('email', e.target.value)} data-testid="repair-email" />
          </Field>
          <div>
            <span className="mb-2 block text-sm font-semibold">{t('Prefiro ser contactado por', 'I prefer to be contacted by')}</span>
            <div className="flex gap-2">
              {[['whatsapp', 'WhatsApp'], ['phone', t('Chamada', 'Call')], ['email', 'Email']].map(([value, label]) => (
                <button type="button" key={value} className="chip flex-1 justify-center" aria-pressed={form.preferred_contact === value} onClick={() => set('preferred_contact', value)} data-testid={`repair-contact-${value}`}>{label}</button>
              ))}
            </div>
          </div>
          <Check2 checked={form.consent} onChange={(value) => set('consent', value)} testId="repair-consent">
            {t('Li a ', 'I have read the ')}
            <a href={config.legal.privacy_url} target="_blank" rel="noopener noreferrer" className="font-semibold text-teal underline">{t('Política de Privacidade', 'Privacy Policy')}</a>
            {t(' e aceito o tratamento dos meus dados para responder a este pedido.', ' and agree to my data being used to answer this request.')}
          </Check2>
          {error && <Notice tone="alert">{error}</Notice>}
          <p className="flex items-center gap-2 text-sm text-mute"><ShieldCheck size={16} className="shrink-0 text-teal" />{t('Sem compromisso. O pedido não autoriza nenhuma reparação.', 'No commitment. A request does not authorise any repair.')}</p>
          {!user && (
            <Notice tone="info">
              {t('Quer acompanhar o estado do pedido aqui na app? ', 'Want to follow the request here in the app? ')}
              <button type="button" className="font-bold text-blue underline" onClick={() => navigate('/account/login', { state: { next: '/repair' } })}>{t('Inicie sessão primeiro', 'Sign in first')}</button>.
            </Notice>
          )}
        </section>
      )}
    </Screen>
  );
}
