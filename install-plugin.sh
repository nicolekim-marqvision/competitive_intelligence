#!/bin/bash
# CI Atlas 플러그인 매니저 설치 스크립트
# 사용법: curl -fsSL https://raw.githubusercontent.com/nicolekim-marqvision/competitive_intelligence/main/install-plugin.sh | bash

set -e

COMMANDS_DIR="$HOME/.claude/commands"
PLUGIN_URL="https://raw.githubusercontent.com/nicolekim-marqvision/competitive_intelligence/main/plugin/plugin.md"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  CI Atlas 플러그인 매니저 설치"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 1. Claude commands 디렉토리 생성
mkdir -p "$COMMANDS_DIR"

# 2. /plugin 매니저 다운로드
echo "[1/2] 플러그인 매니저 다운로드 중..."
curl -fsSL "$PLUGIN_URL" -o "$COMMANDS_DIR/plugin.md"
echo "  ✓ ~/.claude/commands/plugin.md 설치됨"

# 3. competitive_intelligence 플러그인도 바로 설치
echo "[2/2] competitive_intelligence 플러그인 다운로드 중..."
curl -fsSL "https://raw.githubusercontent.com/nicolekim-marqvision/competitive_intelligence/main/plugin/competitive_intelligence.md" \
  -o "$COMMANDS_DIR/competitive_intelligence.md"
echo "  ✓ ~/.claude/commands/competitive_intelligence.md 설치됨"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅ 설치 완료!"
echo ""
echo "  Claude Code 재시작 후 사용 가능:"
echo ""
echo "  /plugin add competitive_intelligence   (프로젝트 설치)"
echo "  /plugin list                          (설치된 플러그인 목록)"
echo ""
echo "  /competitive_intelligence 코카콜라 vs 롯데칠성 분석해줘"
echo "  /competitive_intelligence 대시보드"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
