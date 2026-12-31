// Sign in, create an account, or set a new password with a code sent by email.
import { useState } from 'react';
import { Navigate, useLocation, useNavigate, useParams } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { Check2, Field, Notice, PasswordField, Screen, Spinner } from '../components/ui.jsx';

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const PHONE = /^\+?[\d\s()-]{7,24}$/;

export default function Auth() {
  const { mode } = useParams();
  const { t, lang, user, signIn, config, toast } = useApp();
  const navigate = useNavigate();
  const location = useLocation();
  const next = (location.state && location.state.next) || '/account';
  const [form, setForm] = useState({ name: '', email: '', phone: '', password: '', code: '', consent: false });
  const [codeSent, setCodeSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }));

  if (user && !busy) return <Navigate to={next} replace />;
  if (!['login', 'register', 'forgot'].includes(mode)) return <Navigate to="/account/login" replace />;

  const emailOk = EMAIL.test(form.email.trim());
  const ready = {
    login: emailOk && form.password.length > 0,
    register: form.name.trim().length >= 2 && emailOk && form.password.length >= 8 && form.consent && (form.phone === '' || PHONE.test(form.phone.trim())),
    forgot: codeSent ? /^\d{6}$/.test(form.code) && form.password.length >= 8 : emailOk,
  }[mode];

  const submit = async (event) => {
    event.preventDefault();
    if (!ready || busy) return;
    setBusy(true); setError('');
    try {
      const email = form.email.trim().toLowerCase();
      if (mode === 'forgot' && !codeSent) {
        await Api.forgot(email);
        setCodeSent(true);
        setBusy(false);
        return;
      }
      const session = mode === 'login' ? await Api.login({ email, password: form.password })
        : mode === 'register' ? await Api.register({ name: form.name.trim(), email, phone: form.phone.trim(), password: form.password, language: lang, consent: true })
          : await Api.reset({ email, code: form.code, password: form.password });
      await signIn(session);
      toast(mode === 'register' ? t('Conta criada', 'Account created') : t('Sessão iniciada', 'Signed in'));
      navigate(next, { replace: true });
    } catch (problem) {
      setError(errorText(problem, t));
      setBusy(false);
    }
  };

  const titles = { login: t('Iniciar sessão', 'Sign in'), register: t('Criar conta', 'Create account'), forgot: t('Nova palavra-passe', 'New password') };
  const link = (to, text) => <Link to={to} replace state={location.state} className="font-bold text-teal underline">{text}</Link>;

  return (
    <Screen title={titles[mode]} tone="white">
      {/* The button's own click does the work, so this also works where a page may not submit forms
          (the preview inside a sandboxed viewer). Enter in a field reaches the same button. */}
      <form onSubmit={(event) => event.preventDefault()} className="space-y-4 pt-2" noValidate data-testid={`auth-${mode}`}>
        {__DEMO__ && <Notice tone="info">{t('Demonstração: qualquer email e palavra-passe entram.', 'Demo: any email and password will sign you in.')}</Notice>}

        {mode === 'register' && (
          <Field label={t('Nome', 'Name')}><input className="input" value={form.name} maxLength={100} autoComplete="name" onChange={(e) => set('name', e.target.value)} data-testid="auth-name" /></Field>
        )}
        {!(mode === 'forgot' && codeSent) && (
          <Field label="Email"><input className="input" type="email" inputMode="email" value={form.email} maxLength={150} autoComplete="username" autoCapitalize="none" onChange={(e) => set('email', e.target.value)} data-testid="auth-email" /></Field>
        )}
        {mode === 'register' && (
          <Field label={t('Telemóvel (opcional)', 'Phone (optional)')} error={form.phone && !PHONE.test(form.phone.trim()) ? t('Número inválido', 'That number does not look right') : ''}>
            <input className="input" type="tel" inputMode="tel" value={form.phone} maxLength={24} autoComplete="tel" placeholder="+351" onChange={(e) => set('phone', e.target.value)} data-testid="auth-phone" />
          </Field>
        )}

        {mode === 'forgot' && !codeSent && (
          config.features.password_reset
            ? <p className="text-mute">{t('Enviamos um código de 6 algarismos para o seu email.', 'We send a 6-digit code to your email.')}</p>
            : <Notice tone="warn">{t('A recuperação por email ainda não está disponível. Contacte a loja para repor a palavra-passe.', 'Password recovery by email is not available yet. Contact the shop to reset your password.')}</Notice>
        )}
        {mode === 'forgot' && codeSent && (
          <>
            <Notice tone="ok">{t(`Se existir uma conta com ${form.email.trim()}, o código já seguiu. É válido durante 30 minutos.`, `If there is an account for ${form.email.trim()}, the code is on its way. It is valid for 30 minutes.`)}</Notice>
            <Field label={t('Código recebido por email', 'Code from the email')}>
              <input className="input num !text-xl tracking-[0.35em]" inputMode="numeric" value={form.code} maxLength={6} autoComplete="one-time-code" onChange={(e) => set('code', e.target.value.replace(/\D/g, ''))} data-testid="auth-code" />
            </Field>
          </>
        )}

        {(mode !== 'forgot' || codeSent) && (
          <PasswordField label={mode === 'login' ? t('Palavra-passe', 'Password') : t('Nova palavra-passe', 'New password')} value={form.password} onChange={(value) => set('password', value)}
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'} hint={mode === 'login' ? '' : t('Pelo menos 8 caracteres.', 'At least 8 characters.')} testId="auth-password" />
        )}

        {mode === 'register' && (
          <Check2 checked={form.consent} onChange={(value) => set('consent', value)} testId="auth-consent">
            {t('Li a ', 'I have read the ')}
            <a href={config.legal.privacy_url} target="_blank" rel="noopener noreferrer" className="font-semibold text-teal underline">{t('Política de Privacidade', 'Privacy Policy')}</a>
            {t(' e aceito criar a conta.', ' and agree to create the account.')}
          </Check2>
        )}

        {error && <Notice tone="alert">{error}</Notice>}

        <button type="submit" onClick={submit} className="btn btn-primary btn-block" disabled={!ready || busy} data-testid="auth-submit">
          {busy ? <Spinner /> : mode === 'login' ? t('Iniciar sessão', 'Sign in') : mode === 'register' ? t('Criar conta', 'Create account')
            : codeSent ? t('Guardar e entrar', 'Save and sign in') : t('Enviar código', 'Send code')}
        </button>

        <div className="space-y-2 pt-2 text-center text-base">
          {mode === 'login' && <p>{link('/account/forgot', t('Esqueci-me da palavra-passe', 'I forgot my password'))}</p>}
          {mode === 'login' && <p className="text-mute">{t('Ainda não tem conta? ', 'No account yet? ')}{link('/account/register', t('Criar conta', 'Create one'))}</p>}
          {mode !== 'login' && <p className="text-mute">{t('Já tem conta? ', 'Already have an account? ')}{link('/account/login', t('Iniciar sessão', 'Sign in'))}</p>}
        </div>
      </form>
    </Screen>
  );
}
