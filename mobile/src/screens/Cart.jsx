import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { ShoppingBag, Trash2 } from 'lucide-react';
import { errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { euros } from '../lib/format.js';
import { ProductArt } from '../components/art.jsx';
import { Empty, Loading, Notice, Screen, Stepper } from '../components/ui.jsx';

// The basket with today's prices and stock: what is in it, what changed since it was filled.
export function useBasket() {
  const { cart, catalog } = useApp();
  const lines = [];
  const gone = [];
  Object.entries(cart).forEach(([id, qty]) => {
    const product = catalog?.products.find((p) => p.id === id);
    if (!product || product.max_qty <= 0) gone.push(id);
    else lines.push({ product, qty: Math.min(qty, product.max_qty), wanted: qty });
  });
  const subtotal = lines.reduce((sum, line) => sum + line.product.price_cents * line.qty, 0);
  return { lines, gone, subtotal };
}

export default function Cart() {
  const { t, lang, catalog, loadCatalog, setQty, config } = useApp();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  useEffect(() => { loadCatalog(true).catch((problem) => setError(errorText(problem, t))); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const { lines, gone, subtotal } = useBasket();

  // Things that sold out, or of which fewer are left than were chosen, are put right once the catalogue is known.
  useEffect(() => {
    if (!catalog) return;
    gone.forEach((id) => setQty(id, 0));
    lines.filter((line) => line.qty !== line.wanted).forEach((line) => setQty(line.product.id, line.qty));
  }, [catalog]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!catalog) return <Screen title={t('Carrinho', 'Basket')}>{error ? <Notice tone="alert">{error}</Notice> : <Loading />}</Screen>;
  if (lines.length === 0) {
    return (
      <Screen title={t('Carrinho', 'Basket')}>
        <Empty icon={ShoppingBag} title={t('O carrinho está vazio', 'Your basket is empty')} text={t('Escolha uma capa ou uma película para o seu telemóvel.', 'Pick a case or a screen protector for your phone.')}>
          <Link to="/shop" className="btn btn-primary btn-block" data-testid="cart-go-shop">{t('Ver a loja', 'Go to the shop')}</Link>
        </Empty>
      </Screen>
    );
  }
  return (
    <Screen title={t('Carrinho', 'Basket')}
      footer={(
        <>
          <div className="mb-3 flex items-baseline justify-between">
            <span className="text-base text-mute">{t('Subtotal', 'Subtotal')}</span>
            <span className="num text-2xl font-extrabold" data-testid="cart-subtotal">{euros(subtotal, lang)}</span>
          </div>
          <button type="button" className="btn btn-primary btn-block" disabled={!config.shop.enabled} onClick={() => navigate('/checkout')} data-testid="cart-checkout">{t('Continuar', 'Continue')}</button>
        </>
      )}>
      {gone.length > 0 && <div className="mb-3"><Notice tone="warn">{t('Um produto esgotou e saiu do carrinho.', 'One product sold out and was removed from your basket.')}</Notice></div>}
      <ul className="divide-y divide-line">
        {lines.map(({ product, qty }) => (
          <li key={product.id} className="flex gap-3 py-4" data-testid={`cart-line-${product.id}`}>
            <Link to={`/shop/p/${product.id}`} className="h-20 w-20 shrink-0 overflow-hidden rounded-2xl"><ProductArt product={product} size={30} /></Link>
            <div className="min-w-0 flex-1">
              <p className="text-base font-semibold leading-tight">{lang === 'en' ? product.name_en : product.name}</p>
              <p className="num mt-1 text-base font-extrabold">{euros(product.price_cents * qty, lang)}</p>
              <div className="mt-2 flex items-center justify-between">
                <Stepper value={qty} max={product.max_qty} onChange={(value) => setQty(product.id, value)} label={t('Quantidade', 'Quantity')} />
                <button type="button" className="grid h-11 w-11 place-items-center rounded-full text-mute active:bg-bench" onClick={() => setQty(product.id, 0)} aria-label={t('Remover', 'Remove')} data-testid={`cart-remove-${product.id}`}><Trash2 size={19} /></button>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </Screen>
  );
}
