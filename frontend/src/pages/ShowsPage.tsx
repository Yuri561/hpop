import { ArrowUpRight, Clapperboard, Film, Radio, Users } from 'lucide-react';
import { ImageWithFallback } from '../components/ui/ImageWithFallback';
import { photos } from '../data/site';
import type { Page } from '../types';

const features = [
  { icon: <Film />, title: 'Videyo pèfòmans', text: 'Montre talan yo atravè pèfòmans ak videyo kalite.' },
  { icon: <Radio />, title: 'Emisyon orijinal', text: 'Prepare yon fòma ki bay mizik ak kreyativite ayisyen plis vizibilite.' },
  { icon: <Users />, title: 'Istwa talan yo', text: 'Pèmèt piblik la dekouvri chemen ak rèv patisipan yo.' },
];

export function ShowsPage({ onNavigate }: { onNavigate: (page: Page) => void }) {
  return (
    <>
      <section className="page-hero"><div className="container"><span className="eyebrow">H-POP SHOWS</span><h1>SÈN NAN <em>POU OU.</em></h1><p>Yon emisyon an preparasyon pou prezante nouvo atis yo epi kreye yon relasyon sere ak piblik la.</p></div></section>
      <section className="section shows-feature"><div className="container shows-layout"><ImageWithFallback src={photos.stage} alt="Sèn mizik ak limyè" /><div><span className="eyebrow">YON KONSÈP POU 2027</span><h2>Premye gran pwojè ekran H-POP.</h2><p>Emisyon H-POP la ta sèvi kòm yon platfòm pou prezante pèfòmans, ankouraje kreyativite ak bati kominote alantou talan ayisyen yo.</p><p>Fòma, pwodiksyon, ekip ak dat lansman yo toujou nan etap planifikasyon.</p><button className="button button-primary" onClick={() => onNavigate('company')}><Clapperboard size={19}/> Wè plan reyalizasyon an <ArrowUpRight size={17}/></button></div></div></section>
      <section className="section light-section"><div className="container"><div className="program-grid show-benefits">{features.map((feature) => <article className="program-card" key={feature.title}><span className="feature-icon">{feature.icon}</span><h3>{feature.title}</h3><p>{feature.text}</p></article>)}</div></div></section>
    </>
  );
}
