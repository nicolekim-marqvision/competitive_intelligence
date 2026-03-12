#!/bin/bash
# CI Atlas — 설치 스크립트
set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  CI Atlas 설치 시작"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 1. Python 패키지 설치
echo "[1/4] Python 패키지 설치 중..."
pip3 install -r requirements.txt -q
echo "  ✓ 패키지 설치 완료"

# 2. .env 파일 생성
if [ ! -f .env ]; then
  cp .env.example .env
  echo "[2/4] .env 파일 생성됨 — API 키를 입력하세요: nano .env"
else
  echo "[2/4] .env 파일 이미 존재함"
fi

# 3. data 디렉토리 생성
mkdir -p data/scraped
echo "[3/4] data 디렉토리 준비 완료"

# 4. Claude Code 플러그인 설치
CLAUDE_COMMANDS="$HOME/.claude/commands"
mkdir -p "$CLAUDE_COMMANDS"
cp plugin/ci-atlas.md "$CLAUDE_COMMANDS/ci-atlas.md"
echo "[4/4] Claude 플러그인 설치됨: $CLAUDE_COMMANDS/ci-atlas.md"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅ 설치 완료!"
echo ""
echo "  시작하기:"
echo "  1. nano .env  →  OPENAI_API_KEY 입력"
echo "  2. ./run.sh   →  서버 시작"
echo "  3. 브라우저에서 http://localhost:8000 접속"
echo ""
echo "  Claude Code에서: /ci-atlas"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
