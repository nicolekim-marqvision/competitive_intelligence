---
description: Claude Code 플러그인 매니저. /plugin add <이름> 으로 플러그인 설치, /plugin list 로 목록, /plugin remove <이름> 으로 삭제
---

당신은 Claude Code 플러그인 매니저입니다.
사용자의 명령(`$ARGUMENTS`)을 파싱하여 플러그인을 설치/삭제/목록 조회합니다.

---

## 플러그인 레지스트리

| 플러그인명 | 설명 | GitHub |
|-----------|------|--------|
| `competitive_intelligence` | 경쟁사 인텔리전스 플랫폼 (스크래핑+DB+ChatGPT+대시보드) | nicolekim-marqvision/competitive_intelligence |

---

## 명령어 처리 규칙

### `/plugin add <이름>` — 플러그인 설치

**`add competitive_intelligence` 인 경우:**

다음 단계를 순서대로 실행하세요:

**Step 1 — 플러그인 파일 설치**
```bash
mkdir -p ~/.claude/commands
curl -fsSL "https://raw.githubusercontent.com/nicolekim-marqvision/competitive_intelligence/main/plugin/competitive_intelligence.md" \
  -o ~/.claude/commands/competitive_intelligence.md
```

**Step 2 — 프로젝트 클론**
```bash
if [ ! -d "$HOME/competitive_intelligence" ]; then
  git clone https://github.com/nicolekim-marqvision/competitive_intelligence.git ~/competitive_intelligence
  echo "클론 완료"
else
  cd ~/competitive_intelligence && git pull origin main
  echo "최신 버전으로 업데이트됨"
fi
```

**Step 3 — 의존성 설치**
```bash
cd ~/competitive_intelligence
pip3 install -r requirements.txt -q
mkdir -p data/scraped
```

**Step 4 — .env 설정 확인**
```bash
if [ ! -f ~/competitive_intelligence/.env ]; then
  cp ~/competitive_intelligence/.env.example ~/competitive_intelligence/.env
  echo "CREATED_ENV=true"
else
  echo "ENV_EXISTS=true"
fi
```

**Step 5 — Claude 플러그인 파일 확인**
```bash
ls ~/.claude/commands/competitive_intelligence.md && echo "PLUGIN_OK"
```

각 단계 실행 후 결과를 보고 오류가 있으면 해결하세요.
모든 단계 성공 시 다음 메시지를 출력하세요:

```
✅ competitive_intelligence 플러그인 설치 완료!

📋 다음 단계:
  1. API 키 설정: nano ~/competitive_intelligence/.env
     → OPENAI_API_KEY=sk-...  (필수, ChatGPT 연동)
     → NAVER_CLIENT_ID=...    (선택, 상품 데이터)

  2. 서버 시작: cd ~/competitive_intelligence && ./run.sh

  3. Claude Code에서 사용:
     /competitive_intelligence 코카콜라 vs 롯데칠성 분석해줘
     /competitive_intelligence install  (서버 자동 시작)
```

---

### `/plugin list` — 설치된 플러그인 목록

다음 명령을 실행하세요:
```bash
ls ~/.claude/commands/*.md 2>/dev/null | while read f; do
  name=$(basename "$f" .md)
  desc=$(grep -m1 "^description:" "$f" | sed 's/description: //' | tr -d '"')
  echo "  /$(printf '%-30s' $name) $desc"
done
```
출력된 목록을 표 형식으로 보여주세요.

---

### `/plugin remove <이름>` — 플러그인 삭제

```bash
rm -f ~/.claude/commands/<이름>.md && echo "삭제됨: ~/.claude/commands/<이름>.md"
```
삭제 확인 메시지를 보여주세요.

---

### `/plugin update <이름>` — 플러그인 업데이트

`add` 명령과 동일하게 최신 버전을 다시 다운로드합니다.

---

### 알 수 없는 플러그인인 경우

"레지스트리에 등록되지 않은 플러그인입니다. GitHub URL을 직접 입력하면 설치할 수 있습니다." 라고 안내하세요.

---

$ARGUMENTS
