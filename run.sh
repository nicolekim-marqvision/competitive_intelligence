#!/bin/bash
# CI Atlas — 서버 시작

cd "$(dirname "$0")"

# .env 로드
if [ -f .env ]; then
  export $(grep -v '^#' .env | grep -v '^$' | xargs)
fi

PORT=${API_PORT:-8000}

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  CI Atlas 서버 시작 중..."
echo "  http://localhost:$PORT"
echo "  종료: Ctrl+C"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

python3 -m uvicorn api.main:app --host 0.0.0.0 --port "$PORT" --reload
