// The accessories shop: cases, screen protectors, chargers. Filtered to the customer's own phone when they say which it is.
import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { Search, ShoppingBag, Smartphone, Store } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { euros } from '../lib/format.js';
import { ProductArt } from '../components/art.jsx';
import { Empty, Loading, Notice, Sheet } from '../components/ui.jsx';

export function fitsDevice(product, brand, model) {
  if (!brand) return true;
  if (!product.brand || product.brand === 'Universal') return true;
  if (product.brand !== brand) return false;
  if (!model || !product.models.length) return true;
  return product.models.includes(model);
}

export function ProductCard({ product }) {
  const { t, lang } = useApp();
  const soldOut = product.max_qty <= 0;
  return (
    <Link to={`/shop/p/${product.id}`} className="block overflow-hidden rounded-tile border border-line bg-white active:opacity-80" data-testid={`product-${product.id}`}>
      <div className="relative aspect-square">
        <ProductArt product={product} />
        {soldOut && <span className="absolute left-2 top-2 rounded-full bg-ink/80 px-2.5 py-1 text-xs font-bold text-white">{t('Esgotado', 'Sold out')}</span>}
        {!soldOut && product.compare_at_cents && <span className="absolute left-2 top-2 rounded-full bg-alert px-2.5 py-1 text-xs font-bold text-white">{t('Promoção', 'Offer')}</span>}
      </div>
      <div className="p-3">
        <p className="line-clamp-2 min-h-[34px] text-sm font-semibold !leading-[17px]">{lang === 'en' ? product.name_en : product.name}</p>
        <p className="mt-1.5 flex items-baseline gap-2">
          <span className="num text-lg font-extrabold">{euros(product.price_cents, lang)}</span>
          {product.compare_at_cents && <span className="num text-xs text-mute line-through">{euros(product.compare_at_cents, lang)}</span>}
        </p>
      </div>
    </Link>
  );
}

