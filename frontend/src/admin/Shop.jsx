// "Loja e app": everything the mobile app adds to the shop's daily work.
//   Encomendas  orders placed in the app: confirm, mark as ready, close
//   Produtos    the accessories on sale in the app: prices, stock, photos
//   Definições  whether the shop takes orders, pick-up and delivery, who is told about a new order
// The API behind it is backend/app_shop.py (/api/admin/shop/...). Theft-protection data (photos, locations)
// belongs to each customer and is not shown anywhere in this panel.
import { useState, useEffect, useCallback } from 'react';
import { Search, RefreshCw, ArrowUpRight, Save, Loader2, Trash2, Plus, ImagePlus, X, Phone, MessageCircle, Mail, Package, ShoppingBag, Settings, Inbox, CheckCircle2, AlertCircle, ChevronLeft, ChevronRight } from 'lucide-react';
import { toast } from 'sonner';
import { api, errorText, API_URL } from '../lib/api';
import { AdminHeading } from './Dashboard';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '../components/ui/dialog';
import { Input } from '../components/ui/input';
import { Textarea } from '../components/ui/textarea';
import './shop.css';

const ORDER_STATUS = { new: 'Nova', confirmed: 'Confirmada', ready: 'Pronta para levantar', shipped: 'Enviada', completed: 'Concluída', cancelled: 'Cancelada' };
const euros = (cents) => (Number(cents || 0) / 100).toLocaleString('pt-PT', { style: 'currency', currency: 'EUR' });
const toCents = (text) => { const value = parseFloat(String(text).replace(',', '.')); return Number.isFinite(value) ? Math.round(value * 100) : 0; };
const fromCents = (cents) => (cents ? (cents / 100).toFixed(2).replace('.', ',') : '');
const picture = (url) => (url && url.startsWith('/') ? `${API_URL}${url}` : url);
const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const badgeFor = (status) => (status === 'new' ? '' : status === 'cancelled' ? 'red' : status === 'ready' ? 'amber' : 'gray');

export default function Shop() {
  const [tab, setTab] = useState('orders');
  const [stats, setStats] = useState(null);
  const loadStats = useCallback(() => api.get('/admin/shop/stats').then((r) => setStats(r.data)).catch(() => {}), []);
  useEffect(() => { loadStats(); }, [loadStats]);
  const waiting = stats ? (stats.orders.new || 0) : 0;
  return (
    <>
      <AdminHeading title="A loja, também no telemóvel." description="Encomendas, produtos e definições da app Glenntek." />
      {stats && (
        <div className="stats-grid">
          {[[Inbox, 'Encomendas por confirmar', waiting], [CheckCircle2, 'Prontas para levantar', stats.orders.ready || 0],
            [Package, 'Produtos à venda', stats.products_on_sale], [ShoppingBag, 'Clientes com conta na app', stats.customers]].map(([Icon, label, value], index) => (
            <div className="stat-item" data-testid={`shop-stat-${index}`} key={label}><div><span>{label}</span><Icon size={19} /></div><strong>{value}</strong></div>
          ))}
        </div>
      )}
      <div className="shop-tabs" role="tablist">
        {[['orders', Inbox, 'Encomendas'], ['products', Package, 'Produtos'], ['settings', Settings, 'Definições']].map(([id, Icon, label]) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id} className={tab === id ? 'active' : ''} data-testid={`shop-tab-${id}`} onClick={() => setTab(id)}>
            <Icon size={15} />{label}{id === 'orders' && waiting > 0 && <span className="badge">{waiting}</span>}
          </button>
        ))}
      </div>
      {tab === 'orders' && <Orders onChange={loadStats} />}
      {tab === 'products' && <Products onChange={loadStats} outOfStock={stats ? stats.out_of_stock : 0} />}
      {tab === 'settings' && <ShopSettings stats={stats} />}
    </>
  );
}

// ------------------------------------------------------------------ orders

