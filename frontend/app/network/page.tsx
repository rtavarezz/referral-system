import { getNetwork } from '@/lib/api';
import NetworkTree from '@/components/NetworkTree';

export default async function NetworkPage() {
  let network;

  try {
    network = await getNetwork();
  } catch (error) {
    return (
      <div className="text-center py-12">
        <h1 className="text-2xl font-bold text-red-600 mb-4">Failed to Load Network</h1>
        <p className="text-gray-600">Make sure the backend API is running at http://localhost:8000</p>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold mb-2">Referral Network</h1>
        <p className="text-gray-600">View all users in your 3-level referral network</p>
      </div>

      <NetworkTree data={network} />
    </div>
  );
}
