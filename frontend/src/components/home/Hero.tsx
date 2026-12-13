import { ArrowUpRight, Play, Sparkles } from 'lucide-react';
import { photos } from '../../data/site';
import type { Page } from '../../types';

interface Props {
  onNavigate: (page: Page) => void;
}

export function Hero({ onNavigate }: Props) {
  return (
    <section className="hero">
      <div className="hero-background" style={{ backgroundImage: `linear-gradient(90deg, #0d0b19 3%, #0d0b19eb 34%, #0d0b1980 78%), url(${photos.hero})` }} />
      <div className="container hero-content">
        <span className="pill"><Sparkles size={15} /> NOUVO MOUVMAN • AYITI 2027</span>
        <h1>SE LA <span>TALAN</span><br />PRAN <em>VÒL.</em></h1>
        <p>Nou vle dekouvri, fòme epi bay talan ayisyen yo yon sèn pou yo briye. Mizik, dans, kreyativite ak opòtinite — tout kòmanse isit la.</p>
        <div className="hero-actions">
          <button className="button button-primary button-large" onClick={() => onNavigate('audition')}>
            Enskri pou odisyon <ArrowUpRight size={19} />
          </button>
          <button className="button button-glass button-large" onClick={() => onNavigate('shows')}>
            <Play size={16} /> Dekouvri emisyon an
          </button>
        </div>
        <div className="hero-stats">
          <div><strong>2027</strong><small>Premye etap yo</small></div>
          <div><strong>06</strong><small>Kategori talan</small></div>
          <div><strong>01</strong><small>Vizyon ansanm</small></div>
        </div>
      </div>
      <div className="hero-caption">H-POP ENTERTAINMENT • TALAN • FÒMASYON • PWODIKSYON</div>
    </section>
  );
}
