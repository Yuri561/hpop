import { useEffect, useState } from 'react';
import type { ChangeEvent, FormEvent } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  Camera,
  Check,
  FileVideo,
  Image as ImageIcon,
  LockKeyhole,
  ShieldCheck,
  UploadCloud,
} from 'lucide-react';
import { talentCategories } from '../../data/site';
import { competition, getAgeGroup, payments } from '../../data/competition';
import type { PaymentMethod } from '../../data/competition';
import { PaymentInstructions } from '../competition/PaymentInstructions';
import {
  createCandidate,
  getAccessToken,
  initializePayment,
  isApiConfigured,
  submitPaymentProof,
  uploadApplicationMedia,
} from '../../services/api';
import type { PaymentProofCandidateCard } from '../../services/api';
import type { TalentCategory } from '../../types';

type Candidate = {
  fullName: string;
  age: string;
  sex: string;
  city: string;
  category: string;
  height: string;
  weight: string;
  introduction: string;
  contactEmail: string;
  guardianName: string;
  guardianEmail: string;
  guardianPhone: string;
  guardianConsent: boolean;
  conditionsConsent: boolean;
  privacyConsent: boolean;
  paymentMethod: PaymentMethod | '';
  transactionReference: string;
};

const emptyCandidate: Candidate = {
  fullName: '',
  age: '',
  sex: '',
  city: '',
  category: 'Chante',
  height: '',
  weight: '',
  introduction: '',
  contactEmail: '',
  guardianName: '',
  guardianEmail: '',
  guardianPhone: '',
  guardianConsent: false,
  conditionsConsent: false,
  privacyConsent: false,
  paymentMethod: '',
  transactionReference: '',
};

const steps = [
  'Kandida',
  'Foto & videyo',
  'Responsab & règ',
  'Peman',
  'Verifye',
];

const isValidEmail = (value: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);

