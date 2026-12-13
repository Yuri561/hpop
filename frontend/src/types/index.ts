export type Page = 'home' | 'talents' | 'academy' | 'shows' | 'company' | 'audition' | 'dashboard';
export type TalentCategory = 'Chante' | 'Dans' | 'Rap' | 'Mizik' | 'Komedi' | 'Lòt';
export interface Talent { id:number; stageName:string; category:TalentCategory; city:string; image:string; bio:string; }
export interface Program { title:string; detail:string; duration:string; icon:string; }
export interface FAQItem { question:string; answer:string; section:'Enskripsyon'|'Pwogram'|'Konpayi'; }
export interface FounderRole { title:string; detail:string; tasks:string[]; }
