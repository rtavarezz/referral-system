import type { NetworkData } from '@/lib/api';

interface Props {
  data: NetworkData;
}

export default function NetworkTree({ data }: Props) {
  const totalReferrals = data.level1.length + data.level2.length + data.level3.length;

  return (
    <div className="space-y-6">
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
        <h3 className="text-2xl font-bold text-blue-900">
          {totalReferrals} Total Referrals
        </h3>
        <p className="text-blue-700 mt-1">
          {data.level1.length} direct, {data.level2.length} second tier, {data.level3.length} third tier
        </p>
      </div>

      {data.level1.length > 0 && (
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <h3 className="text-lg font-semibold mb-4 text-green-700">
            Level 1: Direct Referrals ({data.level1.length})
          </h3>
          <div className="space-y-2">
            {data.level1.map((user) => (
              <div key={user.id} className="flex justify-between items-center p-3 bg-green-50 rounded">
                <div>
                  <p className="font-medium">{user.email}</p>
                  <p className="text-sm text-gray-600">
                    Joined {new Date(user.joined_at).toLocaleDateString()}
                  </p>
                </div>
                <span className="bg-green-600 text-white px-3 py-1 rounded text-sm">
                  30% commission
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {data.level2.length > 0 && (
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <h3 className="text-lg font-semibold mb-4 text-yellow-700">
            Level 2: Second Tier ({data.level2.length})
          </h3>
          <div className="space-y-2">
            {data.level2.map((user) => (
              <div key={user.id} className="flex justify-between items-center p-3 bg-yellow-50 rounded">
                <div>
                  <p className="font-medium">{user.email}</p>
                  <p className="text-sm text-gray-600">
                    Joined {new Date(user.joined_at).toLocaleDateString()}
                  </p>
                </div>
                <span className="bg-yellow-600 text-white px-3 py-1 rounded text-sm">
                  3% commission
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {data.level3.length > 0 && (
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <h3 className="text-lg font-semibold mb-4 text-orange-700">
            Level 3: Third Tier ({data.level3.length})
          </h3>
          <div className="space-y-2">
            {data.level3.map((user) => (
              <div key={user.id} className="flex justify-between items-center p-3 bg-orange-50 rounded">
                <div>
                  <p className="font-medium">{user.email}</p>
                  <p className="text-sm text-gray-600">
                    Joined {new Date(user.joined_at).toLocaleDateString()}
                  </p>
                </div>
                <span className="bg-orange-600 text-white px-3 py-1 rounded text-sm">
                  2% commission
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {totalReferrals === 0 && (
        <div className="bg-gray-50 border border-gray-200 rounded-lg p-12 text-center">
          <p className="text-gray-500 text-lg">No referrals yet</p>
          <p className="text-gray-400 mt-2">Share your referral code to start building your network</p>
        </div>
      )}
    </div>
  );
}
