import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { Bell, FileText, Globe, Languages, LogOut, Package, ScrollText, UserRound, Wrench } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { hasPhoneFeatures, phoneStatus } from '../lib/native.js';
import { Card, PasswordField, Row, SectionTitle, Sheet, Spinner } from '../components/ui.jsx';
import mark from '../assets/mark.webp';

export default function Account() {
  const { t, lang, setLang, user, signOut, config, toast, askForNotifications } = useApp();
  const navigate = useNavigate();
  const [leaving, setLeaving] = useState(false);
  const [busy, setBusy] = useState(false);
  const [guarded, setGuarded] = useState(false);       // this phone is protected: signing out ends that
  const [password, setPassword] = useState('');

  useEffect(() => {
    if (!leaving) return;
    setPassword('');
    phoneStatus().then((status) => setGuarded(!!(status && status.supported && status.enabled && status.device_id))).catch(() => setGuarded(false));
  }, [leaving]);

  const out = async () => {
    setBusy(true);
    if (guarded) {
      // Whoever grabbed the phone while it was unlocked does not know the account's password.
      try {
        await Api.confirmPassword(password);
      } catch (problem) {
        toast(errorText(problem, t), 'error');
        setBusy(false);
        return;
      }
    }
    await signOut();
    setBusy(false);
    setLeaving(false);
    toast(t('Sessão terminada', 'Signed out'));
  };

  const notifications = async () => {
    const result = await askForNotifications();
    const text = {
      ok: t('Notificações ligadas', 'Notifications are on'),
      denied: t('As notificações estão desligadas nas definições do telemóvel.', 'Notifications are switched off in the phone settings.'),
      not_configured: t('As notificações ainda não estão disponíveis nesta versão.', 'Notifications are not available in this version yet.'),
      unsupported: t('As notificações funcionam na app instalada no telemóvel.', 'Notifications work in the app installed on your phone.'),
    }[result] || t('Não foi possível ligar as notificações.', 'Notifications could not be switched on.');
    toast(text, result === 'ok' ? 'ok' : 'error');
  };

  const language = (
    <span className="flex rounded-full bg-bench p-1">
      {['pt', 'en'].map((code) => (
        <button type="button" key={code} onClick={() => setLang(code)} aria-pressed={lang === code} data-testid={`account-lang-${code}`}
          className={`rounded-full px-3 py-1 text-sm font-bold ${lang === code ? 'bg-white text-ink shadow-sm' : 'text-mute'}`}>{code.toUpperCase()}</button>
      ))}
    </span>
  );

  return (
    <div className="h-full overflow-y-auto px-5 pb-10" style={{ paddingTop: 'calc(var(--top) + 14px)' }} data-testid="account-screen">
      <h1 className="text-3xl font-extrabold">{t('Conta', 'Account')}</h1>

      {user ? (
        <Card className="mt-4 flex items-center gap-3 p-4">
          <span className="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-teal text-lg font-extrabold text-white">{user.name.trim().slice(0, 1).toUpperCase()}</span>
          <span className="min-w-0">
            <span className="block truncate text-lg font-bold" data-testid="account-name">{user.name}</span>
            <span className="block truncate text-sm text-mute">{user.email}</span>
          </span>
        </Card>
      ) : (
        <Card className="mt-4 p-5">
          <img src={mark} alt="" className="h-14 w-14" />
          <h2 className="mt-3 text-xl font-extrabold leading-tight">{t('Acompanhe reparações e encomendas, e proteja o seu telemóvel.', 'Follow repairs and orders, and protect your phone.')}</h2>
          <div className="mt-4 flex gap-3">
            <Link to="/account/login" className="btn btn-primary flex-1" data-testid="account-login">{t('Iniciar sessão', 'Sign in')}</Link>
            <Link to="/account/register" className="btn btn-quiet flex-1" data-testid="account-register">{t('Criar conta', 'Create account')}</Link>
          </div>
        </Card>
      )}

      {user && (
        <>
          <SectionTitle>{t('A minha atividade', 'My activity')}</SectionTitle>
          <Card className="divide-y divide-line px-4">
            <Row icon={Package} title={t('Encomendas', 'Orders')} onClick={() => navigate('/orders')} testId="account-orders" />
            <Row icon={Wrench} title={t('Pedidos de reparação', 'Repair requests')} onClick={() => navigate('/repairs')} testId="account-repairs" />
            <Row icon={UserRound} title={t('Os meus dados', 'My details')} text={t('Nome, telemóvel, palavra-passe', 'Name, phone, password')} onClick={() => navigate('/profile')} testId="account-profile" />
          </Card>
        </>
      )}

      <SectionTitle>{t('Definições', 'Settings')}</SectionTitle>
      <Card className="divide-y divide-line px-4">
        <Row icon={Languages} title={t('Idioma', 'Language')} right={language} />
        {user && hasPhoneFeatures() && <Row icon={Bell} title={t('Notificações', 'Notifications')} text={t('Encomendas, reparações e alertas', 'Orders, repairs and alerts')} onClick={notifications} testId="account-notifications" />}
      </Card>

      <SectionTitle>Glenntek</SectionTitle>
      <Card className="divide-y divide-line px-4">
        <Row icon={Globe} title="glenntek.pt" href={config.legal.website} />
        <Row icon={FileText} title={t('Política de privacidade', 'Privacy policy')} href={config.legal.privacy_url} />
        <Row icon={ScrollText} title={t('Termos e condições', 'Terms and conditions')} href={config.legal.terms_url} />
      </Card>

      {user && (
        <button type="button" className="btn btn-quiet btn-block mt-7" onClick={() => setLeaving(true)} data-testid="account-logout"><LogOut size={18} />{t('Terminar sessão', 'Sign out')}</button>
      )}
      <p className="mt-6 text-center text-xs text-mute">Glenntek {__APP_VERSION__}</p>

      <Sheet open={leaving} onClose={() => setLeaving(false)} title={t('Terminar sessão?', 'Sign out?')}
        footer={(
          <div className="flex gap-3">
            <button type="button" className="btn btn-quiet flex-1" onClick={() => setLeaving(false)}>{t('Ficar', 'Stay')}</button>
            <button type="button" className="btn btn-primary flex-1" onClick={out} disabled={busy || (guarded && !password)} data-testid="account-logout-confirm">{busy ? <Spinner /> : t('Terminar sessão', 'Sign out')}</button>
          </div>
        )}>
        <p className="text-mute">{t('A proteção contra roubo deixa de funcionar neste telemóvel até voltar a iniciar sessão.', 'Theft protection stops working on this phone until you sign in again.')}</p>
        {guarded && (
          <div className="mt-4">
            <PasswordField label={t('Palavra-passe da conta Glenntek', 'Your Glenntek account password')} value={password} onChange={setPassword}
              autoComplete="current-password" hint={t('Este telemóvel está protegido. Confirme que é o dono.', 'This phone is protected. Confirm you are its owner.')} testId="owner-password-logout" />
          </div>
        )}
      </Sheet>
    </div>
  );
}
