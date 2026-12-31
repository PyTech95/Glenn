// Pictures: the Glenntek devices (the same renders as the website) and product photos.
import { Cable, Car, Headphones, Layers, Package, PlugZap, Smartphone } from 'lucide-react';
import { mediaUrl } from '../lib/api.js';
import phoneBack from '../assets/devices/phone-back.webp';
import phoneInside from '../assets/devices/phone-inside.webp';
import phoneScreen from '../assets/devices/phone-screen.webp';
import phoneBroken from '../assets/devices/phone-broken.webp';

// The phone taken apart: back, inside and screen are separate pictures from one camera,
// so sliding them apart looks like opening the device. `open` spreads them, `broken` shows the cracked screen.
export function PhoneLayers({ open = true, broken = false, className = '' }) {
  const spread = open ? 1 : 0;
  const layers = [
    { src: phoneBack, y: 21 * spread },
    { src: phoneInside, y: 0 },
    { src: broken ? phoneBroken : phoneScreen, y: -23 * spread },
  ];
  return (
    <div className={`dv ${className}`} aria-hidden="true">
      {layers.map((layer) => <img key={layer.src} className="dv-layer" alt="" src={layer.src} draggable="false" style={{ '--y': `${layer.y}%` }} />)}
    </div>
  );
}

const CATEGORY_ICON = { capas: Smartphone, peliculas: Layers, carregadores: PlugZap, cabos: Cable, audio: Headphones, suportes: Car, outros: Package };

// A product photo, or a quiet drawing of its kind when the shop has not added a photo yet.
export function ProductArt({ product, className = '', size = 44 }) {
  const picture = product.images && product.images[0];
  if (picture) {
    return <img src={mediaUrl(picture)} alt="" loading="lazy" className={`h-full w-full bg-bench object-cover ${className}`} />;
  }
  const Icon = CATEGORY_ICON[product.category] || Package;
  return (
    <div className={`grid h-full w-full place-items-center bg-bench text-teal ${className}`} aria-hidden="true">
      <Icon size={size} strokeWidth={1.4} />
    </div>
  );
}
