'use client';

import { useState, useEffect } from 'react';
import { generateReferralCode, type ReferralCodeResponse } from '@/lib/api';

export default function ReferralCode() {
  const [code, setCode] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    loadCode();
  }, []);

  async function loadCode() {
    try {
      const data = await generateReferralCode();
      setCode(data.referral_code);
    } catch (error) {
      console.error('Failed to load referral code:', error);
    } finally {
      setLoading(false);
    }
  }

  function copyToClipboard() {
    if (code) {
      navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }

  if (loading) {
    return <div className="text-gray-500">Loading...</div>;
  }

  if (!code) {
    return <div className="text-red-500">Failed to load referral code</div>;
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-6">
      <h2 className="text-xl font-semibold mb-4">Your Referral Code</h2>
      <div className="flex items-center gap-4">
        <code className="bg-gray-100 px-4 py-2 rounded text-2xl font-mono">
          {code}
        </code>
        <button
          onClick={copyToClipboard}
          className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
        >
          {copied ? 'Copied!' : 'Copy'}
        </button>
      </div>
      <p className="mt-4 text-gray-600 text-sm">
        Share this code with others to earn commissions on their trading fees.
      </p>
    </div>
  );
}
