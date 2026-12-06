import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Toaster } from './components/ui/sonner';

import { API_URL } from './lib/api';

const API = API_URL;
const KEY_STORE = 'menu_admin_key';

const Row = ({ item, headers, onSaved }) => {
  const [form, setForm] = useState({ name: item.name, price: item.price || '', image: item.image || '', available: item.available });
  const dirty = form.name !== item.name || form.price !== (item.price || '') || form.image !== (item.image || '') || form.available !== item.available;

  const save = async () => {
    try {
      const { data } = await axios.put(`${API}/menu/${item.id}`, form, { headers });
      onSaved(data);
      toast.success(`${data.name} saved`);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Save failed');
    }
  };

  const input = 'border border-[#D4AF37]/40 rounded-lg px-3 py-2 text-sm w-full bg-white';
  return (
    <div data-testid={`admin-row-${item.id}`} className="grid grid-cols-1 md:grid-cols-[1.2fr_0.7fr_1.6fr_auto_auto] gap-3 items-center bg-white p-3 rounded-xl border border-[#D4AF37]/15">
      <div>
        <input data-testid={`admin-name-${item.id}`} className={input} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        <p className="text-xs text-[#5C5552] mt-1">{item.category}{item.subcategory ? ` · ${item.subcategory}` : ''}</p>
      </div>
      <input data-testid={`admin-price-${item.id}`} className={input} placeholder="Price (e.g. 40)" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} />
      <input data-testid={`admin-image-${item.id}`} className={input} placeholder="Image URL" value={form.image} onChange={(e) => setForm({ ...form, image: e.target.value })} />
      <label className="flex items-center gap-2 text-sm whitespace-nowrap">
        <input data-testid={`admin-available-${item.id}`} type="checkbox" checked={form.available} onChange={(e) => setForm({ ...form, available: e.target.checked })} /> Available
      </label>
      <button data-testid={`admin-save-${item.id}`} disabled={!dirty} onClick={save} className="px-4 py-2 rounded-full bg-[#E35F26] text-white text-sm disabled:opacity-40">Save</button>
    </div>
  );
};

export default function AdminMenu() {
  const [key, setKey] = useState(localStorage.getItem(KEY_STORE) || '');
  const [authed, setAuthed] = useState(false);
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [filter, setFilter] = useState('all');
  const [draft, setDraft] = useState({ name: '', category: 'drinks', subcategory: '' });
  const headers = { 'X-Admin-Key': key };

  const load = useCallback(async () => {
    const { data } = await axios.get(`${API}/menu`);
    setItems(data.items);
    setCategories(data.categories);
  }, []);

  const verifyKey = useCallback(async (candidateKey) => {
    await axios.get(`${API}/admin/verify`, { headers: { 'X-Admin-Key': candidateKey } });
    localStorage.setItem(KEY_STORE, candidateKey);
    setAuthed(true);
    load();
  }, [load]);

  const login = async (e) => {
    e?.preventDefault();
    try {
      await verifyKey(key);
    } catch {
      toast.error('Invalid admin key');
    }
  };

  useEffect(() => {
    const saved = localStorage.getItem(KEY_STORE);
    if (saved) {
      verifyKey(saved).catch(() => {
        localStorage.removeItem(KEY_STORE);
      });
    }
  }, [verifyKey]);

  const addItem = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/menu`, { ...draft, subcategory: draft.subcategory || null }, { headers });
      toast.success('Item added');
      setDraft({ ...draft, name: '' });
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Add failed');
    }
  };

  const shell = 'min-h-screen bg-[#FAF9F6] px-4 md:px-12 py-10';
  const input = 'border border-[#D4AF37]/40 rounded-lg px-3 py-2 text-sm bg-white';

  if (!authed) {
    return (
      <div className={shell}>
        <Toaster />
        <form onSubmit={login} className="max-w-sm mx-auto bg-white p-8 rounded-2xl border border-[#D4AF37]/20 space-y-4">
          <h1 className="text-2xl font-serif text-[#2D2420]">Menu Admin</h1>
          <input data-testid="admin-key-input" type="password" className={`${input} w-full`} placeholder="Admin key" value={key} onChange={(e) => setKey(e.target.value)} />
          <button data-testid="admin-login-btn" className="w-full px-4 py-2 rounded-full bg-[#E35F26] text-white">Open</button>
        </form>
      </div>
    );
  }

  const shown = items.filter((i) => filter === 'all' || i.category === filter);
  return (
    <div className={shell}>
      <Toaster />
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-3xl font-serif text-[#2D2420]">Menu Admin</h1>
          <a href="/" className="text-[#E35F26] underline text-sm">Back to site</a>
        </div>
        <form onSubmit={addItem} className="flex flex-wrap gap-3 items-end bg-white p-4 rounded-xl border border-[#D4AF37]/15">
          <input data-testid="admin-new-name" required className={input} placeholder="New item name" value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} />
          <select data-testid="admin-new-category" className={input} value={draft.category} onChange={(e) => setDraft({ ...draft, category: e.target.value })}>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
          </select>
          <input data-testid="admin-new-subcategory" className={input} placeholder="Subcategory (optional)" value={draft.subcategory} onChange={(e) => setDraft({ ...draft, subcategory: e.target.value })} />
          <button data-testid="admin-add-btn" className="px-4 py-2 rounded-full bg-[#2E5C38] text-white text-sm">Add item</button>
        </form>
        <select data-testid="admin-filter" className={input} value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="all">All categories</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
        </select>
        <div className="space-y-2">
          {shown.map((item) => (
            <Row key={item.id} item={item} headers={headers} onSaved={(d) => setItems((prev) => prev.map((p) => (p.id === d.id ? d : p)))} />
          ))}
        </div>
      </div>
    </div>
  );
}
