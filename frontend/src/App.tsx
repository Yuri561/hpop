import { useEffect, useState } from 'react';
import { Header } from './components/layout/Header';
import { Footer } from './components/layout/Footer';
import { HomePage } from './pages/HomePage';
import { TalentsPage } from './pages/TalentsPage';
import { AcademyPage } from './pages/AcademyPage';
import { ShowsPage } from './pages/ShowsPage';
import { CompanyPage } from './pages/CompanyPage';
import { AuditionPage } from './pages/AuditionPage';
import { DashboardPage } from './pages/DashboardPage';
import type { Page } from './types';

const pageNames: Record<Page, string> = {
  home: 'Akèy',
  talents: 'Talan',
  academy: 'Akademi',
  shows: 'Emisyon',
  company: 'Konpayi & Plan 2027',
  audition: 'Odisyon',
  dashboard: 'Dashboard',
};

function getInitialPage(): Page {
  const slug = window.location.hash.replace('#/', '') as Page;
  return slug in pageNames ? slug : 'home';
}

export default function App() {
  const [page, setPage] = useState<Page>(getInitialPage);

  useEffect(() => {
    const updateFromHash = () => setPage(getInitialPage());
    window.addEventListener('hashchange', updateFromHash);
    return () => window.removeEventListener('hashchange', updateFromHash);
  }, []);

  useEffect(() => {
    document.title = `${pageNames[page]} | H-POP Entertainment`;
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [page]);

  function navigate(nextPage: Page) {
    if (window.location.hash !== `#/${nextPage}`) {
      window.location.hash = `/${nextPage}`;
    }
    setPage(nextPage);
  }

  return (
    <>
      <Header activePage={page} onNavigate={navigate} />
      <main id="main-content">
        {page === 'home' && <HomePage onNavigate={navigate} />}
        {page === 'talents' && <TalentsPage />}
        {page === 'academy' && <AcademyPage onNavigate={navigate} />}
        {page === 'shows' && <ShowsPage onNavigate={navigate} />}
        {page === 'company' && <CompanyPage />}
        {page === 'audition' && <AuditionPage onNavigate={navigate} />}
        {page === 'dashboard' && <DashboardPage onNavigate={navigate} />}
      </main>
      <Footer onNavigate={navigate} />
    </>
  );
}
