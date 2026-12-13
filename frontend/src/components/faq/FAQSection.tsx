import { useState } from 'react';
import { ChevronDown, CircleHelp } from 'lucide-react';
import { faqs } from '../../data/site';
import type { FAQItem } from '../../types';
import { SectionHeading } from '../ui/SectionHeading';

const filters = ['Tout', 'Enskripsyon', 'Pwogram', 'Konpayi'] as const;
type Filter = 'Tout' | FAQItem['section'];

export function FAQSection() {
  const [filter, setFilter] = useState<Filter>('Tout');
  const [openQuestion, setOpenQuestion] = useState<string | null>(faqs[0].question);

  const items = faqs.filter((item) => filter === 'Tout' || item.section === filter);

  return (
    <section className="section faq-section" id="faq">
      <div className="container faq-layout">
        <div className="faq-intro">
          <SectionHeading eyebrow="KESYON MOUN POZE SOUVAN" title="Ou gen kesyon? Nou gen repons." description="Tout 14 repons ofisyèl kliyan an sou enskripsyon, fòmasyon, seleksyon ak kontak H-POP." />
          <div className="faq-note"><CircleHelp size={24} /><p>Rekritman 2027 anonse, men demo entènèt sa a poko resevwa kandidati oswa peman. Konfime kont ofisyèl yo avèk H-POP anvan nenpòt tranzaksyon.</p></div>
        </div>
        <div className="faq-content">
          <div className="filter-row" role="group" aria-label="Filtre kesyon yo">
            {filters.map((option) => (
              <button key={option} className={filter === option ? 'selected' : ''} onClick={() => setFilter(option)}>{option}</button>
            ))}
          </div>
          <div className="faq-list">
            {items.map((item) => {
              const open = openQuestion === item.question;
              return (
                <article className={`faq-item ${open ? 'open' : ''}`} key={item.question}>
                  <button aria-expanded={open} onClick={() => setOpenQuestion(open ? null : item.question)}>
                    <span>{item.question}</span><ChevronDown size={20} />
                  </button>
                  {open && <p>{item.answer}</p>}
                </article>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
