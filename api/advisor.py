"""
CI Atlas AI Advisor — OpenAI GPT integration
"""

import os
import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def build_context(keyword: str, db_summary: dict) -> str:
    """Build system context from DB summary data"""
    lines = [
        f"당신은 경쟁사 인텔리전스 전문가입니다.",
        f"현재 분석 중인 키워드: '{keyword}'",
        f"고객사: {db_summary.get('target_brand', '미설정')}",
        f"경쟁사: {db_summary.get('competitor', '미설정')}",
        "",
        "=== 수집된 데이터 요약 ===",
    ]

    ms = db_summary.get("market_share", [])
    if ms:
        lines.append("\n[시장 점유율]")
        for item in ms[:5]:
            lines.append(f"  - {item['brand']}: {item['share']}% (제품 {item['product_count']}개, 평균가 {item['avg_price']:,}원)")

    products = db_summary.get("products", [])
    if products:
        lines.append(f"\n[수집된 상품] 총 {len(products)}개")
        brand_prices = {}
        for p in products:
            b = p.get("brand") or "기타"
            if b not in brand_prices:
                brand_prices[b] = []
            if p.get("price", 0) > 0:
                brand_prices[b].append(p["price"])
        for brand, prices in list(brand_prices.items())[:5]:
            if prices:
                lines.append(f"  - {brand}: 최저 {min(prices):,}원 ~ 최고 {max(prices):,}원 ({len(prices)}개)")

    news = db_summary.get("news", [])
    if news:
        lines.append(f"\n[최신 뉴스] 총 {len(news)}건")
        for n in news[:5]:
            lines.append(f"  - [{n.get('sentiment', 'neutral')}] {n.get('title', '')[:80]}")

    alerts = db_summary.get("alerts", [])
    if alerts:
        lines.append(f"\n[경쟁 알림] {len(alerts)}건")
        for a in alerts[:3]:
            lines.append(f"  - [{a.get('severity', 'low')}] {a.get('message', '')}")

    lines.append("\n위 데이터를 기반으로 정확하고 실용적인 인사이트를 한국어로 제공하세요.")
    lines.append("답변은 구체적인 수치를 포함하고, 액션 아이템을 제안하세요.")

    return "\n".join(lines)


def ask(question: str, keyword: str, db_summary: dict, history: list[dict] | None = None) -> str:
    """Ask GPT a question about the competitive intelligence data"""
    if not OPENAI_API_KEY:
        return (
            "⚠️ OpenAI API 키가 설정되지 않았습니다.\n"
            "`.env` 파일에 `OPENAI_API_KEY=sk-...`를 설정하세요.\n\n"
            f"[오프라인 분석] 키워드 '{keyword}'에 대한 데이터:\n"
            + _offline_analysis(keyword, db_summary)
        )

    client = OpenAI(api_key=OPENAI_API_KEY)
    system_ctx = build_context(keyword, db_summary)

    messages = [{"role": "system", "content": system_ctx}]
    if history:
        messages.extend(history[-6:])  # last 3 turns
    messages.append({"role": "user", "content": question})

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            max_tokens=1000,
            temperature=0.3,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"OpenAI error: {e}")
        return f"AI 응답 오류: {str(e)}\n\n" + _offline_analysis(keyword, db_summary)


def _offline_analysis(keyword: str, db_summary: dict) -> str:
    """Basic analysis without GPT — fallback"""
    lines = []
    ms = db_summary.get("market_share", [])
    products = db_summary.get("products", [])
    news = db_summary.get("news", [])

    if ms:
        top = ms[0]
        lines.append(f"• 현재 '{keyword}' 시장에서 {top['brand']}이(가) {top['share']}% 점유율로 선두입니다.")
        if len(ms) > 1:
            second = ms[1]
            gap = round(top["share"] - second["share"], 1)
            lines.append(f"• 2위 {second['brand']}({second['share']}%)와 {gap}%p 차이입니다.")

    if products:
        ad_count = sum(1 for p in products if p.get("is_ad"))
        lines.append(f"• 총 {len(products)}개 상품 수집, 광고 상품 {ad_count}개 감지되었습니다.")

    pos_news = [n for n in news if n.get("sentiment") == "positive"]
    neg_news = [n for n in news if n.get("sentiment") == "negative"]
    if news:
        lines.append(f"• 뉴스 {len(news)}건: 긍정 {len(pos_news)}건, 부정 {len(neg_news)}건")

    alerts = db_summary.get("alerts", [])
    if alerts:
        lines.append(f"• 주요 알림 {len(alerts)}건이 감지되었습니다:")
        for a in alerts[:3]:
            lines.append(f"  - {a.get('message', '')}")

    return "\n".join(lines) if lines else "수집된 데이터가 없습니다. 먼저 스크래핑을 실행하세요."
