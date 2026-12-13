import { ArrowUpRight, GraduationCap } from 'lucide-react';
import { SectionHeading } from '../components/ui/SectionHeading';
import { FAQSection } from '../components/faq/FAQSection';
import { programs } from '../data/site';
import type { Page } from '../types';

export function AcademyPage({ onNavigate }: { onNavigate: (page: Page) => void }) {
  return (
    <>
      <section className="page-hero"><div className="container"><span className="eyebrow">H-POP ACADEMY</span><h1>FÒME. KREYE. <em>BRIYE.</em></h1><p>Yon vizyon fòmasyon pou jèn kreyatè yo devlope kapasite yo avèk pwofesyonèl ki kalifye.</p></div></section>
      <section className="section light-section"><div className="container"><SectionHeading eyebrow="FÒMASYON NOU PREVWA" title="Pratike talan w, bati disiplin w." description="Premye pwogram pilòt yo ap depann de resous, pwofesè ak dat lansman ekip H-POP la." /><div className="program-grid">{programs.map((program) => <article className="program-card academy-card" key={program.title}><span className="program-emoji">{program.icon}</span><h3>{program.title}</h3><p>{program.detail}</p><span className="program-status">{program.duration}</span></article>)}</div><div className="academy-banner"><GraduationCap size={35}/><div><h3>Fòmasyon se youn nan premye priyorite 2027 yo.</h3><p>Nou vle bati pwogram yo etap pa etap epi mete sekirite kandida yo an premye.</p></div><button className="button button-primary" onClick={() => onNavigate('audition')}>Fòm odisyon <ArrowUpRight size={18}/></button></div></div></section>
      <FAQSection />
    </>
  );
}
