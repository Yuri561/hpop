import { useState } from 'react';
import { ArrowUpRight, Menu, X } from 'lucide-react';
import type { Page } from '../../types';
import { BrandLogo } from '../brand/BrandLogo';

interface Props {
  activePage: Page;
  onNavigate: (page: Page) => void;
}

const links: { label: string; page: Page }[] = [
  { label: 'Akèy', page: 'home' },
  { label: 'Talan', page: 'talents' },
  { label: 'Akademi', page: 'academy' },
  { label: 'Emisyon', page: 'shows' },
  { label: 'Konpayi & Plan 2027', page: 'company' },
  { label: 'Dashboard', page: 'dashboard' },
];

export function Header({ activePage, onNavigate }: Props) {
  const [menuOpen, setMenuOpen] = useState(false);

  function navigate(page: Page) {
    onNavigate(page);
    setMenuOpen(false);
  }

  return (
    <header className="site-header">
      <div className="container header-inner">
        <button className="brand" onClick={() => navigate('home')} aria-label="H-POP Akèy">
          <BrandLogo />
        </button>

        <nav className={`navigation ${menuOpen ? 'open' : ''}`} aria-label="Navigasyon prensipal">
          {links.map(({ page, label }) => (
            <button
              key={page}
              onClick={() => navigate(page)}
              aria-current={page === activePage ? 'page' : undefined}
              className={activePage === page ? 'active' : ''}
            >
              {label}
            </button>
          ))}
          <button className="mobile-register" onClick={() => navigate('audition')}>
            Enskri yon talan
          </button>
        </nav>

        <div className="header-actions">
          <span className="header-kicker"><i /> TALAN AYISYEN</span>
          <button className="button button-primary desktop-register" onClick={() => navigate('audition')}>
            Enskri yon talan <ArrowUpRight size={17} />
          </button>
          <button
            className="menu-toggle"
            onClick={() => setMenuOpen((value) => !value)}
            aria-label={menuOpen ? 'Fèmen meni' : 'Ouvri meni'}
            aria-expanded={menuOpen}
          >
            {menuOpen ? <X /> : <Menu />}
          </button>
        </div>
      </div>
    </header>
  );
}
