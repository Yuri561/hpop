export const competition = {
  year: 2027,
  title: 'H-POP TALENT COMPETITION 2027',
  slogan: 'TALAN OU. POTANSYÈL OU. SÈN NAN AP TANN OU.',
  selectedPlaces: 50,
  plannedFemalePlaces: 25,
  plannedMalePlaces: 25,
  programMonths: 12,
  trainingDaysWeekly: 3,
  trainingHoursDaily: 6,
  minAge: 12,
  maxAge: 25,
  groups: [
    { id: 'A', label: 'KATEGORI A', ages: '12–15 an', min: 12, max: 15, fee: 250 },
    { id: 'B', label: 'KATEGORI B', ages: '16–25 an', min: 16, max: 25, fee: 500 },
  ],
  conditions: [
    'Enterese nan omwen yon domèn atistik.',
    'Gen volonte pou aprann epi devlope kapasite w.',
    'Disponib pou odisyon ak evalyasyon yo.',
    'Respekte règ ak disiplin pwogram nan.',
    'Bay enfòmasyon kòrèk nan enskripsyon an.',
    'Patisipe nan fòmasyon yo si yo seleksyone w.',
  ],
} as const;

export function getAgeGroup(age: number) {
  return competition.groups.find((group) => age >= group.min && age <= group.max);
}

// Replace these placeholders ONLY after H-POP verifies and officially approves
// the recipient numbers and account holder names. Never make up payment details.
export const payments = {
  natcash: { label: 'NatCash', number: '', holder: '' },
  moncash: { label: 'MonCash', number: '', holder: '' },
  lajancash: { label: 'LajanCash (HaitiPay)', number: '', holder: '' },
} as const;

export type PaymentMethod = keyof typeof payments;
