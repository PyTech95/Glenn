import { useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { Package } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { dateOnly } from '../lib/format.js';
import { OrderTicket } from '../components/Ticket.jsx';
import { Empty, Loading, Notice, Screen } from '../components/ui.jsx';

export default function Orders() {
  const { t, lang, user } = useApp();
  const [items, setItems] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    if (!user) return undefined;
    let alive = true;
    Api.orders().then((r) => alive && setItems(r.items)).catch((problem) => alive && setError(errorText(problem, t)));
    return () => { alive = false; };
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!user) return <Navigate to="/account/login" replace state={{ next: '/orders' }} />;
  return (
    <Screen title={t('As minhas encomendas', 'My orders')}>
      {error && <Notice tone="alert">{error}</Notice>}
      {!items && !error && <Loading />}
      {items && items.length === 0 && (
        <Empty icon={Package} title={t('Ainda não fez encomendas', 'No orders yet')} text={t('As suas encomendas aparecem aqui, com o estado de cada uma.', 'Your orders appear here, each with its status.')}>
          <Link to="/shop" className="btn btn-primary btn-block">{t('Ver a loja', 'Go to the shop')}</Link>
        </Empty>
      )}
      <div className="space-y-4 pt-2">
        {items && items.map((order) => (
          <div key={order.id}>
            <OrderTicket order={order} to={`/orders/${order.id}`} />
            <p className="mt-1.5 px-1 text-xs text-mute">{dateOnly(order.created_at, lang)}</p>
          </div>
        ))}
      </div>
    </Screen>
  );
}
