import { ArrowUpRight, Mic2, Sparkles, Star, Users } from 'lucide-react';
import { competition } from '../../data/competition';
import officialLogo  from '../../../public/logo.png';
import type { Page } from '../../types';

interface Props {
  onNavigate: (page: Page) => void;
}

export function CompetitionIntro({ onNavigate }: Props) {
  return (
    <section className="competition-hero" id="competition">
      <div className="container competition-hero-inner">
        <div className="competition-copy">
          <span className="competition-eyebrow"><Sparkles size={17} /> H-POP • HAITIAN POP & ENTERTAINMENT</span>
          <div className="competition-mini-title">REKRITMAN 2027 LA OUVÈ!</div>
          <h2>H-POP <span>TALENT</span><br />COMPETITION <em>2027</em></h2>
          <h3>{competition.slogan}</h3>
          <p>
            Èske w reve fè karyè nan mizik ak divètisman? Nou ap chèche
            jèn ayisyen ki gen <strong>pasyon, disiplin ak detèminasyon</strong>
            pou grandi atravè fòmasyon, odisyon ak pèfòmans.
          </p>
          <p>
            Ou pa oblije gen eksperyans pwofesyonèl. Se potansyèl ou, motivasyon ou
            ak volonte w pou aprann ki konte.
          </p>
          <div className="competition-hero-actions">
            <button className="button button-primary button-large" onClick={() => onNavigate('audition')}>
              ENSKRI KOUNYE A <ArrowUpRight size={18} />
            </button>
            <button className="button button-outline button-large" onClick={() => document.getElementById('participation-rules')?.scrollIntoView({ behavior: 'smooth' })}>
              Wè kondisyon yo
            </button>
          </div>
          <small className="competition-disclaimer">
            Tout kandidati ap evalye. Enskripsyon pa garanti seleksyon.
          </small>
        </div>
        <div className="competition-art" aria-label="H-POP Talent Competition">
          <div className="competition-orb" />
          <img className="competition-official-logo" src={officialLogo} alt="Logo H-POP ofisyèl ak kouwòn ak kat Ayiti" />
          <div className="competition-mic"><Mic2 size={126} strokeWidth={1.1} /></div>
          <div className="competition-art-caption">THE NEXT <strong>GENERATION</strong><span>OF HAITIAN STARS</span></div>
          <div className="competition-stamp"><Star size={24} fill="currentColor" /><strong>50</strong><span>PLAS NAN<br />PWOGRAM NAN</span></div>
          <div className="competition-corner"><Users size={20} /> 12–25 AN</div>
        </div>
      </div>
    </section>
  );
}
