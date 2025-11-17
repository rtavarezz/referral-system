const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface EarningsData {
  total_earned: string;
  total_claimed: string;
  available_balance: string;
  breakdown_by_level: {
    level1: string;
    level2: string;
    level3: string;
  };
  top_referrals: Array<{
    user_id: string;
    email: string;
    total_earned_from_user: string;
  }>;
}

export interface NetworkData {
  level1: Array<{
    id: string;
    email: string;
    joined_at: string;
  }>;
  level2: Array<{
    id: string;
    email: string;
    joined_at: string;
  }>;
  level3: Array<{
    id: string;
    email: string;
    joined_at: string;
  }>;
}

export interface ReferralCodeResponse {
  referral_code: string;
}

export interface ClaimResponse {
  claimed_amount: string;
  new_balance: string;
}

/**
 * Generate referral code for current user.
 */
export async function generateReferralCode(): Promise<ReferralCodeResponse> {
  const res = await fetch(`${API_BASE_URL}/api/referral/generate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!res.ok) {
    throw new Error('Failed to generate referral code');
  }

  return res.json();
}

/**
 * Get user's earnings breakdown.
 */
export async function getEarnings(): Promise<EarningsData> {
  const res = await fetch(`${API_BASE_URL}/api/referral/earnings`, {
    cache: 'no-store',
  });

  if (!res.ok) {
    throw new Error('Failed to fetch earnings');
  }

  return res.json();
}

/**
 * Get user's referral network.
 */
export async function getNetwork(): Promise<NetworkData> {
  const res = await fetch(`${API_BASE_URL}/api/referral/network`, {
    cache: 'no-store',
  });

  if (!res.ok) {
    throw new Error('Failed to fetch network');
  }

  return res.json();
}

/**
 * Claim available commission.
 */
export async function claimCommission(amount?: string): Promise<ClaimResponse> {
  const res = await fetch(`${API_BASE_URL}/api/referral/claim`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ amount }),
  });

  if (!res.ok) {
    const error = await res.json();
    throw new Error(error.detail || 'Failed to claim commission');
  }

  return res.json();
}
