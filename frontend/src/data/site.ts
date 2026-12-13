import type { FAQItem, FounderRole, Program, Talent } from '../types';

export const photos = {
  hero: 'https://images.unsplash.com/photo-1501386761578-eac5c94b800a?w=1600&q=85',
  vocal: 'https://images.unsplash.com/photo-1516280440614-37939bbacd81?w=850&q=85',
  dance: 'https://images.unsplash.com/photo-1508700115892-45ecd05ae2ad?w=850&q=85',
  music: 'https://images.unsplash.com/photo-1510915361894-db8b60106cb1?w=850&q=85',
  recording: 'https://images.unsplash.com/photo-1598488035139-bdbb2231ce04?w=1200&q=85',
  stage: 'https://images.unsplash.com/photo-1459749411175-04bf5292ceea?w=1200&q=85',
  microphone: 'https://images.unsplash.com/photo-1590602847861-f357a9332bbc?w=950&q=85',
};
export const talentCategories = ['Chante','Dans','Rap','Mizik','Komedi','Lòt'] as const;
export const talents: Talent[] = [
  {id:1,stageName:'Nouvo Vwa',category:'Chante',city:'Pòtoprens',image:photos.vocal,bio:'Teknik vokal, entèpretasyon ak prezans sou sèn.'},
  {id:2,stageName:'Mouvman Lakay',category:'Dans',city:'Kap Ayisyen',image:photos.dance,bio:'Koregrafi, ritm ak enèji sèn.'},
  {id:3,stageName:'Ritm Kreyòl',category:'Mizik',city:'Jakmèl',image:photos.music,bio:'Enstriman, kreyasyon ak pèfòmans.'},
];
export const programs:Program[] = [
  {title:'Teknik vokal',detail:'Respirasyon, entonasyon, ekspresyon ak konfyans.',duration:'Pwogram pilòt',icon:'🎤'},
  {title:'Dans & koregrafi',detail:'Mouvman, travay an gwoup ak disiplin.',duration:'Pwogram pilòt',icon:'💃'},
  {title:'Pwodiksyon mizik',detail:'Konpozisyon, anrejistreman ak travay nan estidyo.',duration:'Pwogram pilòt',icon:'🎧'},
  {title:'Devlopman atis',detail:'Mak pèsonèl, kreyativite ak preparasyon pwofesyonèl.',duration:'Pwogram pilòt',icon:'✨'},
];
export const faqs: FAQItem[] = [
  {"section": "Enskripsyon", "question": "Ki moun ki ka patisipe nan H-POP Talent Competition 2027?", "answer": "Tout jèn ayisyen ki gen ant 12 ak 25 an epi ki satisfè kondisyon patisipasyon yo kapab soumèt kandidati yo."},
  {"section": "Enskripsyon", "question": "Èske mwen oblije deja gen eksperyans nan mizik oswa dans?", "answer": "Non. Ou pa oblije gen eksperyans pwofesyonèl. Nou bay enpòtans ak talan, motivasyon, disiplin ak volonte pou aprann."},
  {"section": "Enskripsyon", "question": "Èske mwen dwe konn chante oswa danse pou m enskri?", "answer": "Non. Ou kapab aplike nan diferan domèn atistik tankou chante, dans, rap, entèpretasyon ak pèfòmans sou sèn."},
  {"section": "Enskripsyon", "question": "Konbyen frè enskripsyon an ye?", "answer": "Pou jèn ki gen 12 a 15 an: 250 goud. Pou jèn ki gen 16 a 25 an: 500 goud."},
  {"section": "Enskripsyon", "question": "Èske peman frè enskripsyon an garanti seleksyon mwen?", "answer": "Non. Peman frè enskripsyon an pèmèt ou soumèt kandidati w. Tout kandida ap pase nan yon pwosesis evalyasyon ak seleksyon."},
  {"section": "Enskripsyon", "question": "Èske moun ki poko gen 18 an kapab patisipe?", "answer": "Wi. Men, yo dwe jwenn otorizasyon paran yo oswa responsab legal yo."},
  {"section": "Pwogram", "question": "Konbyen kandida k ap seleksyone?", "answer": "Apre diferan etap rekritman ak evalyasyon yo, plan òganizatè yo se seleksyone 50 kandida: 25 fi ak 25 gason."},
  {"section": "Pwogram", "question": "Konbyen tan pwogram nan ap dire?", "answer": "H-POP Talent Competition 2027 prevwa dewoule sou yon peryòd 12 mwa."},
  {"section": "Pwogram", "question": "Konbyen jou fòmasyon yo ap fèt?", "answer": "Pwogram fòmasyon an prevwa twa jou pa semèn, pandan sis èdtan chak jou."},
  {"section": "Enskripsyon", "question": "Kijan m ap konnen si yo seleksyone m?", "answer": "Ekip H-POP la ap kontakte kandida yo atravè enfòmasyon kontak yo bay nan fòm enskripsyon an."},
  {"section": "Pwogram", "question": "Èske mwen kapab patisipe si mwen toujou lekòl?", "answer": "Wi. Men, ou dwe kapab òganize tan ou pou respekte orè ak obligasyon pwogram nan."},
  {"section": "Pwogram", "question": "Kisa k ap pase si yo pa seleksyone m?", "answer": "Se sèlman kandida ki satisfè kritè seleksyon yo k ap kontinye nan pwogram nan. Si yo pa seleksyone w, sa pa vle di ou pa gen talan. Kontinye travay sou kapasite w epi pa abandone rèv ou."},
  {"section": "Pwogram", "question": "Èske konpetisyon an ap fèt devan piblik?", "answer": "Wi. Pwogram nan prevwa yon gwo final devan piblik la, avèk difizyon sou platfòm tankou YouTube ak televizyon, selon aranjman ak patenarya ki disponib yo."},
  {"section": "Konpayi", "question": "Kijan mwen kapab kontakte H-POP?", "answer": "Ou kapab itilize enfòmasyon kontak ofisyèl ki disponib sou sit entènèt H-POP la lè ekip la pibliye yo."},
];
export const founderRoles:FounderRole[] = [
  {title:'Direksyon & estrateji',detail:'Defini vizyon, objektif ak priyorite konpayi an.',tasks:['Plan devlopman 2027','Gwo desizyon fondatè yo','Patnarya ak kwasans']},
  {title:'Administrasyon & legal',detail:'Estrikti antrepriz, dokiman, pwosesis ak gouvènans.',tasks:['Defini fòm legal la','Règ entèn ak responsabilite','Dosye ak pwoteksyon done']},
  {title:'Finans & patenarya',detail:'Bidjè, finansman, depans ak devlopman resous.',tasks:['Plan finansman','Depans etablisman','Rapò ak kontwòl bidjè']},
  {title:'Talan & pwodiksyon',detail:'Rekritman pwofesyonèl, fòmasyon atis ak lansman emisyon.',tasks:['Odisyon ak fòmasyon','Gwoup mizik pilòt','Konsepsyon emisyon']},
  {title:'Maketing & kominote',detail:'Vizibilite, kominikasyon ak relasyon ak piblik la.',tasks:['Estrateji medya','Pwomosyon premye pwojè yo','Relasyon ak kominote a']},
];
export const roadmap = [
  {phase:'FAZ 01',period:'Kòmansman 2027',title:'Mete fondasyon yo',body:'Defini estrikti konpayi an, depatman, wòl fondatè yo, règ kolaborasyon ak objektif mezirab.'},
  {phase:'FAZ 02',period:'Apre fondasyon',title:'Mobilize resous yo',body:'Prepare bidjè, chèche finansman ak patnè, idantifye lokal, ekipman ak premye pwofesyonèl yo.'},
  {phase:'FAZ 03',period:'Premye aktivite yo',title:'Lanse pwogram pilòt',body:'Teste fòmasyon talan, fè odisyon avèk pwoteksyon pou minè, epi prepare premye gwoup mizik.'},
  {phase:'FAZ 04',period:'Devlopman',title:'Prepare emisyon H-POP',body:'Devlope konsèp emisyon an, ekip pwodiksyon an, patenarya medya ak estrateji lansman.'},
];
