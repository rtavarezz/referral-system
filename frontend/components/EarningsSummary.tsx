'use client';

import { useState } from 'react';
import { claimCommission } from '@/lib/api';
import type { EarningsData } from '@/lib/api';

interface Props {
  data: EarningsData;
}

export default function EarningsSummary({ data }: Props) {
  const [claiming, setClaiming] = useState(false);
  const [claimError, setClaimError] = useState<string | null>(null);
  const [claimSuccess, setClaimSuccess] = useState(false);

  const formatBalance = (value: string) => {
    const num = parseFloat(value);
    return num.toFixed(2);
  };

  async function handleClaim() {
    setClaiming(true);
    setClaimError(null);
    setClaimSuccess(false);

    try {
      await claimCommission();
      setClaimSuccess(true);
      setTimeout(() => {
        window.location.reload();
      }, 1500);
    } catch (error) {
      setClaimError(error instanceof Error ? error.message : 'Failed to claim');
    } finally {
      setClaiming(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <h3 className="text-sm text-gray-600 mb-2">Total Earned</h3>
          <p className="text-3xl font-bold text-green-600">{formatBalance(data.total_earned)} XP</p>
        </div>

        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <h3 className="text-sm text-gray-600 mb-2">Total Claimed</h3>
          <p className="text-3xl font-bold text-gray-700">{formatBalance(data.total_claimed)} XP</p>
        </div>

        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <h3 className="text-sm text-gray-600 mb-2">Available</h3>
          <p className="text-3xl font-bold text-blue-600">{formatBalance(data.available_balance)} XP</p>
        </div>
      </div>

      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <h3 className="text-lg font-semibold mb-4">Breakdown by Level</h3>
        <div className="space-y-2">
          <div className="flex justify-between">
            <span className="text-gray-600">Level 1 (Direct Referrals)</span>
            <span className="font-semibold">{formatBalance(data.breakdown_by_level.level1)} XP</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-600">Level 2 (Second Tier)</span>
            <span className="font-semibold">{formatBalance(data.breakdown_by_level.level2)} XP</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-600">Level 3 (Third Tier)</span>
            <span className="font-semibold">{formatBalance(data.breakdown_by_level.level3)} XP</span>
          </div>
        </div>
      </div>

      {data.top_referrals.length > 0 && (
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <h3 className="text-lg font-semibold mb-4">Top Referrals</h3>
          <div className="space-y-3">
            {data.top_referrals.map((referral) => (
              <div key={referral.user_id} className="flex justify-between items-center border-b pb-2">
                <span className="text-gray-700">{referral.email}</span>
                <span className="font-semibold text-green-600">
                  +{formatBalance(referral.total_earned_from_user)} XP
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <button
          onClick={handleClaim}
          disabled={claiming || parseFloat(data.available_balance) === 0}
          className="w-full bg-green-600 text-white px-6 py-3 rounded-lg hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed font-semibold"
        >
          {claiming ? 'Claiming...' : `Claim ${formatBalance(data.available_balance)} XP`}
        </button>

        {claimError && (
          <p className="mt-2 text-red-600 text-sm">{claimError}</p>
        )}

        {claimSuccess && (
          <p className="mt-2 text-green-600 text-sm">Successfully claimed! Refreshing...</p>
        )}
      </div>
    </div>
  );
}
