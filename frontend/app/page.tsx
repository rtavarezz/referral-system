import { getEarnings } from '@/lib/api';
import ReferralCode from '@/components/ReferralCode';
import EarningsSummary from '@/components/EarningsSummary';

export default async function DashboardPage() {
  let earnings;

  try {
    earnings = await getEarnings();
  } catch (error) {
    return (
      <div className="text-center py-12">
        <h1 className="text-2xl font-bold text-red-600 mb-4">Failed to Load Dashboard</h1>
        <p className="text-gray-600">Make sure the backend API is running at http://localhost:8000</p>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold mb-2">Referral Dashboard</h1>
        <p className="text-gray-600">Track your earnings and manage your referral network</p>
      </div>

      <ReferralCode />

      <div>
        <h2 className="text-2xl font-bold mb-4">Your Earnings</h2>
        <EarningsSummary data={earnings} />
      </div>
    </div>
  );
}
