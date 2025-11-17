# Referral Commission System

This project implements a simple, clear referral system for spot trading fees. When a trader makes a trade, they get a bit of their fee back as cashback, and the people who referred them earn commissions through three levels. The backend handles all the logic around fee splitting, safe balance updates, and auditability. The frontend provides a small dashboard to show referral codes, earnings, and claims without turning this into a full production app.

## System Overview

Trades come into the system through a single FastAPI webhook endpoint. When a trade arrives, the service opens a database transaction, locks the trader and any upstream referrers, calculates the cashback and commissions, and records everything as immutable events. The fee is split as follows:

- 10% cashback to the trader  
- 30% to level-one referrer  
- 3% to level-two referrer  
- 2% to level-three referrer  
- the remaining 55% goes to treasury  

User totals are kept on the user record so the dashboard can load quickly without summing thousands of events every time.

## Repository Layout

1. `backend/` — FastAPI, SQLAlchemy models, business logic, and tests.
2. `frontend/` — A small Next.js 14 dashboard for inspecting codes, earnings, and networks.

## Backend Overview

The backend exposes a clean REST API powered by FastAPI. SQLAlchemy 2.0 talks to PostgreSQL, and every commission write happens inside a transaction with `SELECT FOR UPDATE` locks so that concurrent trades against the same user don't step on each other. All earnings are written into a `commission_events` table for auditability. Pytest covers both logic and routing so changes can be made confidently.

### Setup Instructions

```
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
createdb referral_system
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000` and the docs at `http://localhost:8000/docs`.

### Running Tests

```bash
cd backend
source venv/bin/activate
pytest -v
```

These tests cover the standard commission split, custom rate overrides, fee/commission waivers, idempotency, and the full webhook flow. All 19 tests should pass.

## Frontend Overview

The frontend uses Next.js 14 with server components to keep things fast. A tiny client in `frontend/lib/api.ts` handles typed fetch calls. Components like `ReferralCode.tsx` and `EarningsSummary.tsx` aim to stay readable and focused on the data users care about.

### Frontend Setup

```
cd frontend
npm install
npm run dev
```

Your dashboard will be available at `http://localhost:3000`.

## Using the System

The API supports:

- `POST /api/referral/register` — create a user and optionally attach a referrer  
- `POST /api/referral/generate` — generate or return a referral code  
- `GET /api/referral/network` — get a user's three-level network  
- `GET /api/referral/earnings` — see earnings, claimed amounts, and per‑user breakdowns  
- `POST /api/referral/claim` — claim available commission  
- `POST /api/webhook/trade` — simulate a trade and distribute commissions  

All fee math uses Python's `Decimal` type. Each trade writes at most four commission events, so throughput is predictable.

### Testing the Referral System

Run these commands to verify the commission cascade:

```bash
# 1. Demo user trades and earns 10% cashback
curl -X POST http://localhost:8000/api/referral/webhook/trade \
  -H "Content-Type: application/json" \
  -d '{"trade_id":"t1","user_id":"12345678-1234-4234-9234-123456789012","fee_paid":"100.00"}'
# Returns: {"cashback":"10.00","level1":"0",...}

# 2. Register a new user with demo's referral code
curl -X POST http://localhost:8000/api/referral/register \
  -H "Content-Type: application/json" \
  -d '{"email":"newuser@test.com","referral_code":"DEMO001"}'
# Returns: {"user_id":"<NEW_USER_ID>",...}

# 3. New user trades, demo earns 30% commission
curl -X POST http://localhost:8000/api/referral/webhook/trade \
  -H "Content-Type: application/json" \
  -d '{"trade_id":"t2","user_id":"<NEW_USER_ID>","fee_paid":"100.00"}'
# Returns: {"cashback":"10.00","level1":"30.00",...}

# 4. Check demo user's total earnings
curl http://localhost:8000/api/referral/earnings
# Shows total earned (40 XP), breakdown by level, top referrals
```

Visit `http://localhost:3000` to see the dashboard update in real time.

## Questions and Assumptions

A few parts of the spec were intentionally left open-ended. Here’s how I approached them, along with what I would confirm with the team before finalizing anything:

**1. Fee tiers (0.5%, 1%)**  
I ignored tier calculations and assumed everyone uses the same base tier. The assignment focused on referral logic, so fee tiers felt out of scope.

**2. Circular referrals**  
I didn’t add cycle detection. Users can only have one referrer, and the chain caps out at three levels anyway. In normal signup flows, cycles shouldn’t happen. For production security, I’d add explicit checks.

**3. Claim endpoint**  
I implemented real claim logic instead of a stub. It was simple enough and shows the atomic balance-update patterns you’d want in a real system.

**4. Multi‑chain support**  
The schema can support multiple token types, but I implemented everything using XP as recommended. Multi-chain logic would add noise here.

**5. Webhook signatures**  
I didn’t implement real signature verification — just left a note describing how HMAC validation would work. This usually depends on shared secrets.

**6. Frontend scope**  
I built a lightweight dashboard (earnings, network, claim button). I focused on functionality over UI flourishes.

**7. Referral codes vs URL parameters**  
The backend just accepts referral codes. The frontend can put them in URLs as needed. This keeps responsibilities clean.

**8. Concurrent trades**  
Handled via row‑level locks. This is the simplest and most reliable approach using PostgreSQL.

## Intentional Shortcuts

To keep the project focused and practical, I intentionally left out a few areas that would normally be present in a production environment:

- Authentication is mocked: the assignment was about commission logic, not auth flows.  
- Pagination uses basic limit/offset. Three-level networks are small, and cursor pagination can be added later.  
- The webhook runs synchronously. In production this would likely run behind a queue for higher throughput.  
- Rate limiting and webhook signature validation are documented but not implemented.  
- Only XP payouts are wired even though the schema supports multiple token types.  

These choices kept the project centered on the core engineering challenges: correct fee distribution, concurrency safety, and clean architecture.
