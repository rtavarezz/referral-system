#!/bin/bash

echo "Verifying project structure"
echo
echo

errors=0

# Function to check if file exists
check_file() {
    if [ -f "$1" ]; then
        echo "Found $1"
    else
        echo "Missing $1"
        errors=$((errors + 1))
    fi
}

# Backend files
echo "Backend files"
check_file "backend/requirements.txt"
check_file "backend/alembic.ini"
check_file "backend/app/main.py"
check_file "backend/app/database.py"
check_file "backend/app/config.py"
check_file "backend/app/constants.py"
check_file "backend/app/models/user.py"
check_file "backend/app/schemas/referral.py"
check_file "backend/app/services/commission.py"
check_file "backend/app/routes/referral.py"
check_file "backend/app/utils/code_generator.py"
check_file "backend/tests/conftest.py"
check_file "backend/tests/test_commission_engine.py"
check_file "backend/tests/test_api.py"
check_file "backend/seed_data.py"
echo

# Frontend files
echo "Frontend files"
check_file "frontend/package.json"
check_file "frontend/tsconfig.json"
check_file "frontend/next.config.js"
check_file "frontend/tailwind.config.js"
check_file "frontend/app/layout.tsx"
check_file "frontend/app/page.tsx"
check_file "frontend/app/network/page.tsx"
check_file "frontend/components/ReferralCode.tsx"
check_file "frontend/components/EarningsSummary.tsx"
check_file "frontend/components/NetworkTree.tsx"
check_file "frontend/lib/api.ts"
echo

# Documentation
echo "Documentation"
check_file "README.md"
check_file "backend/README.md"
check_file "frontend/README.md"
echo

# Count files
backend_py=$(find backend -name "*.py" -not -path "*/venv/*" -not -path "*/__pycache__/*" | wc -l)
frontend_ts=$(find frontend -name "*.tsx" -o -name "*.ts" | wc -l)

echo
echo "Statistics"
echo "  Backend Python files $backend_py"
echo "  Frontend TS or TSX files $frontend_ts"
echo

if [ $errors -eq 0 ]; then
    echo "All files present. Structure verified successfully."
    exit 0
else
    echo "$errors missing file entries detected."
    exit 1
fi
