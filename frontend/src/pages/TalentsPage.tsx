import { useState } from 'react';
import { Search } from 'lucide-react';
import { TalentCard } from '../components/talent/TalentCard';
import { talents, talentCategories } from '../data/site';

export function TalentsPage() {
  const [category, setCategory] = useState('Tout');
  const [query, setQuery] = useState('');
  const results = talents.filter((talent) =>
    (category === 'Tout' || talent.category === category) &&
    `${talent.stageName} ${talent.category} ${talent.city}`.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <>
      <section className="page-hero"><div className="container"><span className="eyebrow">H-POP TALENT DISCOVERY</span><h1>DEKOUVRI <em>TALAN.</em></h1><p>Yon vitrin demonstrasyon pou talan ak kreyativite ayisyen. Pwofil ki anba yo se egzanp.</p></div></section>
      <section className="section light-section"><div className="container">
        <div className="discovery-toolbar"><label className="search-box"><Search size={19} /><input placeholder="Chèche talan oswa vil..." value={query} onChange={(event) => setQuery(event.target.value)} /></label><div className="filter-row">{['Tout', ...talentCategories].map((item) => <button className={category === item ? 'selected' : ''} key={item} onClick={() => setCategory(item)}>{item}</button>)}</div></div>
        {results.length ? <div className="talent-grid">{results.map((talent) => <TalentCard key={talent.id} talent={talent} />)}</div> : <div className="empty-state">Pa gen talan demonstrasyon ki koresponn ak rechèch sa a.</div>}
        <p className="demo-caption">Pa gen dosye kandida oswa foto timoun ki pibliye isit la.</p>
      </div></section>
    </>
  );
}