export function AuditionForm() {
  const [candidate, setCandidate] = useState<Candidate>({ ...emptyCandidate });
  const [step, setStep] = useState(0);
  const [photo, setPhoto] = useState<File | null>(null);
  const [video, setVideo] = useState<File | null>(null);
  const [receipt, setReceipt] = useState<File | null>(null);
  const [photoPreview, setPhotoPreview] = useState<string | null>(null);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [applicationId, setApplicationId] = useState('');
  const [createdCandidateId, setCreatedCandidateId] = useState<string | null>(null);
  const [paymentRedirectUrl, setPaymentRedirectUrl] = useState<string | null>(null);
  const [receiptCard, setReceiptCard] = useState<PaymentProofCandidateCard | null>(null);
  const [completed, setCompleted] = useState(false);

  const apiLive = isApiConfigured && Boolean(getAccessToken());

  const age = Number(candidate.age);
  const group = candidate.age ? getAgeGroup(age) : undefined;
  const minor = candidate.age !== '' && age < 18;
  const paymentNumbersReady = Boolean(payments.natcash.number || payments.moncash.number);

  useEffect(() => {
    if (!photo) {
      setPhotoPreview(null);
      return;
    }

    const url = URL.createObjectURL(photo);
    setPhotoPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  function setValue<K extends keyof Candidate>(key: K, value: Candidate[K]) {
    setCandidate((current) => ({ ...current, [key]: value }));
    setError('');
  }

  function selectFile(
    event: ChangeEvent<HTMLInputElement>,
    kind: 'photo' | 'video' | 'receipt',
  ) {
    const file = event.target.files?.[0] ?? null;
    if (!file) return;

    const allowed = kind === 'video'
      ? ['video/mp4', 'video/webm', 'video/quicktime']
      : ['image/jpeg', 'image/png', 'image/webp'];
    const maxBytes = kind === 'video' ? 80 * 1024 * 1024 : 8 * 1024 * 1024;

    if (!allowed.includes(file.type) || file.size > maxBytes) {
      setError(kind === 'video'
        ? 'Videyo a dwe MP4, WEBM oswa MOV, epi li pa dwe depase 80 MB.'
        : 'Foto a dwe JPG, PNG oswa WEBP, epi li pa dwe depase 8 MB.');
      event.target.value = '';
      return;
    }

    if (kind === 'photo') setPhoto(file);
    if (kind === 'video') setVideo(file);
    if (kind === 'receipt') setReceipt(file);
    setError('');
  }

  function validate() {
    if (step === 0) {
      if (!candidate.fullName.trim() || !candidate.age || !candidate.city.trim()) {
        return 'Tanpri antre non konplè, laj ak vil kandida a.';
      }
      if (!Number.isInteger(age) || age < competition.minAge || age > competition.maxAge) {
        return 'Konkou 2027 la rezève pou kandida ki gen ant 12 ak 25 an.';
      }
    }

    if (step === 1 && (!photo || !video)) {
      return 'Chwazi yon foto klè ak yon videyo talan pou kontinye.';
    }

    if (step === 2) {
      if (minor) {
        if (!candidate.guardianName.trim() || !isValidEmail(candidate.guardianEmail)
          || !candidate.guardianPhone.trim() || !candidate.guardianConsent) {
          return 'Pou kandida minè: enfòmasyon paran/responsab legal ak konsantman obligatwa.';
        }
      } else if (!isValidEmail(candidate.contactEmail)) {
        return 'Tanpri antre yon adrès imel ki valab.';
      }
      if (!candidate.conditionsConsent) {
        return 'Ou dwe li epi aksepte kondisyon patisipasyon yo.';
      }
    }

    if (step === 3) {
      // Payment verification is deliberately disabled while official recipient
      // numbers are unconfigured. Demo users must not be asked to transfer money.
      if (paymentNumbersReady) {
        if (!candidate.paymentMethod || !candidate.transactionReference.trim() || !receipt) {
          return 'Chwazi metòd la, antre referans tranzaksyon an epi ajoute yon ekran prèv peman.';
        }
      }
    }

    if (step === 4 && !candidate.privacyConsent) {
      return 'Konfime ou konprann se yon demonstrasyon ki pa voye enfòmasyon.';
    }
    return '';
  }

  async function next(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const message = validate();

    if (message) {
      setError(message);
      return;
    }

    setError('');
    if (apiLive) {
      setSubmitting(true);
      try {
        if (step === 0 && !createdCandidateId) {
          const created = await createCandidate({
            full_name: candidate.fullName.trim(),
            age,
            gender: candidate.sex || null,
            city_commune: candidate.city.trim(),
            talent_category: candidate.category as TalentCategory,
            height_cm: candidate.height ? Number(candidate.height) : null,
            weight_kg: candidate.weight ? Number(candidate.weight) : null,
            talent_description: candidate.introduction.trim() || 'Talented H-POP applicant',
          });
          setCreatedCandidateId(created.id);
        }

        if (step === 1 && applicationId.trim() && photo && video) {
          await uploadApplicationMedia(applicationId.trim(), 'photo', photo);
          await uploadApplicationMedia(applicationId.trim(), 'audition_video', video);
        }

        if (
          step === 3 &&
          applicationId.trim() &&
          (candidate.paymentMethod === 'moncash' || candidate.paymentMethod === 'lajancash')
        ) {
          const payment = await initializePayment(applicationId.trim(), candidate.paymentMethod);
          setPaymentRedirectUrl(payment.redirect_url);
        }

        if (step === 3 && applicationId.trim() && candidate.paymentMethod === 'natcash') {
          if (!candidate.transactionReference.trim() || !receipt) {
            setError('Antre referans tranzaksyon NatCash la epi ajoute screenshot prèv peman an.');
            setSubmitting(false);
            return;
          }
          const payment = await initializePayment(applicationId.trim(), 'natcash');
          const card = await submitPaymentProof(
            applicationId.trim(),
            payment.id,
            candidate.transactionReference.trim(),
            receipt,
          );
          setReceiptCard(card);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to reach backend API.');
        setSubmitting(false);
        return;
      } finally {
        setSubmitting(false);
      }
    }

    if (step === steps.length - 1) {
      setCompleted(true);
    } else {
      setStep((current) => current + 1);
    }
  }

  function reset() {
    setCandidate({ ...emptyCandidate });
    setPhoto(null);
    setVideo(null);
    setReceipt(null);
    setStep(0);
    setCreatedCandidateId(null);
    setPaymentRedirectUrl(null);
    setReceiptCard(null);
    setCompleted(false);
    setError('');
  }

  if (completed) {
    return (
      <div className="audition-success">
        <span><Check size={36}/></span>
        <h2>Mèsi, {candidate.fullName.split(' ')[0]}!</h2>
        <p>
          Ou fini <strong>similasyon enskripsyon H-POP 2027 la</strong>.
          Sa pa yon kandidati soumèt, epi li pa yon konfimasyon peman.
          Pa gen foto, videyo, prèv peman oswa done pèsonèl ki ale sou sèvè.
        </p>
        <button className="button button-primary" onClick={reset}>
          Rekòmanse demonstrasyon an
        </button>
      </div>
    );
  }

  return (
    <form className="audition-form" onSubmit={next} noValidate>
      <div className="audition-form-heading">
        <div>
          <span className="eyebrow">H-POP TALENT COMPETITION 2027</span>
          <h2>Fè premye pa w sou sèn nan.</h2>
        </div>
        <span className="step-count">0{step + 1} / 05</span>
      </div>

      <div className="steps-indicator" aria-label="Etap enskripsyon yo">
        {steps.map((name, index) => (
          <div key={name} className={index <= step ? 'current' : ''}>
            <span>{index < step ? <Check size={14}/> : index + 1}</span>
            <small>{name}</small>
          </div>
        ))}
      </div>

      {step === 0 && (
        <div className="form-body">
          <h3>Ann fè konesans!</h3>
          <p>H-POP akeyi jèn ayisyen ki gen ant 12 ak 25 an.</p>
          <div className="form-grid">
            <label>Non konplè *
              <input value={candidate.fullName} onChange={(event) => setValue('fullName', event.target.value)} placeholder="Non ak siyati" autoComplete="name"/>
            </label>
            <label>Laj *
              <input type="number" min="12" max="25" value={candidate.age} onChange={(event) => setValue('age', event.target.value)} placeholder="Egzanp: 17"/>
            </label>
            <label>Sèks (opsyonèl)
              <select value={candidate.sex} onChange={(event) => setValue('sex', event.target.value)}>
                <option value="">Prefere pa di</option>
                <option value="Fi">Fi</option>
                <option value="Gason">Gason</option>
                <option value="Lòt">Lòt</option>
              </select>
            </label>
            <label>Vil / komin *
              <input value={candidate.city} onChange={(event) => setValue('city', event.target.value)} placeholder="Egzanp: Jakmèl"/>
            </label>
            <label>Kalite talan
              <select value={candidate.category} onChange={(event) => setValue('category', event.target.value)}>
                {talentCategories.map((item) => <option key={item}>{item}</option>)}
              </select>
            </label>
            <label>Tay (cm, opsyonèl)
              <input type="number" min="50" max="250" value={candidate.height} onChange={(event) => setValue('height', event.target.value)} placeholder="Egzanp: 165"/>
            </label>
            <label>Pwa (kg, opsyonèl)
              <input type="number" min="10" max="350" value={candidate.weight} onChange={(event) => setValue('weight', event.target.value)} placeholder="Egzanp: 55"/>
            </label>
            <label className="full-field">Pale nou de talan w
              <textarea rows={3} value={candidate.introduction} onChange={(event) => setValue('introduction', event.target.value)} placeholder="Kisa ou renmen fè? Kisa ou ta renmen aprann?"/>
            </label>
          </div>
          {group && (
            <div className="age-fee-display">
              <strong>{group.label} • {group.ages}</strong>
              <span>Frè enskripsyon: <b>{group.fee} HTG</b></span>
            </div>
          )}
          <div className="notice"><ShieldCheck size={20}/><span>Tay, pwa ak sèks opsyonèl. Pa mete done ki pa nesesè nan fòm nan.</span></div>
        </div>
      )}

      {step === 1 && (
        <div className="form-body">
          <h3>Montre nou talan w.</h3>
          <p>Chwazi fichye yo nan galri aparèy ou. Nan demo sa a yo pa kite aparèy ou.</p>
          <div className="upload-grid">
            <label className="upload-zone">
              {photoPreview ? <img src={photoPreview} alt="Aperçu foto kandida a"/> : <Camera size={35}/>}
              <strong>{photo ? photo.name : 'Foto san filtè'}</strong>
              <small>Vizaj ak tout kò • JPG, PNG, WEBP • 8 MB max</small>
              <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => selectFile(event, 'photo')}/>
              <span><UploadCloud size={16}/> Chwazi foto</span>
            </label>
            <label className="upload-zone">
              <FileVideo size={35}/>
              <strong>{video ? video.name : 'Videyo pèfòmans ou'}</strong>
              <small>MP4, MOV, WEBM • 80 MB max</small>
              <input type="file" accept="video/mp4,video/quicktime,video/webm" onChange={(event) => selectFile(event, 'video')}/>
              <span><UploadCloud size={16}/> Chwazi videyo</span>
            </label>
          </div>
          <div className="notice"><LockKeyhole size={20}/><span>Pa montre adrès lakay, lekòl, dokiman idantite oswa lòt enfòmasyon prive nan foto/videyo yo.</span></div>
          {apiLive && (
            <label className="contact-field" style={{ marginTop: '1rem' }}>ID aplikasyon (opsyonèl pou upload dirèk)
              <input value={applicationId} onChange={(event) => setApplicationId(event.target.value)} placeholder="UUID hpop.applications"/>
            </label>
          )}
        </div>
      )}

      {step === 2 && (
        <div className="form-body">
          <h3>{minor ? 'Otorizasyon paran / responsab legal' : 'Kontak ak kondisyon yo'}</h3>
          <p>{minor ? 'Pou tout kandida ki poko gen 18 an, yon responsab legal dwe bay otorizasyon li.' : 'Tanpri ban nou yon fason pou ekip odisyon an kontakte w.'}</p>
          {minor ? (
            <>
              <div className="form-grid">
                <label>Non responsab legal la *
                  <input value={candidate.guardianName} onChange={(event) => setValue('guardianName', event.target.value)} placeholder="Non konplè"/>
                </label>
                <label>Imel responsab la *
                  <input type="email" value={candidate.guardianEmail} onChange={(event) => setValue('guardianEmail', event.target.value)} placeholder="imel@egzanp.com"/>
                </label>
                <label className="full-field">Telefòn responsab la *
                  <input type="tel" value={candidate.guardianPhone} onChange={(event) => setValue('guardianPhone', event.target.value)} placeholder="+509 ..."/>
                </label>
              </div>
              <label className="checkbox-field">
                <input type="checkbox" checked={candidate.guardianConsent} onChange={(event) => setValue('guardianConsent', event.target.checked)}/>
                <span>Mwen deklare mwen se paran oswa responsab legal la epi mwen otorize kandida a patisipe nan pwosesis odisyon an.</span>
              </label>
            </>
          ) : (
            <label className="contact-field">Imel kandida a *
              <input type="email" value={candidate.contactEmail} onChange={(event) => setValue('contactEmail', event.target.value)} placeholder="imel@egzanp.com"/>
            </label>
          )}
          <label className="checkbox-field">
            <input type="checkbox" checked={candidate.conditionsConsent} onChange={(event) => setValue('conditionsConsent', event.target.checked)}/>
            <span>Mwen li kondisyon patisipasyon yo. Mwen konprann frè a pa garanti seleksyon pou 50 plas yo.</span>
          </label>
          <div className="notice"><ShieldCheck size={20}/><span>Yon kaz konsantman pa sifi pou verifye idantite responsab legal la. Vèsyon pwodiksyon an ap bezwen verifikasyon ki apwopriye.</span></div>
        </div>
      )}

      {step === 3 && (
        <div className="form-body">
          <h3>Etap peman an</h3>
          <p>Frè a depann de kategori laj ou. Peman dwe ale sèlman nan kont ofisyèl H-POP ki konfime.</p>
          <PaymentInstructions fee={group?.fee ?? 0}/>
          {paymentNumbersReady ? (
            <div className="form-grid payment-form-fields">
              <label>Metòd peman *
                <select value={candidate.paymentMethod} onChange={(event) => setValue('paymentMethod', event.target.value as PaymentMethod | '')}>
                  <option value="">Chwazi yon metòd</option>
                  <option value="natcash">NatCash</option>
                  <option value="moncash">MonCash</option>
                </select>
              </label>
              <label>Referans tranzaksyon *
                <input value={candidate.transactionReference} onChange={(event) => setValue('transactionReference', event.target.value)} placeholder="Kòd tranzaksyon"/>
              </label>
              <label className="upload-zone full-field receipt-upload">
                <ImageIcon size={28}/>
                <strong>{receipt ? receipt.name : 'Screenshot prèv peman *'}</strong>
                <small>JPG, PNG, WEBP • 8 MB max • sèlman ekip verifikasyon an dwe wè li</small>
                <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => selectFile(event, 'receipt')}/>
                <span><UploadCloud size={16}/> Chwazi screenshot</span>
              </label>
            </div>
          ) : apiLive && applicationId.trim() ? (
            <div className="form-grid payment-form-fields">
              <label>Metòd peman sou entènèt
                <select value={candidate.paymentMethod} onChange={(event) => setValue('paymentMethod', event.target.value as PaymentMethod | '')}>
                  <option value="">Chwazi yon metòd</option>
                  <option value="moncash">MonCash</option>
                  <option value="lajancash">LajanCash (HaitiPay)</option>
                  <option value="natcash">NatCash (prèv resi)</option>
                </select>
              </label>
              {candidate.paymentMethod === 'natcash' && (
                <>
                  <label>Referans tranzaksyon *
                    <input value={candidate.transactionReference} onChange={(event) => setValue('transactionReference', event.target.value)} placeholder="Kòd tranzaksyon NatCash"/>
                  </label>
                  <label className="upload-zone full-field receipt-upload">
                    <ImageIcon size={28}/>
                    <strong>{receipt ? receipt.name : 'Screenshot prèv peman *'}</strong>
                    <small>JPG, PNG, WEBP • 8 MB max • ekip verifikasyon an sèlman ap wè imaj la</small>
                    <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => selectFile(event, 'receipt')}/>
                    <span><UploadCloud size={16}/> Chwazi screenshot</span>
                  </label>
                </>
              )}
              {receiptCard && (
                <div className="notice full-field">
                  <ShieldCheck size={20}/>
                  <span>
                    Resi soumèt: <strong>{receiptCard.masked_reference}</strong> • Estati: <strong>{receiptCard.status}</strong>
                    {receiptCard.rejection_reason ? ` • Rezon: ${receiptCard.rejection_reason}` : ''}
                  </span>
                </div>
              )}
              {paymentRedirectUrl && (
                <div className="notice full-field">
                  <ShieldCheck size={20}/>
                  <span>Lyen peman kreye: <a href={paymentRedirectUrl} target="_blank" rel="noreferrer">Kontinye sou pòtay peman an</a></span>
                </div>
              )}
            </div>
          ) : (
            <div className="demo-no-payment">
              <strong>Demo: peman pa aktive.</strong>
              <p>Yon fwa H-POP konfime nimewo kont yo, fòm nan pral mande metòd, referans ak screenshot tranzaksyon an. Pou kounye a, ou ka kontinye san peman.</p>
            </div>
          )}
        </div>
      )}

      {step === 4 && (
        <div className="form-body">
          <h3>Verifye enfòmasyon yo.</h3>
          <div className="review-grid">
            <div><small>Non kandida</small><strong>{candidate.fullName}</strong></div>
            <div><small>Kategori laj</small><strong>{group?.label}</strong></div>
            <div><small>Frè</small><strong>{group?.fee} HTG</strong></div>
            <div><small>Talan</small><strong>{candidate.category}</strong></div>
            <div><small>Vil</small><strong>{candidate.city}</strong></div>
            <div><small>Foto</small><strong>{photo?.name}</strong></div>
            <div><small>Videyo</small><strong>{video?.name}</strong></div>
            <div><small>Prèv peman</small><strong>{receipt?.name ?? 'Pa aktive nan demo'}</strong></div>
          </div>
          <label className="checkbox-field">
            <input type="checkbox" checked={candidate.privacyConsent} onChange={(event) => setValue('privacyConsent', event.target.checked)}/>
            <span>Mwen konprann sa se yon demonstrasyon frontend. Dosye a pa soumèt, epi okenn peman pa verifye.</span>
          </label>
        </div>
      )}

      {error && <div className="form-error" role="alert">{error}</div>}
      <div className="form-controls">
        {step > 0 ? (
          <button className="button button-back" type="button" onClick={() => { setError(''); setStep((current) => current - 1); }}>
            <ArrowLeft size={18}/> Retounen
          </button>
        ) : (
          <span className="private-label"><LockKeyhole size={16}/> Demo prive</span>
        )}
        <button className="button button-primary" type="submit" disabled={submitting}>
          {submitting ? 'Ap voye...' : step === 4 ? (apiLive ? 'Soumèt' : 'Fini demonstrasyon an') : 'Kontinye'} <ArrowRight size={18}/>
        </button>
      </div>
    </form>
  );
}
