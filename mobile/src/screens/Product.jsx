import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { PackageX, ShoppingBag } from 'lucide-react';
import { errorText, mediaUrl } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { euros } from '../lib/format.js';
import { ProductArt } from '../components/art.jsx';
import { Empty, Loading, Notice, Screen, Stepper } from '../components/ui.jsx';

export default function Product() {
  const { id } = useParams();
  const { t, lang, catalog, loadCatalog, cart, setQty, toast, cartCount, config } = useApp();
  const [error, setError] = useState('');
  const [qty, setQtyLocal] = useState(1);
  useEffect(() => { loadCatalog().catch((problem) => setError(errorText(problem, t))); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const product = catalog?.products.find((p) => p.id === id);
  const inCart = cart[id] || 0;
  const cartButton = (
    <Link to="/cart" className="relative mr-2 grid h-11 w-11 place-items-center rounded-full" aria-label={t('Carrinho', 'Basket')} data-testid="product-cart">
      <ShoppingBag size={22} />
      {cartCount > 0 && <span className="num absolute right-0 top-0 grid h-5 min-w-5 place-items-center rounded-full bg-alert px-1 text-xs font-bold text-white">{cartCount}</span>}
    </Link>
  );

  if (!catalog) return <Screen title="" action={cartButton}>{error ? <Notice tone="alert">{error}</Notice> : <Loading />}</Screen>;
  if (!product) {
    return (
      <Screen title="" action={cartButton}>
        <Empty icon={PackageX} title={t('Este produto já não está à venda', 'This product is no longer on sale')}>
          <Link to="/shop" className="btn btn-primary btn-block">{t('Ver a loja', 'Go to the shop')}</Link>
        </Empty>
      </Screen>
    );
  }

  const left = Math.max(0, product.max_qty - inCart);
  const soldOut = product.max_qty <= 0;
  const add = () => {
    setQty(product.id, inCart + qty);
    setQtyLocal(1);
    toast(t('Adicionado ao carrinho', 'Added to basket'));
  };
  const stock = soldOut ? [t('Esgotado', 'Sold out'), 'text-mute'] : product.max_qty <= 2 ? [t('Últimas unidades', 'Last few left'), 'text-amber'] : [t('Em stock', 'In stock'), 'text-leaf'];

  return (
    <Screen title="" action={cartButton} tone="white" flush
      footer={soldOut ? (
        <button type="button" className="btn btn-quiet btn-block" disabled>{t('Esgotado', 'Sold out')}</button>
      ) : left === 0 ? (
        <Link to="/cart" className="btn btn-primary btn-block" data-testid="product-go-cart">{t('Ver o carrinho', 'See the basket')}</Link>
      ) : (
        <div className="flex items-center gap-3">
          <Stepper value={Math.min(qty, left)} max={left} onChange={setQtyLocal} label={t('Quantidade', 'Quantity')} />
          <button type="button" className="btn btn-primary flex-1" onClick={add} disabled={!config.shop.enabled} data-testid="product-add">
            {t('Adicionar', 'Add')}<span className="num">{euros(product.price_cents * Math.min(qty, left), lang)}</span>
          </button>
        </div>
      )}>
      {product.images.length > 1 ? (
        <div className="no-scrollbar flex snap-x snap-mandatory overflow-x-auto" data-testid="product-gallery">
          {product.images.map((image) => <img key={image} src={mediaUrl(image)} alt="" className="aspect-square w-full shrink-0 snap-center bg-bench object-cover" />)}
        </div>
      ) : (
        <div className="aspect-square w-full"><ProductArt product={product} size={96} /></div>
      )}
      <div className="px-5 pb-8 pt-5">
        <p className={`text-sm font-bold ${stock[1]}`} data-testid="product-stock">{stock[0]}</p>
        <h1 className="mt-1 text-2xl font-extrabold leading-tight" data-testid="product-name">{lang === 'en' ? product.name_en : product.name}</h1>
        <p className="mt-2 flex items-baseline gap-2.5">
          <span className="num text-3xl font-extrabold">{euros(product.price_cents, lang)}</span>
          {product.compare_at_cents && <span className="num text-base text-mute line-through">{euros(product.compare_at_cents, lang)}</span>}
        </p>
        {(product.models.length > 0 || product.brand === 'Universal') && (
          <div className="mt-5">
            <h2 className="mb-2 text-sm font-bold text-mute">{t('Serve em', 'Fits')}</h2>
            <div className="flex flex-wrap gap-2">
              {product.brand === 'Universal' && <span className="rounded-full bg-bench px-3 py-1.5 text-sm font-semibold">{t('Qualquer telemóvel', 'Any phone')}</span>}
              {product.models.map((model) => <span key={model} className="rounded-full bg-bench px-3 py-1.5 text-sm font-semibold">{model}</span>)}
            </div>
          </div>
        )}
        {(product.description || product.color) && (
          <div className="mt-5">
            <h2 className="mb-1.5 text-sm font-bold text-mute">{t('Descrição', 'Description')}</h2>
            <p className="whitespace-pre-line text-base leading-relaxed">{lang === 'en' ? product.description_en : product.description}</p>
            {product.color && <p className="mt-2 text-base">{t('Cor', 'Colour')}: {product.color}</p>}
          </div>
        )}
        {inCart > 0 && <p className="mt-5 text-sm font-semibold text-teal" data-testid="product-in-cart">{t(`Já tem ${inCart} no carrinho.`, `You already have ${inCart} in your basket.`)}</p>}
        <p className="mt-5 rounded-2xl bg-bench px-4 py-3 text-sm text-mute">{lang === 'en' ? config.shop.pickup_note_en : config.shop.pickup_note}</p>
      </div>
    </Screen>
  );
}