export default function Shop() {
  const { t, lang, user, setUser, config, loadCatalog, catalog, cartCount } = useApp();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [category, setCategory] = useState('');
  const [query, setQuery] = useState('');
  const [picker, setPicker] = useState(false);
  const [mine, setMine] = useState({ brand: user?.my_brand || '', model: user?.my_model || '' });

  useEffect(() => { loadCatalog(true).catch((problem) => setError(errorText(problem, t))); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (user) setMine({ brand: user.my_brand || '', model: user.my_model || '' }); }, [user]);

  // Which brands and models the catalogue has something for.
  const phones = useMemo(() => {
    const byBrand = {};
    (catalog?.products || []).forEach((p) => {
      if (!p.brand || p.brand === 'Universal') return;
      byBrand[p.brand] = byBrand[p.brand] || new Set();
      p.models.forEach((m) => byBrand[p.brand].add(m));
    });
    return Object.fromEntries(Object.entries(byBrand).map(([brand, models]) => [brand, [...models].sort()]));
  }, [catalog]);

  const choosePhone = (brand, model) => {
    setMine({ brand, model });
    setPicker(false);
    if (user) Api.updateMe({ my_brand: brand, my_model: model }).then(setUser).catch(() => {});
  };

  const shown = useMemo(() => {
    const words = query.trim().toLowerCase();
    return (catalog?.products || []).filter((p) => (!category || p.category === category) && fitsDevice(p, mine.brand, mine.model)
      && (!words || `${p.name} ${p.name_en} ${p.brand} ${p.models.join(' ')}`.toLowerCase().includes(words)));
  }, [catalog, category, query, mine]);

  const categories = (catalog?.categories || []).filter((c) => c.count > 0);
  const phoneLabel = mine.model || mine.brand;

  return (
    <div className="flex h-full flex-col" data-testid="shop-screen">
      <header className="shrink-0 px-5" style={{ paddingTop: 'calc(var(--top) + 14px)' }}>
        <div className="flex items-center justify-between">
          <h1 className="text-3xl font-extrabold">{t('Loja', 'Shop')}</h1>
          <Link to="/cart" className="relative grid h-11 w-11 place-items-center rounded-full border border-line bg-white" aria-label={t('Carrinho', 'Basket')} data-testid="shop-cart">
            <ShoppingBag size={21} />
            {cartCount > 0 && <span className="num absolute -right-1 -top-1 grid h-5 min-w-5 place-items-center rounded-full bg-alert px-1 text-xs font-bold text-white">{cartCount}</span>}
          </Link>
        </div>
        <label className="relative mt-3 block">
          <Search size={19} className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-mute" />
          <input className="input !pl-11" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder={t('Procurar capas, películas, cabos…', 'Search cases, protectors, cables…')}
            aria-label={t('Procurar', 'Search')} data-testid="shop-search" />
        </label>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto pb-8">
        <div className="px-5 pt-3">
          <button type="button" onClick={() => setPicker(true)} className="flex w-full items-center gap-3 rounded-2xl bg-teal-soft px-4 py-3 text-left" data-testid="shop-my-phone">
            <Smartphone size={20} className="shrink-0 text-teal-deep" />
            <span className="min-w-0 flex-1 text-sm">
              {phoneLabel
                ? <>{t('A mostrar o que serve no seu ', 'Showing what fits your ')}<strong>{phoneLabel}</strong></>
                : t('Diga-nos qual é o seu telemóvel e mostramos só o que serve', 'Tell us which phone you have and we show only what fits')}
            </span>
            <span className="shrink-0 text-sm font-bold text-teal-deep">{phoneLabel ? t('Mudar', 'Change') : t('Escolher', 'Choose')}</span>
          </button>
        </div>

        {categories.length > 1 && (
          <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto px-5 pb-1" role="tablist" aria-label={t('Categorias', 'Categories')}>
            <button type="button" className="chip" role="tab" aria-selected={category === ''} onClick={() => setCategory('')} data-testid="shop-cat-all">{t('Tudo', 'All')}</button>
            {categories.map((c) => (
              <button type="button" key={c.id} className="chip" role="tab" aria-selected={category === c.id} onClick={() => setCategory(c.id)} data-testid={`shop-cat-${c.id}`}>{lang === 'en' ? c.name_en : c.name}</button>
            ))}
          </div>
        )}

        <div className="px-5 pt-3">
          {!config.shop.enabled && <Notice tone="warn" icon={Store}>{t('A loja online está fechada de momento. Pode ver os produtos e comprar na loja de Alverca.', 'The online shop is closed at the moment. You can browse here and buy at the Alverca shop.')}</Notice>}
          {error && !catalog && <Notice tone="alert" action={<button type="button" className="btn btn-quiet btn-small" onClick={() => { setError(''); loadCatalog(true).catch((problem) => setError(errorText(problem, t))); }}>{t('Tentar de novo', 'Try again')}</button>}>{error}</Notice>}
          {!catalog && !error && <Loading />}
          {catalog && catalog.products.length === 0 && (
            <Empty icon={ShoppingBag} title={t('O catálogo está a ser preparado', 'The catalogue is being prepared')} text={t('Entretanto, passe pela loja de Alverca ou ligue-nos.', 'In the meantime, visit the Alverca shop or call us.')} />
          )}
          {catalog && catalog.products.length > 0 && shown.length === 0 && (
            <Empty icon={Search} title={t('Nada encontrado', 'Nothing found')} text={t('Experimente outra palavra, outra categoria ou outro telemóvel.', 'Try another word, another category or another phone.')}>
              <button type="button" className="btn btn-quiet btn-block" onClick={() => { setQuery(''); setCategory(''); setMine({ brand: '', model: '' }); }} data-testid="shop-clear">{t('Ver tudo', 'Show everything')}</button>
            </Empty>
          )}
          <div className="grid grid-cols-2 gap-3" data-testid="shop-grid">
            {shown.map((product) => <ProductCard key={product.id} product={product} />)}
          </div>
        </div>
      </div>

      <Sheet open={picker} onClose={() => setPicker(false)} title={t('Qual é o seu telemóvel?', 'Which phone do you have?')}>
        <button type="button" className="mb-3 w-full rounded-2xl border border-line px-4 py-3 text-left text-base font-semibold" onClick={() => choosePhone('', '')} data-testid="phone-any">{t('Mostrar para todos os equipamentos', 'Show for every device')}</button>
        {Object.keys(phones).length === 0 && <p className="py-4 text-mute">{t('Ainda não há modelos no catálogo.', 'There are no models in the catalogue yet.')}</p>}
        {Object.entries(phones).map(([brand, models]) => (
          <div key={brand} className="mb-4">
            <h3 className="mb-2 text-sm font-bold text-mute">{brand}</h3>
            <div className="flex flex-wrap gap-2">
              <button type="button" className="chip" aria-pressed={mine.brand === brand && !mine.model} onClick={() => choosePhone(brand, '')} data-testid={`phone-${brand}`}>{t('Todos', 'All')} {brand}</button>
              {models.map((model) => (
                <button type="button" key={model} className="chip" aria-pressed={mine.brand === brand && mine.model === model} onClick={() => choosePhone(brand, model)} data-testid={`phone-${model}`}>{model}</button>
              ))}
            </div>
          </div>
        ))}
        {!user && <p className="mt-2 text-sm text-mute">{t('Com sessão iniciada, a app lembra-se do seu telemóvel. ', 'When you are signed in, the app remembers your phone. ')}<button type="button" className="font-bold text-teal underline" onClick={() => navigate('/account/login', { state: { next: '/shop' } })}>{t('Iniciar sessão', 'Sign in')}</button></p>}
      </Sheet>
    </div>
  );
}
