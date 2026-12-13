import { Instagram, Music2, Youtube } from 'lucide-react';
import type { Page } from '../../types';
import { BrandLogo } from '../brand/BrandLogo';

interface Props {
  onNavigate: (page: Page) => void;
}

export function Footer({ onNavigate }: Props) {
  return (
    <footer className="footer">
      <div className="container footer-grid">
        <div className="footer-brand">
          <div className="footer-logo"><BrandLogo compact /></div>
          <p>Nou kwè nan kreyativite, disiplin ak fòs talan ayisyen. Ann konstwi avni endistri kreyatif la ansanm.</p>
          <div className="social-icons" aria-label="Platfòm sosyal k ap vini">
            <span title="Instagram poko konekte"><Instagram size={19} /></span>
            <span title="YouTube poko konekte"><Youtube size={19} /></span>
            <span title="Mizik"><Music2 size={19} /></span>
          </div>
        </div>
        <div className="footer-links">
          <h3>Eksplore</h3>
          <button onClick={() => onNavigate('talents')}>Talan</button>
          <button onClick={() => onNavigate('academy')}>Akademi</button>
          <button onClick={() => onNavigate('shows')}>Emisyon</button>
        </div>
        <div className="footer-links">
          <h3>Konpayi an</h3>
          <button onClick={() => onNavigate('company')}>Plan 2027</button>
          <button onClick={() => onNavigate('company')}>Depatman & fondatè</button>
          <button onClick={() => onNavigate('audition')}>Fòm odisyon</button>
          <button onClick={() => onNavigate('dashboard')}>Dashboard demo</button>
        </div>
        <div className="footer-news">
          <h3>Premye chapit la kòmanse an 2027.</h3>
          <p>Nou nan faz preparasyon. Dat, patenarya ak kondisyon ofisyèl yo pral anonse lè yo konfime.</p>
          <button className="button button-outline" onClick={() => onNavigate('company')}>Dekouvri plan nou</button>
        </div>
      </div>
      <div className="container footer-bottom">
        <span>© 2027 H-POP Entertainment. Konsepsyon demonstrasyon.</span>
        <span>SE LA TALAN PRAN VÒL ✦</span>
      </div>
    </footer>
  );
}
