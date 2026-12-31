import { useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { Link } from '../components/Go.jsx';
import { Wrench } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { dateOnly } from '../lib/format.js';
import { RepairTicket } from '../components/Ticket.jsx';
import { Empty, Loading, Notice, Screen } from '../components/ui.jsx';

export default function Repairs() {
  const { t, lang, user } = useApp();
  const [items, setItems] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    if (!user) return undefined;
    let alive = true;
    Api.repairs().then((r) => alive && setItems(r.items)).catch((problem) => alive && setError(errorText(problem, t)));
    return () => { alive = false; };
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!user) return <Navigate to="/account/login" replace state={{ next: '/repairs' }} />;
  return (
    <Screen title={t('Os meus pedidos de reparação', 'My repair requests')}>
      {error && <Notice tone="alert">{error}</Notice>}
      {!items && !error && <Loading />}
      {items && items.length === 0 && (
        <Empty icon={Wrench} title={t('Ainda não fez nenhum pedido', 'No requests yet')} text={t('Quando pedir um orçamento, acompanha aqui cada passo.', 'When you ask for a quote, you follow each step here.')}>
          <Link to="/repair" className="btn btn-primary btn-block">{t('Pedir orçamento', 'Request a quote')}</Link>
        </Empty>
      )}
      <div className="space-y-4 pt-2">
        {items && items.map((repair) => (
          <div key={repair.id}>
            <RepairTicket repair={repair} to={`/repairs/${repair.id}`} />
            <p className="mt-1.5 px-1 text-xs text-mute">{t('Pedido em', 'Requested on')} {dateOnly(repair.created_at, lang)}</p>
          </div>
        ))}
      </div>
    </Screen>
  );
}
