import { useEffect, useState } from 'react';
import { Navigate, useLocation, useNavigate, useParams } from 'react-router-dom';
import { CircleCheck, MapPin, Phone } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { dateTime, euros } from '../lib/format.js';
import { OrderTicket } from '../components/Ticket.jsx';
import { Card, Loading, Notice, Screen, Sheet, Spinner } from '../components/ui.jsx';

export default function OrderDetail() {
  const { id } = useParams();
  const { t, lang, user, config, loadCatalog, toast } = useApp();
  const location = useLocation();
  const navigate = useNavigate();
  const [order, setOrder] = useState(null);
  const [error, setError] = useState('');
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!user) return undefined;
    let alive = true;
    Api.order(id).then((data) => alive && setOrder(data)).catch((problem) => alive && setError(errorText(problem, t)));
    return () => { alive = false; };
  }, [id, user]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!user) return <Navigate to="/account/login" replace state={{ next: `/orders/${id}` }} />;

  const cancel = async () => {
    setBusy(true);
    try {
      setOrder(await Api.cancelOrder(id));
      loadCatalog(true).catch(() => {});
      toast(t('Encomenda cancelada', 'Order cancelled'));
      setAsking(false);
    } catch (problem) {
      toast(errorText(problem, t), 'error');
    } finally {
      setBusy(false);
    }
  };
  const { store, shop } = config;
  const placed = location.state && location.state.placed;

  return (
    <Screen title={order ? order.number : t('Encomenda', 'Order')} onBack={() => navigate(placed ? '/shop' : -1)}>
      {error && <Notice tone="alert">{error}</Notice>}
      {!order && !error && <Loading />}
      {order && (
        <div className="space-y-5 pt-1" data-testid="order-detail">
          {placed && order.status === 'new' && (
            <Notice tone="ok" icon={CircleCheck} title={t('Encomenda feita', 'Order placed')}>
              {t('A loja confirma-a em breve. Avisamos quando estiver pronta.', 'The shop will confirm it soon. We will tell you when it is ready.')}
            </Notice>
          )}
          <OrderTicket order={order} />
          <Card className="px-4 py-1">
            <ul className="divide-y divide-line">
              {order.items.map((item) => (
                <li key={item.product_id} className="flex justify-between gap-3 py-3 text-base">
                  <span className="min-w-0">{item.qty} × {lang === 'en' ? item.name_en : item.name}</span>
                  <span className="num shrink-0 font-semibold">{euros(item.price_cents * item.qty, lang)}</span>
                </li>
              ))}
              {order.delivery_cents > 0 && <li className="flex justify-between py-3 text-mute"><span>{t('Portes', 'Delivery')}</span><span className="num">{euros(order.delivery_cents, lang)}</span></li>}
              <li className="flex items-baseline justify-between py-3"><span className="font-bold">{t('Total', 'Total')}</span><span className="num text-xl font-extrabold" data-testid="order-total">{euros(order.total_cents, lang)}</span></li>
            </ul>
          </Card>
          {order.fulfilment === 'pickup' ? (
            <Card className="p-4">
              <h2 className="text-lg font-extrabold">{t('Levantamento na loja', 'Collect at the shop')}</h2>
              <p className="mt-2 flex gap-2.5"><MapPin size={19} className="mt-0.5 shrink-0 text-teal" />{store.address}</p>
              <p className="mt-1 pl-[29px] text-mute">{lang === 'en' ? (store.hours_en || store.hours) : store.hours}</p>
              <p className="mt-3 rounded-xl bg-bench px-3 py-2.5 text-sm">{lang === 'en' ? shop.pickup_note_en : shop.pickup_note}</p>
              <div className="mt-3 flex gap-2">
                {store.maps_url && <a href={store.maps_url} target="_blank" rel="noopener noreferrer" className="btn btn-quiet btn-small flex-1">{t('Como chegar', 'Directions')}</a>}
                {store.phone && <a href={`tel:${store.phone.replace(/\s/g, '')}`} className="btn btn-quiet btn-small flex-1"><Phone size={16} />{t('Ligar', 'Call')}</a>}
              </div>
            </Card>
          ) : (
            <Card className="p-4">
              <h2 className="text-lg font-extrabold">{t('Entrega', 'Delivery')}</h2>
              {order.address && <p className="mt-2">{order.address.line1}, {order.address.postal_code} {order.address.city}</p>}
              <p className="mt-3 rounded-xl bg-bench px-3 py-2.5 text-sm">{lang === 'en' ? shop.delivery_note_en : shop.delivery_note}</p>
            </Card>
          )}
          <p className="text-sm text-mute">{t('Feita em', 'Placed on')} {dateTime(order.created_at, lang)}</p>
          {order.status === 'new' && <button type="button" className="btn btn-quiet btn-block !text-alert" onClick={() => setAsking(true)} data-testid="order-cancel">{t('Cancelar encomenda', 'Cancel order')}</button>}
        </div>
      )}
      <Sheet open={asking} onClose={() => setAsking(false)} title={t('Cancelar esta encomenda?', 'Cancel this order?')}
        footer={(
          <div className="flex gap-3">
            <button type="button" className="btn btn-quiet flex-1" onClick={() => setAsking(false)}>{t('Manter', 'Keep it')}</button>
            <button type="button" className="btn btn-alert flex-1" onClick={cancel} disabled={busy} data-testid="order-cancel-confirm">{busy ? <Spinner /> : t('Cancelar encomenda', 'Cancel order')}</button>
          </div>
        )}>
        <p className="text-mute">{t('Os artigos voltam a ficar disponíveis na loja.', 'The items go back on sale.')}</p>
      </Sheet>
    </Screen>
  );
}
