import { useState, useEffect } from 'react';
import axios from 'axios';
import { Utensils, MessageCircle } from 'lucide-react';

import { API_URL } from './lib/api';

const API = API_URL;

const WHATSAPP_NUMBER = '919141882689';

export const formatPrice = (price) => {
  if (!price) return 'Price on request';
  return /^[\d.,]+$/.test(price) ? `₹${price}` : price;
};

export const MenuCard = ({ item }) => {
  const [failed, setFailed] = useState(false);
  return (
  <div
    data-testid={`menu-item-${item.id}`}
    className={`bg-white p-3 md:p-4 rounded-2xl shadow-sm hover:shadow-md transition-all text-center border border-[#D4AF37]/10 hover:border-[#D4AF37]/30 ${item.available ? '' : 'opacity-60'}`}
  >
    <div className="aspect-square rounded-xl bg-[#FAF9F6] border border-[#D4AF37]/10 flex items-center justify-center overflow-hidden mb-3">
      {!failed ? (
        <img src={item.image || `/menu/${item.id}.webp`} alt={item.name} loading="lazy" onError={() => setFailed(true)} className="w-full h-full object-cover" />
      ) : (
        <Utensils className="w-8 h-8 text-[#D4AF37]/60" />
      )}
    </div>
    <p className="text-sm md:text-base font-medium text-[#2D2420]" data-testid={`menu-item-name-${item.id}`}>{item.name}</p>
    <p className="text-xs text-[#5C5552] min-h-[1rem]">{item.subcategory || ''}</p>
    <p className="text-sm text-[#E35F26] mt-1" data-testid={`menu-item-price-${item.id}`}>{formatPrice(item.price)}</p>
    <span
      data-testid={`menu-item-status-${item.id}`}
      className={`inline-block mt-2 text-xs px-3 py-1 rounded-full ${item.available ? 'bg-[#2E5C38]/10 text-[#2E5C38]' : 'bg-[#5C5552]/10 text-[#5C5552]'}`}
    >
      {item.available ? 'Available' : 'Unavailable'}
    </span>
    <a
      data-testid={`menu-item-whatsapp-${item.id}`}
      href={`https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(`Hello! I would like to enquire about ${item.name}${item.subcategory ? ` (${item.subcategory})` : ''} for my event.`)}`}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={`Enquire about ${item.name} on WhatsApp`}
      className="mt-3 flex items-center justify-center gap-2 w-full rounded-full bg-[#2E5C38] text-white text-xs md:text-sm py-2 hover:bg-[#2E5C38]/90 transition-colors"
    >
      <MessageCircle className="w-4 h-4 shrink-0" /> <span className="md:hidden">Enquire</span><span className="hidden md:inline">Enquire on WhatsApp</span>
    </a>
  </div>
  );
};

const chipClass = (active) =>
  `px-6 py-3 rounded-full font-medium transition-all ${
    active
      ? 'bg-[#E35F26] text-white shadow-md'
      : 'bg-white text-[#2D2420] hover:bg-[#E35F26]/10 border border-[#D4AF37]/30'
  }`;

export const MenuBrowser = () => {
  const [menu, setMenu] = useState({ categories: [], items: [] });
  const [active, setActive] = useState('all');
  const [sub, setSub] = useState('all');

  useEffect(() => {
    axios.get(`${API}/menu`).then((r) => setMenu(r.data)).catch((e) => console.error('Menu load failed', e));
  }, []);

  const subs = [...new Set(menu.items.filter((i) => i.category === active && i.subcategory).map((i) => i.subcategory))];
  const visible = menu.items.filter(
    (i) => (active === 'all' || i.category === active) && (sub === 'all' || i.subcategory === sub)
  );

  const pick = (id) => { setActive(id); setSub('all'); };

  return (
    <>
      <div className="flex flex-wrap justify-center gap-4 mb-12">
        {[{ id: 'all', label: 'All Items' }, ...menu.categories].map((cat) => (
          <button key={cat.id} data-testid={`menu-category-${cat.id}`} onClick={() => pick(cat.id)} className={chipClass(active === cat.id)}>
            {cat.label}
          </button>
        ))}
      </div>
      {subs.length > 0 && (
        <div className="flex flex-wrap justify-center gap-3 mb-10" data-testid="menu-subcategory-filters">
          {['all', ...subs].map((s) => (
            <button key={s} data-testid={`menu-subcategory-${s === 'all' ? 'all' : s.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`} onClick={() => setSub(s)} className={`${chipClass(sub === s)} !px-4 !py-2 text-sm`}>
              {s === 'all' ? 'All' : s}
            </button>
          ))}
        </div>
      )}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4" data-testid="menu-grid">
        {visible.map((item) => <MenuCard key={item.id} item={item} />)}
      </div>
    </>
  );
};