function Orders({ onChange }) {
  const [data, setData] = useState({ items: [], total: 0 });
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(null);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setBusy(true);
    try { const r = await api.get('/admin/shop/orders', { params: { status, search, page } }); setData(r.data); setError(''); }
    catch (e) { setError(errorText(e)); }
    finally { setBusy(false); }
  }, [status, search, page]);
  useEffect(() => { const timer = setTimeout(load, 200); return () => clearTimeout(timer); }, [load]);

  const save = async (change = {}) => {
    const next = { ...selected, ...change };
    setSaving(true);
    try {
      await api.patch(`/admin/shop/orders/${next.id}`, { status: next.status, admin_notes: next.admin_notes || '', payment_status: next.payment_status });
      toast.success(change.status ? `Encomenda ${next.number}: ${ORDER_STATUS[next.status].toLowerCase()}` : 'Encomenda atualizada');
      setSelected(null); load(); onChange();
    } catch (e) { toast.error(errorText(e)); }
    finally { setSaving(false); }
  };

  const phoneDigits = selected ? String(selected.contact.phone || '').replace(/\D/g, '') : '';
  return (
    <>
      <div className="admin-toolbar">
        <div className="admin-search"><Search size={17} /><input data-testid="orders-search" placeholder="Pesquisar número, nome ou telefone" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} /></div>
        <select data-testid="orders-status-filter" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value="">Todos os estados</option>
          {Object.entries(ORDER_STATUS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        <button className="icon-btn" title="Atualizar" data-testid="orders-refresh" onClick={load}><RefreshCw size={17} /></button>
      </div>
      {error && <p className="form-error" data-testid="orders-error">{error}</p>}
      <div className="admin-section no-padding">
        {busy ? <div className="admin-empty"><Loader2 className="spin" /></div> : data.items.length ? (
          <div className="table-wrap"><table>
            <thead><tr><th>Encomenda</th><th>Cliente</th><th>Artigos</th><th>Total</th><th>Entrega</th><th>Estado</th><th>Recebida</th><th /></tr></thead>
            <tbody>{data.items.map((order) => (
              <tr key={order.id} data-testid={`order-row-${order.number}`}>
                <td><strong>{order.number}</strong></td>
                <td><strong>{order.contact.name}</strong><small>{order.contact.phone}</small></td>
                <td>{order.items.reduce((sum, item) => sum + item.qty, 0)}<small>{order.items[0].name}{order.items.length > 1 ? ` e mais ${order.items.length - 1}` : ''}</small></td>
                <td>{euros(order.total_cents)}<small>{order.payment_status === 'paid' ? 'Pago' : 'Por pagar'}</small></td>
                <td>{order.fulfilment === 'pickup' ? 'Levantamento' : 'Entrega'}</td>
                <td><span className={`badge ${badgeFor(order.status)}`}>{ORDER_STATUS[order.status]}</span></td>
                <td>{new Date(order.created_at).toLocaleDateString('pt-PT')}</td>
                <td><button className="icon-btn" data-testid={`order-open-${order.number}`} title="Abrir encomenda" onClick={() => setSelected({ ...order })}><ArrowUpRight size={18} /></button></td>
              </tr>
            ))}</tbody>
          </table></div>
        ) : (
          <div className="admin-empty" data-testid="orders-empty"><Inbox size={34} /><h3>Ainda não há encomendas.</h3><p>As encomendas feitas na app aparecem aqui. A loja recebe também um email por cada uma, se o indicar nas definições.</p></div>
        )}
      </div>
      <div className="admin-pagination">
        <span>Página {page} de {Math.max(1, Math.ceil(data.total / 30))}</span>
        <button className="icon-btn" data-testid="orders-prev-page" title="Página anterior" disabled={page === 1} onClick={() => setPage((p) => p - 1)}><ChevronLeft size={18} /></button>
        <button className="icon-btn" data-testid="orders-next-page" title="Próxima página" disabled={page * 30 >= data.total} onClick={() => setPage((p) => p + 1)}><ChevronRight size={18} /></button>
      </div>

      <Dialog open={!!selected} onOpenChange={(open) => { if (!open) setSelected(null); }}>
        <DialogContent className="admin-dialog" data-testid="order-dialog">
          <DialogHeader>
            <DialogTitle>Encomenda {selected?.number}</DialogTitle>
            <DialogDescription>{selected && `${new Date(selected.created_at).toLocaleString('pt-PT')} · ${selected.fulfilment === 'pickup' ? 'Levantamento na loja' : 'Entrega ao domicílio'}`}</DialogDescription>
          </DialogHeader>
          {selected && (
            <>
              <div className="shop-lines">
                {selected.items.map((item) => <div key={item.product_id}><span>{item.qty} × {item.name}</span><span>{euros(item.price_cents * item.qty)}</span></div>)}
                {selected.delivery_cents > 0 && <div><span>Entrega</span><span>{euros(selected.delivery_cents)}</span></div>}
                <div><span>Total</span><span data-testid="order-dialog-total">{euros(selected.total_cents)}</span></div>
              </div>
              <div className="lead-details-grid">
                {[['Cliente', selected.contact.name], ['Telefone', selected.contact.phone], ['Email', selected.contact.email],
                  ['Morada de entrega', selected.address ? [selected.address.line1, selected.address.postal_code, selected.address.city].filter(Boolean).join(', ') : '']]
                  .filter(([, value]) => value).map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}
              </div>
              {selected.notes && <div className="lead-description"><span>Nota do cliente</span><p>{selected.notes}</p></div>}
              <div className="lead-contact-links">
                <a className="btn btn-outline" href={`tel:${selected.contact.phone}`}><Phone size={15} />Ligar</a>
                {phoneDigits && <a className="btn btn-whatsapp" href={`https://wa.me/${phoneDigits}?text=${encodeURIComponent(`Olá ${selected.contact.name}, falamos da Glenntek sobre a sua encomenda ${selected.number}.`)}`} target="_blank" rel="noopener noreferrer"><MessageCircle size={15} />WhatsApp</a>}
                {selected.contact.email && <a className="btn btn-outline" href={`mailto:${selected.contact.email}`}><Mail size={15} />Email</a>}
              </div>
              {selected.status !== 'cancelled' && selected.status !== 'completed' && (
                <div className="shop-quick">
                  {selected.status === 'new' && <button className="btn btn-primary" data-testid="order-confirm" disabled={saving} onClick={() => save({ status: 'confirmed' })}>Confirmar encomenda</button>}
                  {['new', 'confirmed'].includes(selected.status) && selected.fulfilment === 'pickup' && <button className="btn btn-outline" data-testid="order-ready" disabled={saving} onClick={() => save({ status: 'ready' })}>Está pronta para levantar</button>}
                  {['new', 'confirmed'].includes(selected.status) && selected.fulfilment === 'delivery' && <button className="btn btn-outline" data-testid="order-shipped" disabled={saving} onClick={() => save({ status: 'shipped' })}>Foi enviada</button>}
                  {['ready', 'shipped'].includes(selected.status) && <button className="btn btn-primary" data-testid="order-complete" disabled={saving} onClick={() => save({ status: 'completed', payment_status: 'paid' })}>Entregue e paga</button>}
                </div>
              )}
              <p className="admin-note">O cliente recebe uma notificação na app sempre que o estado muda. Cancelar devolve os artigos ao stock e não pode ser desfeito.</p>
              <div className="settings-grid">
                <label className="form-field"><span>Estado</span>
                  <select data-testid="order-status" value={selected.status} onChange={(e) => setSelected({ ...selected, status: e.target.value })}>
                    {Object.entries(ORDER_STATUS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                  </select>
                </label>
                <label className="form-field"><span>Pagamento</span>
                  <select data-testid="order-payment" value={selected.payment_status} onChange={(e) => setSelected({ ...selected, payment_status: e.target.value })}>
                    <option value="pending">Por pagar</option><option value="paid">Pago</option>
                  </select>
                </label>
              </div>
              <label className="form-field"><span>Notas internas (o cliente não as vê)</span>
                <Textarea data-testid="order-notes" rows={3} maxLength={5000} value={selected.admin_notes || ''} onChange={(e) => setSelected({ ...selected, admin_notes: e.target.value })} />
              </label>
              <div className="dialog-actions">
                <span />
                <button className="btn btn-primary" data-testid="order-save" disabled={saving} onClick={() => save()}>{saving ? <Loader2 size={16} className="spin" /> : <Save size={16} />}Guardar alterações</button>
              </div>
            </>
          )}
        </DialogContent>
      </Dialog>
    </>
  );
}

// ---------------------------------------------------------------- products

const EMPTY_PRODUCT = { name: '', name_en: '', description: '', description_en: '', category: 'capas', brand: '', models: [], color: '', sku: '', price_cents: 0, compare_at_cents: null,
  stock: 0, images: [], image_urls: [], active: false, featured: false, position: 100 };

function Products({ onChange, outOfStock }) {
  const [data, setData] = useState({ items: [], categories: [] });
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  const [editing, setEditing] = useState(null);       // the product in the dialog, with prices and models as typed text
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);

  const load = useCallback(async () => {
    setBusy(true);
    try { const r = await api.get('/admin/shop/products', { params: { search, category } }); setData(r.data); setError(''); }
    catch (e) { setError(errorText(e)); }
    finally { setBusy(false); }
  }, [search, category]);
  useEffect(() => { const timer = setTimeout(load, 200); return () => clearTimeout(timer); }, [load]);

  const open = (product) => setEditing({ ...EMPTY_PRODUCT, ...product, price: fromCents(product.price_cents), compare: fromCents(product.compare_at_cents), models_text: (product.models || []).join(', ') });
  const set = (key, value) => setEditing((current) => ({ ...current, [key]: value }));
  const categoryName = (id) => (data.categories.find((c) => c.id === id) || {}).name || id;

  const addSamples = async () => {
    try { const r = await api.post('/admin/shop/samples'); toast.success(r.data.added ? `${r.data.added} exemplos adicionados como rascunho` : 'Os exemplos já lá estão'); load(); onChange(); }
    catch (e) { toast.error(errorText(e)); }
  };

  const upload = async (event) => {
    const files = [...event.target.files].slice(0, 6 - editing.images.length);
    event.target.value = '';
    if (!files.length) return;
    setUploading(true);
    try {
      for (const file of files) {
        const body = new FormData();
        body.append('file', file);
        const r = await api.post('/admin/shop/upload', body);
        setEditing((current) => ({ ...current, images: [...current.images, r.data.id], image_urls: [...current.image_urls, r.data.url] }));
      }
    } catch (e) { toast.error(errorText(e)); }
    finally { setUploading(false); }
  };
  const removePhoto = (index) => setEditing((current) => ({ ...current, images: current.images.filter((_, i) => i !== index), image_urls: current.image_urls.filter((_, i) => i !== index) }));

  const save = async (event) => {
    event.preventDefault();
    const price = toCents(editing.price);
    if (price < 1) { toast.error('Indique o preço.'); return; }
    const compare = toCents(editing.compare);
    const body = {
      name: editing.name.trim(), name_en: editing.name_en.trim(), description: editing.description, description_en: editing.description_en, category: editing.category,
      brand: editing.brand.trim(), models: editing.models_text.split(',').map((m) => m.trim()).filter(Boolean), color: editing.color.trim(), sku: editing.sku.trim(),
      price_cents: price, compare_at_cents: compare > price ? compare : null, stock: Math.max(0, parseInt(editing.stock, 10) || 0), images: editing.images,
      active: !!editing.active, featured: !!editing.featured, position: Math.max(0, parseInt(editing.position, 10) || 0),
    };
    setSaving(true);
    try {
      if (editing.id) await api.put(`/admin/shop/products/${editing.id}`, body); else await api.post('/admin/shop/products', body);
      toast.success(body.active ? 'Produto guardado e à venda na app' : 'Produto guardado como rascunho');
      setEditing(null); load(); onChange();
    } catch (e) { toast.error(errorText(e)); }
    finally { setSaving(false); }
  };
  const remove = async () => {
    if (!window.confirm('Eliminar este produto? As encomendas já feitas mantêm o nome e o preço.')) return;
    try { await api.delete(`/admin/shop/products/${editing.id}`); toast.success('Produto eliminado'); setEditing(null); load(); onChange(); }
    catch (e) { toast.error(errorText(e)); }
  };

  return (
    <>
      <div className="admin-toolbar">
        <div className="admin-search"><Search size={17} /><input data-testid="products-search" placeholder="Pesquisar nome, modelo ou referência" value={search} onChange={(e) => setSearch(e.target.value)} /></div>
        <select data-testid="products-category-filter" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">Todas as categorias</option>
          {data.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <button className="btn btn-primary" data-testid="products-new" onClick={() => open(EMPTY_PRODUCT)}><Plus size={16} />Novo produto</button>
      </div>
      {outOfStock > 0 && <p className="admin-note" data-testid="products-out-of-stock">{outOfStock === 1 ? 'Um produto à venda está sem stock' : `${outOfStock} produtos à venda estão sem stock`}: na app aparecem como "Esgotado".</p>}
      {error && <p className="form-error" data-testid="products-error">{error}</p>}
      <div className="admin-section no-padding">
        {busy ? <div className="admin-empty"><Loader2 className="spin" /></div> : data.items.length ? (
          <div className="table-wrap"><table>
            <thead><tr><th>Produto</th><th>Categoria</th><th>Serve em</th><th>Preço</th><th>Stock</th><th>Estado</th><th /></tr></thead>
            <tbody>{data.items.map((product) => (
              <tr key={product.id} data-testid={`product-row-${product.id}`}>
                <td><div className="shop-product-cell">
                  {product.image_urls[0] ? <img className="shop-thumb" src={picture(product.image_urls[0])} alt="" /> : <span className="shop-thumb"><Package size={18} /></span>}
                  <div><strong>{product.name}</strong><small>{product.sku || 'Sem referência'}</small></div>
                </div></td>
                <td>{categoryName(product.category)}</td>
                <td>{product.brand || '—'}<small>{product.models.slice(0, 3).join(', ')}{product.models.length > 3 ? '…' : ''}</small></td>
                <td>{euros(product.price_cents)}</td>
                <td>{product.stock}</td>
                <td><span className={`badge ${!product.active ? 'gray' : product.stock > 0 ? '' : 'amber'}`}>{!product.active ? 'Rascunho' : product.stock > 0 ? 'À venda' : 'Esgotado'}</span></td>
                <td><button className="icon-btn" data-testid={`product-open-${product.id}`} title="Editar produto" onClick={() => open(product)}><ArrowUpRight size={18} /></button></td>
              </tr>
            ))}</tbody>
          </table></div>
        ) : (
          <div className="admin-empty" data-testid="products-empty">
            <Package size={34} /><h3>Ainda não há produtos.</h3>
            <p>Crie o primeiro, ou comece por uma lista de exemplos (capas, películas, cabos) que pode editar. Os exemplos entram como rascunho, sem stock, e não aparecem na app até os pôr à venda.</p>
            <button className="btn btn-outline" data-testid="products-samples" onClick={addSamples}>Adicionar exemplos</button>
          </div>
        )}
      </div>

      <Dialog open={!!editing} onOpenChange={(isOpen) => { if (!isOpen) setEditing(null); }}>
        <DialogContent className="admin-dialog" data-testid="product-dialog">
          <DialogHeader>
            <DialogTitle>{editing?.id ? 'Editar produto' : 'Novo produto'}</DialogTitle>
            <DialogDescription>O que escrever aqui é o que o cliente vê na app.</DialogDescription>
          </DialogHeader>
          {editing && (
            <form onSubmit={save}>
              <div className="settings-grid">
                <label className="form-field"><span>Nome</span><Input data-testid="product-name" value={editing.name} minLength={2} maxLength={120} required onChange={(e) => set('name', e.target.value)} /></label>
                <label className="form-field"><span>Nome em inglês (opcional)</span><Input data-testid="product-name-en" value={editing.name_en} maxLength={120} onChange={(e) => set('name_en', e.target.value)} /></label>
                <label className="form-field"><span>Categoria</span>
                  <select data-testid="product-category" value={editing.category} onChange={(e) => set('category', e.target.value)}>{data.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
                </label>
                <label className="form-field"><span>Marca do telemóvel (ou "Universal")</span><Input data-testid="product-brand" value={editing.brand} maxLength={40} placeholder="Apple, Samsung, Xiaomi…" onChange={(e) => set('brand', e.target.value)} /></label>
                <label className="form-field shop-form-wide"><span>Modelos em que serve, separados por vírgulas</span><Input data-testid="product-models" value={editing.models_text} placeholder="iPhone 15, iPhone 15 Pro" onChange={(e) => set('models_text', e.target.value)} /></label>
                <label className="form-field"><span>Preço (€)</span><Input data-testid="product-price" value={editing.price} inputMode="decimal" placeholder="12,90" required onChange={(e) => set('price', e.target.value)} /></label>
                <label className="form-field"><span>Preço anterior, se estiver em promoção (€)</span><Input data-testid="product-compare" value={editing.compare} inputMode="decimal" onChange={(e) => set('compare', e.target.value)} /></label>
                <label className="form-field"><span>Stock (unidades na loja)</span><Input data-testid="product-stock" type="number" min={0} value={editing.stock} onChange={(e) => set('stock', e.target.value)} /></label>
                <label className="form-field"><span>Cor (opcional)</span><Input data-testid="product-color" value={editing.color} maxLength={40} onChange={(e) => set('color', e.target.value)} /></label>
                <label className="form-field"><span>Referência interna (opcional)</span><Input data-testid="product-sku" value={editing.sku} maxLength={40} onChange={(e) => set('sku', e.target.value)} /></label>
                <label className="form-field"><span>Ordem na lista (menor aparece primeiro)</span><Input data-testid="product-position" type="number" min={0} value={editing.position} onChange={(e) => set('position', e.target.value)} /></label>
                <label className="form-field shop-form-wide"><span>Descrição</span><Textarea data-testid="product-description" rows={3} maxLength={3000} value={editing.description} onChange={(e) => set('description', e.target.value)} /></label>
                <label className="form-field shop-form-wide"><span>Descrição em inglês (opcional)</span><Textarea data-testid="product-description-en" rows={3} maxLength={3000} value={editing.description_en} onChange={(e) => set('description_en', e.target.value)} /></label>
              </div>
              <div className="form-field" style={{ marginTop: 18 }}>
                <span>Fotografias (até 6; a primeira é a da lista)</span>
                <div className="shop-photos">
                  {editing.image_urls.map((url, index) => (
                    <div className="shop-photo" key={editing.images[index]}><img src={picture(url)} alt="" /><button type="button" title="Retirar fotografia" onClick={() => removePhoto(index)}><X size={13} /></button></div>
                  ))}
                  {editing.images.length < 6 && (
                    <label className="shop-photo-add" data-testid="product-photo-add">
                      {uploading ? <Loader2 size={18} className="spin" /> : <ImagePlus size={18} />}Adicionar
                      <input type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={upload} disabled={uploading} />
                    </label>
                  )}
                </div>
              </div>
              <label className="settings-check"><input data-testid="product-active" type="checkbox" checked={!!editing.active} onChange={(e) => set('active', e.target.checked)} /><span>À venda na app<small>Desligado, o produto fica como rascunho e os clientes não o veem.</small></span></label>
              <label className="settings-check"><input data-testid="product-featured" type="checkbox" checked={!!editing.featured} onChange={(e) => set('featured', e.target.checked)} /><span>Destacar no início da loja</span></label>
              <div className="dialog-actions">
                {editing.id ? <button type="button" className="btn btn-danger" data-testid="product-delete" onClick={remove}><Trash2 size={16} />Eliminar</button> : <span />}
                <button className="btn btn-primary" data-testid="product-save" disabled={saving || uploading}>{saving ? <Loader2 size={16} className="spin" /> : <Save size={16} />}Guardar produto</button>
              </div>
            </form>
          )}
        </DialogContent>
      </Dialog>
    </>
  );
}

// ---------------------------------------------------------------- settings

function ShopSettings({ stats }) {
  const [form, setForm] = useState(null);
  const [app, setApp] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    api.get('/admin/shop/settings').then((r) => setForm({ ...r.data, fee: fromCents(r.data.delivery_fee_cents), free_from: fromCents(r.data.free_delivery_from_cents) })).catch((e) => setError(errorText(e)));
    api.get('/app/config').then((r) => setApp(r.data)).catch(() => {});
  }, []);
  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }));
  const save = async (event) => {
    event.preventDefault(); setBusy(true); setError('');
    try {
      const { fee, free_from: freeFrom, ...rest } = form;
      await api.put('/admin/shop/settings', { ...rest, order_email: rest.order_email || null, delivery_fee_cents: toCents(fee), free_delivery_from_cents: toCents(freeFrom) });
      toast.success('Definições da loja guardadas');
    } catch (e) { setError(errorText(e)); }
    finally { setBusy(false); }
  };
  if (!form) return error ? <p className="form-error" data-testid="shop-settings-load-error">{error}</p> : <Loader2 className="spin" />;
  const check = (key, label, note) => (
    <label className="settings-check"><input data-testid={`shop-settings-${key}`} type="checkbox" checked={!!form[key]} onChange={(e) => set(key, e.target.checked)} /><span>{label}{note && <small>{note}</small>}</span></label>
  );
  return (
    <form className="settings-form" onSubmit={save}>
      <section className="admin-section">
        <div className="admin-section-title"><h2><ShoppingBag size={19} />Encomendas na app</h2></div>
        {check('enabled', 'A loja da app aceita encomendas', 'Desligado, os clientes continuam a ver os produtos, mas não podem encomendar.')}
        {check('pickup_enabled', 'Levantamento na loja', 'O cliente encomenda na app e paga quando vem buscar.')}
        {check('delivery_enabled', 'Entrega ao domicílio', 'A loja combina o pagamento e a entrega com o cliente. Ative só quando tiver essa rotina montada.')}
        <div className="settings-grid" style={{ marginTop: 18 }}>
          <label className="form-field"><span>Custo de entrega (€)</span><Input data-testid="shop-settings-fee" value={form.fee} inputMode="decimal" placeholder="0,00" onChange={(e) => set('fee', e.target.value)} /></label>
          <label className="form-field"><span>Entrega grátis a partir de (€, vazio = nunca)</span><Input data-testid="shop-settings-free-from" value={form.free_from} inputMode="decimal" onChange={(e) => set('free_from', e.target.value)} /></label>
          <label className="form-field"><span>Texto mostrado no levantamento</span><Input data-testid="shop-settings-pickup-note" value={form.pickup_note} maxLength={300} onChange={(e) => set('pickup_note', e.target.value)} /></label>
          <label className="form-field"><span>O mesmo texto em inglês</span><Input data-testid="shop-settings-pickup-note-en" value={form.pickup_note_en} maxLength={300} onChange={(e) => set('pickup_note_en', e.target.value)} /></label>
          <label className="form-field"><span>Texto mostrado na entrega</span><Input data-testid="shop-settings-delivery-note" value={form.delivery_note} maxLength={300} onChange={(e) => set('delivery_note', e.target.value)} /></label>
          <label className="form-field"><span>O mesmo texto em inglês</span><Input data-testid="shop-settings-delivery-note-en" value={form.delivery_note_en} maxLength={300} onChange={(e) => set('delivery_note_en', e.target.value)} /></label>
        </div>
      </section>
      <section className="admin-section">
        <div className="admin-section-title"><h2><Mail size={19} />Avisos</h2></div>
        <div className="settings-grid">
          <label className="form-field"><span>Email da loja para novas encomendas</span><Input data-testid="shop-settings-order-email" type="email" value={form.order_email || ''} placeholder="Vazio: usa o email das notificações de pedidos" onChange={(e) => set('order_email', e.target.value)} /></label>
        </div>
        {check('order_emails_to_customer', 'Enviar email ao cliente quando a encomenda está pronta, é enviada ou é cancelada', 'A notificação na app é sempre enviada.')}
      </section>
      {app && (
        <section className="admin-section">
          <div className="admin-section-title"><h2><Settings size={19} />Estado da app</h2></div>
          <div className="readiness-list">
            {[[app.features.push, 'Notificações push para os telemóveis', 'Configure FCM (Android) e APNs (iPhone) no servidor'],
              [app.features.password_reset, 'Envio de emails (recuperar palavra-passe, alertas de proteção)', 'Configure o envio de email no servidor'],
              [!!app.store.phone && !!app.store.address, 'Morada e telefone da loja visíveis na app', 'Preencha em Configurações']].map(([ok, label, todo]) => (
              <div key={label}>{ok ? <CheckCircle2 size={19} /> : <AlertCircle size={19} />}<span>{label}</span><span className={`badge ${ok ? '' : 'amber'}`}>{ok ? 'A funcionar' : todo}</span></div>
            ))}
          </div>
          {stats && <p className="admin-note">{count(stats.customers, 'cliente', 'clientes')} com conta, {count(stats.app_repair_requests, 'pedido de reparação feito', 'pedidos de reparação feitos')} na app, {count(stats.protected_devices, 'telemóvel', 'telemóveis')} com proteção ligada. As fotografias e localizações da proteção pertencem a cada cliente e não são visíveis neste painel.</p>}
        </section>
      )}
      {error && <p className="form-error" data-testid="shop-settings-error">{error}</p>}
      <div className="settings-save-bar"><span>As alterações aplicam-se de imediato na app.</span><button className="btn btn-primary" data-testid="shop-settings-save" disabled={busy}>{busy ? <Loader2 className="spin" size={16} /> : <Save size={16} />}Guardar definições</button></div>
    </form>
  );
}
