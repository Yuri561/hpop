import { Building2, Clapperboard, Coins, Handshake, Users } from 'lucide-react';
import { Roadmap } from '../components/planning/Roadmap';
import { FounderRoles } from '../components/planning/FounderRoles';
import { ContributionPanel } from '../components/planning/ContributionPanel';
import { FAQSection } from '../components/faq/FAQSection';

const priorities = [
  { icon: <Building2/>, title:'Fondasyon konpayi an',text:'Estrikti legal, depatman, òganizasyon administratif ak responsablite fondatè yo.'},
  { icon: <Coins/>, title:'Finansman & resous',text:'Bidjè etablisman, ekipman, lokal, rekritman, ak rechèch patenarya finansye.'},
  { icon: <Clapperboard/>, title:'Premye pwojè yo',text:'Fòmasyon talan, premye gwoup mizik ak preparasyon emisyon H-POP.'},
  { icon: <Users/>, title:'Ekip etap pa etap',text:'Rekritman pwofesyonèl selon priyorite reyèl ak kapasite finansye antrepriz la.'},
];

export function CompanyPage() {
  return (
    <>
      <section className="page-hero"><div className="container"><span className="eyebrow">H-POP • PLAN ESTRATEJIK 2027</span><h1>YON VIZYON. <em>YON EKIP.</em></h1><p>Pase soti nan etap planifikasyon pou rive nan premye etap reyalizasyon H-POP Entertainment.</p></div></section>
      <section className="section light-section"><div className="container"><div className="priority-intro"><span className="eyebrow">SA KI PI ENPÒTAN</span><h2>Kat priyorite pou bati H-POP.</h2><p>Fondatè yo pote vizyon an ansanm, epi chak moun dwe ka defini ki kontribisyon ak responsablite li pral pran.</p></div><div className="program-grid">{priorities.map((item) => <article className="program-card" key={item.title}><span className="feature-icon">{item.icon}</span><h3>{item.title}</h3><p>{item.text}</p></article>)}</div></div></section>
      <Roadmap />
      <FounderRoles />
      <section className="section resource-section"><div className="container resource-layout"><div><span className="eyebrow">RESOUS NOU PRAL BEZWEN</span><h2>Finansman se yon etap, pa yon detay.</h2><p>Premye depans yo gen ladan etablisman antrepriz la, ekipman estidyo, lokal, rekritman pwofesyonèl ak lansman aktivite pilòt yo. Kantite lajan yo poko fikse; premye travay finansye a se konstwi yon bidjè detaye.</p></div><div className="resource-callout"><Handshake size={42}/><h3>Ann chèche patnè serye.</h3><p>Nou bezwen reflechi ansanm sou kontribisyon finansye, estratejik, administratif ak koneksyon ki ka soutni pwojè a.</p></div></div></section>
      <ContributionPanel />
      <FAQSection />
    </>
  );
}
