# H-POP Entertainment — Competition & Dashboard 2027

React 18 + TypeScript + Vite + vanilla CSS + Lucide. Modular source files, no one-line components.

## Run

```bash
npm install
npm run dev
```

## Included

- Official H-POP logo (`src/assets/hpop-official-logo.jpg`), used in header, hero, footer, and dashboard.
- 14 official FAQs provided by the client (`src/data/site.ts`) and category filters.
- Competition overview (50 candidate goal: 25 women/25 men per the organizer's proposal; 12-month program; training 3 days/week, 6 hours/day).
- Competition eligibility rules: ages 12–25, Category A 250 HTG, Category B 500 HTG.
- Multi-step application demonstration; client-side previews only, no data uploads.
- NatCash/MonCash placeholders in `src/data/competition.ts`. Never send money without confirmed official recipient details.
- Staff dashboard mockup at `#/dashboard`: empty states, review workflow, and planning cards. No fake applicant data.
- Company, Academy, Shows and Talent demo pages retained.

## Launch considerations

**This is a frontend prototype, not a live registration or payment system.** Do not publish it as an operational system until you add backend authentication and access controls, confidential media storage, payment verification, a privacy/retention policy, and verified parent/guardian consent for minors. The staff dashboard MUST be access-controlled before exposing any real applications.

No official phone number, enrollment deadline, final dates, or payment recipient has been invented. Enter approved information only after the organizer verifies it.

The proposed 25/25 selection target is descriptive of the client plan; the frontend does not automatically select or exclude applicants by sex.
