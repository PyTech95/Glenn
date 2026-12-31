import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { clearPhone } from '../lib/native.js';
import { Field, Notice, Screen, SectionTitle, Sheet, Spinner } from '../components/ui.jsx';

const PHONE = /^\+?[\d\s()-]{7,24}$/;
const POSTCODE = /^\d{4}-\d{3}$/;

export default function Profile() {
  const { t, user, setUser, toast, signOut } = useApp();
  const navigate = useNavigate();
  const [form, setForm] = useState(() => ({ name: user?.name || '', phone: user?.phone || '', line1: user?.address?.line1 || '',
    postal_code: user?.address?.postal_code || '', city: user?.address?.city || '' }));
  const [password, setPassword] = useState({ current: '', next: '' });
  const [remove, setRemove] = useState({ open: false, password: '' });
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  if (!user) return <Navigate to="/account/login" replace state={{ next: '/profile' }} />;
  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }));

  const phoneOk = form.phone === '' || PHONE.test(form.phone.trim());
  const postOk = form.postal_code === '' || POSTCODE.test(form.postal_code.trim());
  const save = async () => {
    setBusy('save'); setError('');
    try {
      setUser(await Api.updateMe({ name: form.name.trim(), phone: form.phone.trim(),
        address: { line1: form.line1.trim(), line2: '', postal_code: form.postal_code.trim(), city: form.city.trim() } }));
      toast(t('Dados guardados', 'Details saved'));
    } catch (problem) { setError(errorText(problem, t)); } finally { setBusy(''); }
  };
  const changePassword = async () => {
    setBusy('password'); setError('');
    try {
      await Api.changePassword({ current_password: password.current, new_password: password.next });
      setPassword({ current: '', next: '' });
      toast(t('Palavra-passe alterada', 'Password changed'));
    } catch (problem) { setError(errorText(problem, t)); } finally { setBusy(''); }
  };
  const deleteAccount = async () => {
    setBusy('delete');
    try {
      await Api.deleteAccount(remove.password);
      await clearPhone();
      await signOut();
      toast(t('Conta eliminada', 'Account deleted'));
      navigate('/account', { replace: true });
    } catch (problem) { toast(errorText(problem, t), 'error'); setBusy(''); }
  };

  return (
    <Screen title={t('Os meus dados', 'My details')}>
      <div className="space-y-4 pt-1">
        <Field label={t('Nome', 'Name')}><input className="input" value={form.name} maxLength={100} autoComplete="name" onChange={(e) => set('name', e.target.value)} data-testid="profile-name" /></Field>
        <Field label="Email" hint={t('O email é o seu nome de utilizador e não pode ser alterado aqui.', 'Your email is your user name and cannot be changed here.')}><input className="input !bg-bench" value={user.email} disabled /></Field>
        <Field label={t('Telemóvel', 'Phone')} error={phoneOk ? '' : t('Número inválido', 'That number does not look right')}>
          <input className="input" type="tel" inputMode="tel" value={form.phone} maxLength={24} autoComplete="tel" onChange={(e) => set('phone', e.target.value)} data-testid="profile-phone" />
        </Field>
        <Field label={t('Morada (para entregas)', 'Address (for deliveries)')}><input className="input" value={form.line1} maxLength={160} autoComplete="street-address" onChange={(e) => set('line1', e.target.value)} data-testid="profile-line1" /></Field>
        <div className="grid grid-cols-5 gap-3">
          <div className="col-span-2"><Field label={t('Código postal', 'Postcode')} error={postOk ? '' : '0000-000'}><input className="input" value={form.postal_code} maxLength={8} placeholder="0000-000" inputMode="numeric" onChange={(e) => set('postal_code', e.target.value)} data-testid="profile-postcode" /></Field></div>
          <div className="col-span-3"><Field label={t('Localidade', 'Town')}><input className="input" value={form.city} maxLength={80} onChange={(e) => set('city', e.target.value)} data-testid="profile-city" /></Field></div>
        </div>
        {error && <Notice tone="alert">{error}</Notice>}
        <button type="button" className="btn btn-primary btn-block" disabled={busy !== '' || form.name.trim().length < 2 || !phoneOk || !postOk} onClick={save} data-testid="profile-save">{busy === 'save' ? <Spinner /> : t('Guardar dados', 'Save details')}</button>
      </div>

      <SectionTitle>{t('Palavra-passe', 'Password')}</SectionTitle>
      <div className="space-y-3">
        <Field label={t('Palavra-passe atual', 'Current password')}><input className="input" type="password" value={password.current} maxLength={72} autoComplete="current-password" onChange={(e) => setPassword({ ...password, current: e.target.value })} data-testid="profile-current-password" /></Field>
        <Field label={t('Nova palavra-passe', 'New password')} hint={t('Pelo menos 8 caracteres. As outras sessões são terminadas.', 'At least 8 characters. Your other sessions are signed out.')}><input className="input" type="password" value={password.next} maxLength={72} autoComplete="new-password" onChange={(e) => setPassword({ ...password, next: e.target.value })} data-testid="profile-new-password" /></Field>
        <button type="button" className="btn btn-quiet btn-block" disabled={busy !== '' || !password.current || password.next.length < 8} onClick={changePassword} data-testid="profile-change-password">{busy === 'password' ? <Spinner /> : t('Alterar palavra-passe', 'Change password')}</button>
      </div>

      <SectionTitle>{t('Eliminar a conta', 'Delete the account')}</SectionTitle>
      <p className="text-mute">{t('Apaga a conta, os dispositivos protegidos, as fotografias e as localizações. As encomendas e os pedidos de reparação já feitos ficam na loja, sem ligação à conta.', 'Deletes the account, the protected devices, the photos and the locations. Orders and repair requests already made stay with the shop, no longer tied to the account.')}</p>
      <button type="button" className="btn btn-quiet btn-block mt-3 !text-alert" onClick={() => setRemove({ open: true, password: '' })} data-testid="profile-delete">{t('Eliminar a minha conta', 'Delete my account')}</button>

      <Sheet open={remove.open} onClose={() => setRemove({ open: false, password: '' })} title={t('Eliminar a conta?', 'Delete the account?')}
        footer={<button type="button" className="btn btn-alert btn-block" disabled={!remove.password || busy === 'delete'} onClick={deleteAccount} data-testid="profile-delete-confirm">{busy === 'delete' ? <Spinner /> : t('Eliminar definitivamente', 'Delete for good')}</button>}>
        <p className="mb-4 text-mute">{t('Esta ação não pode ser desfeita. Escreva a sua palavra-passe para confirmar.', 'This cannot be undone. Type your password to confirm.')}</p>
        <Field label={t('Palavra-passe', 'Password')}><input className="input" type="password" value={remove.password} maxLength={72} autoComplete="current-password" onChange={(e) => setRemove({ ...remove, password: e.target.value })} data-testid="profile-delete-password" /></Field>
      </Sheet>
    </Screen>
  );
}
