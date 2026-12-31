// What the repair form offers. The `value`s are the same words the website's form stores,
// so requests from the app and from the website read alike in the admin panel.
import { BatteryMedium, Bug, Camera, CircleHelp, Droplets, HardDrive, Keyboard, MonitorSmartphone, Power, Smartphone, Zap, ArrowLeftRight } from 'lucide-react';
import tileIphone from '../assets/devices/tile-iphone.webp';
import tileAndroid from '../assets/devices/tile-android.webp';
import tileTablet from '../assets/devices/tile-tablet.webp';
import tileMacbook from '../assets/devices/tile-macbook.webp';
import tileLaptop from '../assets/devices/tile-laptop.webp';
import tilePc from '../assets/devices/tile-pc.webp';
import tileOther from '../assets/devices/tile-other.webp';

const PHONES = ['Samsung', 'Xiaomi', 'Huawei', 'Google Pixel', 'OnePlus', 'OPPO', 'Motorola'];
const COMPUTERS = ['HP', 'Lenovo', 'ASUS', 'Acer', 'Dell', 'Microsoft Surface'];

export const DEVICES = [
  { value: 'iPhone', pt: 'iPhone', en: 'iPhone', picture: tileIphone, brands: ['Apple'], model: 'iPhone 15', keyboard: false },
  { value: 'Smartphone', pt: 'Telemóvel Android', en: 'Android phone', picture: tileAndroid, brands: PHONES, model: 'Galaxy S24', keyboard: false },
  { value: 'Tablet', pt: 'Tablet', en: 'Tablet', picture: tileTablet, brands: ['Apple', 'Samsung', 'Lenovo', 'Xiaomi', 'Huawei'], model: 'iPad Air', keyboard: false },
  { value: 'MacBook', pt: 'MacBook', en: 'MacBook', picture: tileMacbook, brands: ['Apple'], model: 'MacBook Air M2', keyboard: true },
  { value: 'Portátil', pt: 'Portátil', en: 'Laptop', picture: tileLaptop, brands: COMPUTERS, model: 'IdeaPad 5', keyboard: true },
  { value: 'Computador', pt: 'Computador', en: 'Desktop computer', picture: tilePc, brands: COMPUTERS, model: '', keyboard: true },
  { value: 'Outros dispositivos', pt: 'Outro equipamento', en: 'Something else', picture: tileOther, brands: [], model: '', keyboard: false },
];

export const ISSUES = [
  { value: 'Ecrã', pt: 'Ecrã partido ou sem imagem', en: 'Cracked screen or no picture', icon: Smartphone },
  { value: 'Bateria', pt: 'A bateria dura pouco', en: 'Battery runs out fast', icon: BatteryMedium },
  { value: 'Carregamento', pt: 'Não carrega', en: 'Not charging', icon: Zap },
  { value: 'Câmara', pt: 'Câmara', en: 'Camera', icon: Camera },
  { value: 'Líquidos', pt: 'Caiu em água ou outro líquido', en: 'Liquid damage', icon: Droplets },
  { value: 'Não liga', pt: 'Não liga', en: 'Will not turn on', icon: Power },
  { value: 'Software', pt: 'Lento ou bloqueia', en: 'Slow or freezing', icon: MonitorSmartphone },
  { value: 'Teclado', pt: 'Teclado', en: 'Keyboard', icon: Keyboard, keyboardOnly: true },
  { value: 'Transferência de dados', pt: 'Passar dados para outro equipamento', en: 'Move data to another device', icon: ArrowLeftRight },
  { value: 'Vírus', pt: 'Vírus ou publicidade estranha', en: 'Virus or strange adverts', icon: Bug },
  { value: 'Recuperação de dados', pt: 'Recuperar ficheiros perdidos', en: 'Recover lost files', icon: HardDrive },
  { value: 'Outro', pt: 'Outro problema, ou não sei', en: 'Something else, or not sure', icon: CircleHelp },
];

export const deviceByValue = (value) => DEVICES.find((d) => d.value === value);
export const issueByValue = (value) => ISSUES.find((i) => i.value === value);

