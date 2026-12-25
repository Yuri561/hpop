import type { TalentCategory } from '../types';

export type MediaKind = 'photo' | 'audition_video';
export type PaymentProviderName = 'moncash' | 'lajancash' | 'natcash' | 'manual';
export type PaymentProofStatus = 'pending_review' | 'verified' | 'rejected';
export type PaymentProofDecision = 'approve' | 'reject';

export interface CandidatePayload {
  full_name: string;
  age: number;
  gender?: string | null;
  city_commune: string;
  talent_category: TalentCategory;
  height_cm?: number | null;
  weight_kg?: number | null;
  talent_description: string;
}

export interface CandidateRecord extends CandidatePayload {
  id: string;
  created_at: string;
}

export interface MediaRecord {
  id: string;
  application_id: string;
  kind: MediaKind;
  status: string;
  storage_key: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

export interface PaymentRecord {
  id: string;
  application_id: string;
  provider: PaymentProviderName;
  order_id: string;
  provider_reference: string | null;
  amount: number;
  currency: string;
  status: string;
  redirect_url: string | null;
  created_at: string;
  updated_at: string;
  paid_at: string | null;
}

export interface PaymentListResponse {
  application_id: string;
  items: PaymentRecord[];
  total: number;
}

export interface PaymentProofCandidateCard {
  id: string;
  payment_id: string;
  application_id: string;
  provider: PaymentProviderName;
  masked_reference: string;
  status: PaymentProofStatus;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaymentProofStaffRecord {
  id: string;
  payment_id: string;
  application_id: string;
  provider: PaymentProviderName;
  submitted_by: string;
  transaction_reference: string;
  content_type: string;
  size_bytes: number;
  sha256_checksum: string;
  status: PaymentProofStatus;
  signed_url: string | null;
  expires_in_seconds: number | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaymentProofReviewQueueResponse {
  items: PaymentProofStaffRecord[];
  total: number;
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

const TOKEN_STORAGE_KEY = 'hpop_access_token';
const rawBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? '').trim().replace(/\/+$/, '');

export const API_BASE_URL = rawBaseUrl;
export const isApiConfigured = Boolean(rawBaseUrl);

export function getAccessToken(): string | null {
  try {
    return window.sessionStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setAccessToken(token: string): void {
  window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token.trim());
}

export function clearAccessToken(): void {
  try {
    window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  } catch {
    // Ignore storage access errors in restricted browsing modes.
  }
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!isApiConfigured) {
    throw new ApiError(0, 'Backend API URL (VITE_API_BASE_URL) is not configured.');
  }

  const headers = new Headers(init.headers);
  const token = getAccessToken();
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const isFormData = typeof FormData !== 'undefined' && init.body instanceof FormData;
  if (!isFormData && init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data && typeof data.detail === 'string') {
        detail = data.detail;
      }
    } catch {
      // Leave fallback error message.
    }
    throw new ApiError(response.status, detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export function listCandidates(): Promise<CandidateRecord[]> {
  return apiFetch<CandidateRecord[]>('/api/v1/candidates');
}

export function createCandidate(payload: CandidatePayload): Promise<CandidateRecord> {
  return apiFetch<CandidateRecord>('/api/v1/candidates', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function uploadApplicationMedia(
  applicationId: string,
  kind: MediaKind,
  file: File,
): Promise<MediaRecord> {
  const formData = new FormData();
  formData.append('kind', kind);
  formData.append('file', file);
  return apiFetch<MediaRecord>(`/api/v1/applications/${encodeURIComponent(applicationId)}/media`, {
    method: 'POST',
    body: formData,
  });
}

export function initializePayment(
  applicationId: string,
  provider: PaymentProviderName,
  idempotencyKey?: string,
): Promise<PaymentRecord> {
  const body: { provider: string; idempotency_key?: string } = { provider };
  if (idempotencyKey) {
    body.idempotency_key = idempotencyKey;
  }
  return apiFetch<PaymentRecord>(
    `/api/v1/applications/${encodeURIComponent(applicationId)}/payments`,
    {
      method: 'POST',
      body: JSON.stringify(body),
    },
  );
}

export function listApplicationPayments(applicationId: string): Promise<PaymentListResponse> {
  return apiFetch<PaymentListResponse>(
    `/api/v1/applications/${encodeURIComponent(applicationId)}/payments`,
  );
}

export function submitPaymentProof(
  applicationId: string,
  paymentId: string,
  transactionReference: string,
  file: File,
): Promise<PaymentProofCandidateCard> {
  const formData = new FormData();
  formData.append('transaction_reference', transactionReference.trim());
  formData.append('file', file);
  return apiFetch<PaymentProofCandidateCard>(
    `/api/v1/applications/${encodeURIComponent(applicationId)}/payments/${encodeURIComponent(paymentId)}/proof`,
    {
      method: 'POST',
      body: formData,
    },
  );
}

export function getPaymentProofStatus(
  applicationId: string,
  paymentId: string,
): Promise<PaymentProofCandidateCard> {
  return apiFetch<PaymentProofCandidateCard>(
    `/api/v1/applications/${encodeURIComponent(applicationId)}/payments/${encodeURIComponent(paymentId)}/proof`,
  );
}

export function listPaymentProofReviewQueue(
  statusFilter: PaymentProofStatus = 'pending_review',
): Promise<PaymentProofReviewQueueResponse> {
  return apiFetch<PaymentProofReviewQueueResponse>(
    `/api/v1/payments/proofs/review-queue?status=${encodeURIComponent(statusFilter)}`,
  );
}

export function verifyPaymentProof(
  paymentId: string,
  proofId: string,
  decision: PaymentProofDecision,
  rejectionReason?: string,
): Promise<PaymentProofStaffRecord> {
  const body: { decision: PaymentProofDecision; rejection_reason?: string } = { decision };
  if (decision === 'reject' && rejectionReason) {
    body.rejection_reason = rejectionReason.trim();
  }
  return apiFetch<PaymentProofStaffRecord>(
    `/api/v1/payments/${encodeURIComponent(paymentId)}/proof/${encodeURIComponent(proofId)}/verify`,
    {
      method: 'POST',
      body: JSON.stringify(body),
    },
  );
}
