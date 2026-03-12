# CI Atlas — 경쟁사 인텔리전스 플랫폼

> 키워드/브랜드를 검색하면 스크래퍼가 자동으로 경쟁사의 광고, 판매, 시장 점유율 데이터를 수집하고, SQLite DB에 저장, ChatGPT로 분석하는 로컬 경쟁사 모니터링 플랫폼

![CI Atlas Dashboard](https://img.shields.io/badge/CI%20Atlas-v1.0-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## 주요 기능

| 기능 | 설명 |
|------|------|
| 🔍 **키워드 스크래핑** | 키워드/브랜드 입력 → 네이버 쇼핑·뉴스 자동 수집 |
| 📊 **시장 점유율** | 수집된 상품 기반 브랜드별 점유율 실시간 계산 |
| 📣 **광고 인텔리전스** | 경쟁사 광고 상품 탐지 및 광고 강도 분석 |
| 💰 **가격 인텔리전스** | 브랜드별 최저·최고·평균가 추적 |
| 📰 **뉴스 모니터링** | 구글 뉴스 RSS + 네이버 뉴스 감성 분석 |
| ⚠️ **자동 알림** | 가격 급락·광고 급증·신제품 자동 감지 |
| 🤖 **AI 어드바이저** | ChatGPT 기반 경쟁 인사이트 및 전략 제안 |
| 💾 **데이터 저장** | SQLite DB + JSON 파일 자동 저장 |

---

## 설치 방법

### ⚡ 방법 1 — Claude Code 플러그인으로 설치 (권장)

**Step 1.** 터미널에서 플러그인 매니저 한 줄 설치:
```bash
curl -fsSL https://raw.githubusercontent.com/nicolekim-marqvision/competitive_intelligence/main/install-plugin.sh | bash
```

**Step 2.** Claude Code 재시작 후, 채팅창에 입력:
```
/plugin add competitive_intelligence
```

**Step 3.** 바로 사용:
```
/competitive_intelligence 코카콜라 vs 롯데칠성 분석해줘
/competitive_intelligence 대시보드
```

> API 키 설정: `/competitive_intelligence install` 실행 후 `~/competitive_intelligence/.env` 파일에 `OPENAI_API_KEY` 입력

---

### 방법 2 — 직접 설치 (git clone)

```bash
git clone https://github.com/nicolekim-marqvision/competitive_intelligence.git
cd competitive_intelligence
./setup.sh          # 패키지 설치 + Claude 플러그인 등록
nano .env           # OPENAI_API_KEY 입력
./run.sh            # 서버 시작 → http://localhost:8000
```

---

## 사용 방법

### 대시보드
1. 상단 검색창에 **키워드** (예: `코카콜라`), **고객사** (예: `롯데칠성`), **경쟁사** (예: `코카콜라`) 입력
2. **🔍 스크래핑 시작** 버튼 클릭
3. 30~60초 후 대시보드에 결과 자동 표시

### Claude Code 플러그인

설치 후 Claude Code에서:

```
/ci-atlas 코카콜라 vs 롯데칠성 시장 분석해줘
```

---

## 아키텍처

```
ci-atlas/
├── api/
│   ├── main.py          # FastAPI 서버 (라우트 정의)
│   ├── scraper.py       # 네이버·구글 스크래퍼
│   ├── database.py      # SQLite 연결
│   ├── models.py        # 데이터 모델
│   └── advisor.py       # OpenAI 어드바이저
├── dashboard/
│   └── index.html       # 웹 대시보드 (순수 HTML/JS)
├── data/
│   ├── ci_atlas.db      # SQLite 데이터베이스
│   └── scraped/         # JSON 원본 파일
├── plugin/
│   └── ci-atlas.md      # Claude Code 플러그인
├── .env.example
├── requirements.txt
├── setup.sh
└── run.sh
```

---

## 데이터 소스

| 소스 | 유형 | API 키 필요 |
|------|------|------------|
| 네이버 쇼핑 API | 상품·가격·리뷰 | ✅ (무료 발급) |
| 네이버 뉴스 API | 뉴스·감성 분석 | ✅ (무료 발급) |
| 구글 뉴스 RSS | 뉴스 | ❌ 불필요 |
| 네이버 쇼핑 웹 | 폴백 스크래핑 | ❌ 불필요 |

### 네이버 API 발급 (무료)
1. [네이버 개발자 센터](https://developers.naver.com/apps/#/register) 접속
2. 앱 등록 → **검색** API 선택
3. Client ID / Secret 발급 → `.env`에 입력

---

## Claude Code 플러그인 설치

```bash
# 자동 설치 (setup.sh 실행 시 자동)
cp plugin/ci-atlas.md ~/.claude/commands/ci-atlas.md

# 사용
/ci-atlas [질문 또는 분석 요청]
```

---

## API 문서

서버 실행 후 http://localhost:8000/docs 에서 Swagger UI 확인

| 엔드포인트 | 메서드 | 설명 |
|-----------|--------|------|
| `/api/scrape` | POST | 스크래핑 시작 |
| `/api/summary` | GET | 대시보드 데이터 조회 |
| `/api/chat` | POST | AI 어드바이저 질문 |
| `/api/alerts` | GET | 경쟁 알림 조회 |
| `/api/keywords` | GET | 추적 키워드 목록 |
| `/api/files` | GET | 저장된 JSON 파일 목록 |

---

## 라이선스

MIT License — 누구나 자유롭게 사용, 수정, 배포 가능