// Where a repair stands, in the order the shop moves it along in Admin > Pedidos de orçamento.
// `lost` is how the admin panel calls a request that did not go ahead.
export const REPAIR_STEPS = ['new', 'contacted', 'quote_sent', 'booked', 'in_repair', 'ready', 'completed'];
export const REPAIR_OPEN = ['new', 'contacted', 'quote_sent', 'booked', 'in_repair', 'ready'];
export function repairStepLabels(t) {
  return [t('Recebido', 'Received'), t('Em contacto', 'In contact'), t('Orçamento', 'Quote'), t('Marcada', 'Booked'),
    t('Em reparação', 'In repair'), t('Pronto', 'Ready'), t('Entregue', 'Collected')];
}
export function repairStatusText(status, t) {
  return {
    new: t('Pedido recebido. A loja responde em breve.', 'Request received. The shop will reply soon.'),
    contacted: t('A loja já respondeu ao seu pedido.', 'The shop has replied to your request.'),
    quote_sent: t('O orçamento está pronto. Falta a sua resposta.', 'Your quote is ready and waiting for your answer.'),
    booked: t('Reparação marcada.', 'Repair booked.'),
    in_repair: t('Em reparação na loja.', 'Being repaired at the shop.'),
    ready: t('Pronto para levantar na loja.', 'Ready to collect at the shop.'),
    completed: t('Reparação concluída.', 'Repair complete.'),
    lost: t('Pedido fechado.', 'Request closed.'),
  }[status] || '';
}
// What the customer can expect next, or should do, at each step.
export function repairNextText(status, t) {
  return {
    new: t('A loja analisa o pedido e entra em contacto consigo. Nada é reparado sem a sua aprovação.', 'The shop looks at your request and gets in touch. Nothing is repaired without your approval.'),
    contacted: t('A loja já tentou falar consigo. Se não viu a chamada ou a mensagem, ligue ou escreva-nos.', 'The shop has tried to reach you. If you missed the call or message, call or write to us.'),
    quote_sent: t('Já tem o orçamento. Diga à loja se quer avançar, para marcarmos a reparação.', 'You have the quote. Tell the shop whether to go ahead, so the repair can be booked.'),
    booked: t('Está marcada. Entregue o equipamento na loja como combinado.', 'It is booked. Bring the device to the shop as agreed.'),
    in_repair: t('O equipamento está na bancada. Avisamos aqui assim que estiver pronto.', 'The device is on the bench. We will tell you here as soon as it is ready.'),
    ready: t('Está pronto. Pode levantá-lo na loja.', 'It is ready. You can collect it at the shop.'),
    completed: t('Reparação concluída e entregue. Obrigado por confiar na Glenntek.', 'Repaired and collected. Thank you for trusting Glenntek.'),
    lost: t('Este pedido foi fechado. Se ainda precisar da reparação, faça um novo pedido ou fale connosco.', 'This request was closed. If you still need the repair, make a new request or talk to us.'),
  }[status] || '';
}

export function orderSteps(order, t) {
  const pickup = order.fulfilment !== 'delivery';
  return {
    keys: pickup ? ['new', 'confirmed', 'ready', 'completed'] : ['new', 'confirmed', 'shipped', 'completed'],
    labels: pickup
      ? [t('Recebida', 'Received'), t('Confirmada', 'Confirmed'), t('Pronta', 'Ready'), t('Levantada', 'Collected')]
      : [t('Recebida', 'Received'), t('Confirmada', 'Confirmed'), t('Enviada', 'Sent'), t('Entregue', 'Delivered')],
  };
}
export function orderStatusText(order, t) {
  return {
    new: t('Encomenda recebida. A loja vai confirmá-la.', 'Order received. The shop will confirm it.'),
    confirmed: t('Confirmada. Avisamos quando estiver pronta.', 'Confirmed. We will tell you when it is ready.'),
    ready: t('Pronta para levantar na loja.', 'Ready to collect at the shop.'),
    shipped: t('Enviada para a sua morada.', 'On its way to your address.'),
    completed: t('Concluída. Obrigado!', 'Completed. Thank you!'),
    cancelled: t('Encomenda cancelada.', 'Order cancelled.'),
  }[order.status] || '';
}
