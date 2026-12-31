// Place the order. By default it is collected and paid for at the shop; delivery appears only if the shop switched it on.
import { useEffect, useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { Store, Truck } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { euros } from '../lib/format.js';
import { Field, Loading, Notice, Screen, Spinner } from '../components/ui.jsx';
import { useBasket } from './Cart.jsx';

const PHONE = /^\+?[\d\s()-]{7,24}$/;
const POSTCODE = /^\d{4}-\d{3}$/;

export default function Checkout() {
  const { t, lang, user, config, catalog, loadCatalog, clearCart, toast } = useApp();
  const navigate = useNavigate();
  const { shop, store } = config;
  const [how, setHow] = useState(shop.pickup_enabled ? 'pickup' : 'delivery');
  const [form, setForm] = useState({ name: user?.name || '', phone: user?.phone || '', notes: '',
    line1: user?.address?.line1 || '', postal_code: user?.address?.postal_code || '', city: user?.address?.city || '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const { lines, subtotal } = useBasket();
  useEffect(() => { loadCatalog().catch(() => {}); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (!user) return <Navigate to="/account/login" replace state={{ next: '/checkout' }} />;
  if (!catalog) return <Screen title={t('Encomendar', 'Order')}><Loading /></Screen>;
  if (lines.length === 0 && !busy) return <Navigate to="/cart" replace />;

  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }));
  const delivery = how === 'delivery';
  const fee = delivery ? (shop.free_delivery_from_cents && subtotal >= shop.free_delivery_from_cents ? 0 : shop.delivery_fee_cents) : 0;
  const total = subtotal + fee;
  const addressOk = !delivery || (form.line1.trim().length > 4 && POSTCODE.test(form.postal_code.trim()) && form.city.trim().length > 1);
  const ok = form.name.trim().length >= 2 && PHONE.test(form.phone.trim()) && addressOk;

  const place = async () => {
    setBusy(true); setError('');
    try {
      const order = await Api.createOrder({
        items: lines.map((line) => ({ product_id: line.product.id, qty: line.qty })), fulfilment: how, name: form.name.trim(), phone: form.phone.trim(),
        notes: form.notes.trim(), language: lang,
        address: delivery ? { line1: form.line1.trim(), line2: '', postal_code: form.postal_code.trim(), city: form.city.trim() } : null });
      clearCart();
      loadCatalog(true).catch(() => {});
      toast(t('Encomenda feita', 'Order placed'));
      navigate(`/orders/${order.id}`, { replace: true, state: { placed: true } });
    } catch (problem) {
      setError(errorText(problem, t));
      if (problem.code === 'out_of_stock' || problem.code === 'unavailable') loadCatalog(true).catch(() => {});
      setBusy(false);
    }
  };

  const option = (value, Icon, title, text) => (
    <button type="button" key={value} onClick={() => setHow(value)} aria-pressed={how === value} data-testid={`checkout-${value}`}
      className={`flex w-full items-start gap-3 rounded-tile border p-4 text-left ${how === value ? 'border-teal bg-teal-soft' : 'border-line bg-white'}`}>
      <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl ${how === value ? 'bg-teal text-white' : 'bg-bench text-teal-deep'}`}><Icon size={20} /></span>
      <span><span className="block text-base font-bold">{title}</span><span className="block text-sm text-mute">{text}</span></span>
    </button>
  );

  return (
    <Screen title={t('Encomendar', 'Order')}
      footer={(
        <button type="button" className="btn btn-primary btn-block" disabled={!ok || busy || !shop.enabled} onClick={place} data-testid="checkout-place">
          {busy ? <Spinner /> : <>{delivery ? t('Encomendar', 'Place order') : t('Encomendar e pagar na loja', 'Order and pay in the shop')}<span className="num">{euros(total, lang)}</span></>}
        </button>
      )}>
      <div className="space-y-6 pt-1">
        <section>
          <h2 className="mb-2 text-xl font-extrabold">{t('Como quer receber?', 'How do you want it?')}</h2>
          <div className="space-y-2">
            {shop.pickup_enabled && option('pickup', Store, t('Levantar na loja de Alverca', 'Collect at the Alverca shop'), `${store.address}. ${lang === 'en' ? (store.hours_en || store.hours) : store.hours}`)}
            {shop.delivery_enabled && option('delivery', Truck, t('Entrega ao domicílio', 'Home delivery'),
              fee ? t(`Portes: ${euros(fee, lang)}`, `Delivery: ${euros(fee, lang)}`) : t('Portes grátis', 'Free delivery'))}
          </div>
          <p className="mt-2 rounded-2xl bg-bench px-4 py-3 text-sm text-mute" data-testid="checkout-note">
            {delivery ? (lang === 'en' ? shop.delivery_note_en : shop.delivery_note) : (lang === 'en' ? shop.pickup_note_en : shop.pickup_note)}
          </p>
        </section>

        {delivery && (
          <section className="space-y-3">
            <h2 className="text-xl font-extrabold">{t('Morada de entrega', 'Delivery address')}</h2>
            <Field label={t('Morada', 'Address')}><input className="input" value={form.line1} maxLength={160} autoComplete="street-address" onChange={(e) => set('line1', e.target.value)} data-testid="checkout-line1" /></Field>
            <div className="grid grid-cols-5 gap-3">
              <div className="col-span-2"><Field label={t('Código postal', 'Postcode')}><input className="input" value={form.postal_code} maxLength={8} inputMode="numeric" placeholder="0000-000" autoComplete="postal-code" onChange={(e) => set('postal_code', e.target.value)} data-testid="checkout-postcode" /></Field></div>
              <div className="col-span-3"><Field label={t('Localidade', 'Town')}><input className="input" value={form.city} maxLength={80} autoComplete="address-level2" onChange={(e) => set('city', e.target.value)} data-testid="checkout-city" /></Field></div>
            </div>
          </section>
        )}

        <section className="space-y-3">
          <h2 className="text-xl font-extrabold">{t('Os seus dados', 'Your details')}</h2>
          <Field label={t('Nome', 'Name')}><input className="input" value={form.name} maxLength={100} autoComplete="name" onChange={(e) => set('name', e.target.value)} data-testid="checkout-name" /></Field>
          <Field label={t('Telemóvel', 'Phone')} hint={t('Para avisarmos quando estiver pronta.', 'So we can tell you when it is ready.')}
            error={form.phone && !PHONE.test(form.phone.trim()) ? t('Número inválido', 'That number does not look right') : ''}>
            <input className="input" type="tel" inputMode="tel" value={form.phone} maxLength={24} autoComplete="tel" placeholder="+351" onChange={(e) => set('phone', e.target.value)} data-testid="checkout-phone" />
          </Field>
          <Field label={t('Nota para a loja (opcional)', 'Note for the shop (optional)')}><textarea className="input !min-h-[84px]" value={form.notes} maxLength={500} onChange={(e) => set('notes', e.target.value)} data-testid="checkout-notes" /></Field>
        </section>

        <section>
          <h2 className="mb-2 text-xl font-extrabold">{t('Resumo', 'Summary')}</h2>
          <ul className="space-y-1.5 text-base">
            {lines.map(({ product, qty }) => (
              <li key={product.id} className="flex justify-between gap-3"><span className="min-w-0">{qty} × {lang === 'en' ? product.name_en : product.name}</span><span className="num shrink-0 font-semibold">{euros(product.price_cents * qty, lang)}</span></li>
            ))}
            {delivery && <li className="flex justify-between text-mute"><span>{t('Portes', 'Delivery')}</span><span className="num">{euros(fee, lang)}</span></li>}
          </ul>
          <div className="hairline mt-3 flex items-baseline justify-between pt-3"><span className="text-base font-bold">{t('Total', 'Total')}</span><span className="num text-2xl font-extrabold" data-testid="checkout-total">{euros(total, lang)}</span></div>
        </section>
        {error && <Notice tone="alert">{error}</Notice>}
      </div>
    </Screen>
  );
}
