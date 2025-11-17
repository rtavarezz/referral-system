# Frontend

Next.js 14 dashboard for viewing referral earnings, networks, and codes.

## Setup

```bash
npm install
npm run dev
```

The app runs at `http://localhost:3000`.

## Structure

- `app/` - Pages (dashboard, network view)
- `components/` - Reusable UI (ReferralCode, EarningsSummary, NetworkTree)
- `lib/api.ts` - Type-safe API client

## Backend Dependency

The frontend expects the backend API at `http://localhost:8000`. Start the backend first.
