import { useState } from 'react';
import { ArrowUpRight, Handshake, Mail, ShieldCheck } from 'lucide-react';

const contributions = [
  { title: 'Finansye', detail: 'Patisipe nan finansman oswa ede idantifye sous finansman.' },
  { title: 'Estratejik', detail: 'Ede pran gwo desizyon ak planifye devlopman H-POP.' },
  { title: 'Administratif', detail: 'Ede tabli estrikti konpayi an, dokiman ak pwosedi.' },
  { title: 'Kontak & patenarya', detail: 'Mete ekip la an relasyon ak lòt pwofesyonèl oswa òganizasyon.' },
];

export function ContributionPanel() {
  const [selected, setSelected] = useState<string[]>([]);
  const [note, setNote] = useState('');
  const [copied, setCopied] = useState(false);

  function toggle(title: string) {
    setSelected((current) => current.includes(title) ? current.filter((value) => value !== title) : [...current, title]);
    setCopied(false);
  }

  async function copySummary() {
    const summary = `Kontribisyon mwen pou H-POP (2027)\n${selected.join(', ') || 'Pa chwazi'}\n${note.trim()}`;
    try {
      await navigator.clipboard.writeText(summary);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <section className="section contribution-section">
      <div className="container contribution-layout">
        <div>
          <span className="eyebrow">ANN KONSTWI ANSANM</span>
          <h2>Ki kontribisyon ou kapab pote?</h2>
          <p>H-POP bezwen fondatè, patnè ak pwofesyonèl ki vle ede transfòme vizyon sa a an aksyon. Chwazi fason ou ta renmen patisipe.</p>
          <div className="contribution-benefit"><Handshake size={25} /> <span>Kontribisyon yo kapab finansye, estratejik, administratif oswa atravè rezo kontak ou.</span></div>
        </div>
        <div className="contribution-form">
          <div className="contribution-options">
            {contributions.map((item) => (
              <label className={`contribution-option ${selected.includes(item.title) ? 'selected' : ''}`} key={item.title}>
                <input type="checkbox" checked={selected.includes(item.title)} onChange={() => toggle(item.title)} />
                <span><strong>{item.title}</strong><small>{item.detail}</small></span>
              </label>
            ))}
          </div>
          <label className="field-label" htmlFor="contribution-note">Ki eksperyans oswa resous ou ta ka pataje?</label>
          <textarea id="contribution-note" rows={3} value={note} onChange={(event) => { setNote(event.target.value); setCopied(false); }} placeholder="Dekri kontribisyon ou an kèk mo..." />
          <button className="button button-primary" disabled={!selected.length} onClick={copySummary}>
            <Mail size={18} /> {copied ? 'Rezime a kopye!' : 'Kopye pwopozisyon mwen'} <ArrowUpRight size={17} />
          </button>
          <p className="form-disclaimer"><ShieldCheck size={16} /> Sa pa voye enfòmasyon sou okenn sèvè. Ou ka pataje rezime a ak ekip H-POP lè yo bay yon kontak ofisyèl.</p>
        </div>
      </div>
    </section>
  );
}
