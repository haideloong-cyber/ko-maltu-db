#!/usr/bin/env python3
"""ko-maltu-db v1.2.0 마이그레이션: avoid_examples 골격 정리 + Track E 전수 검수 + 방언 밈 정리.

v1.1.1에서 문어체/번역투 대조문으로 재작성된 `avoid_examples`가 결정론적 문법 프레임을
반복 적용하면서, 같은 문장 골격(레코드 category만 바뀐 문장)이 한 파일 안에서 수십 번
반복되는 2차 보일러플레이트가 되었다. v1.2.0은 이것을 다음과 같이 정리한다.

1. `avoid_examples` 골격 반복 제거 (P0-1 · P1-1)
   - 레코드 category·따옴표·치환자 슬롯·숫자·고유명사풍 호칭을 마스킹한 골격이 한 파일에서
     `AVOID_SKELETON_MAX_PER_FILE`(5)회를 넘거나, 2단계 상투어(`문제로 도움이 필요합니다` ·
     `관련 문의를 접수하였습니다` · `도움이 되셨길 바랍니다`)가 들어 있는 항목을 교체한다.
   - 교체문은 새 보일러플레이트가 아니라 **그 레코드의 실제 발화(또는 base_text·응답)를
     미묘한 번역투로 변형한 하드 네거티브**다: 주어 남발(저는/나는), `~하는 것이 가능하다`,
     `~되어졌다`, `~에 의해`, `-들` 남발, `~을 진행하다`, `~에 관한`, `~을 통해`, `당신의`.
   - 발화가 너무 짧거나(초단문) 변형할 곳이 없으면 레코드 metadata(category·상황·의도)를
     이용한 번역투 문장 풀에서 고르고, 파일별 골격 5회 상한을 지킨다.
   - v0.9의 AI 회귀 키워드 불변식(`short_reactions_v9` · `in_character_refusal_v9`)을 유지한다.
2. Track E(`emotion_matrix_v11.jsonl`) 20그룹 × 5감정 = 100건 전수 검수 (P0-2)
   - 같은 그룹의 5감정은 **같은 사건·사실**, **같은 화자→청자 방향**, 같은 관계 톤을 유지해야
     한다. v1.1.1에서 생긴 지어낸 배경(예: em0002_angry의 "연락도 없이 늦게 오시면")과
     화자 방향 뒤집힘(em0002_playful의 "사장님" 호칭), 의도 이탈을 바로잡는다.
   - email 채널 그룹(em0003·em0004)은 email 인사·맺음말을 갖추도록 정리한다.
3. 방언 밈 남용 정리 (P1-2)
   - `dialect_jeolla` 289건 중 130건(45%)에 붙어 있던 `~잉` 밈 종결을 대부분 자연스러운
     전라도 반말 어미로 정리하고(소수만 의도적 사용 유지), `~당께요` 2건과 한 레코드 안
     밈 종결 2회 중복을 정리한다.
4. provenance는 전부 `synthetic_edited`를 유지한다(`human` 0건 — 사람 검수 없이 절대 올리지 않음).

사용:
    python3 scripts/migrate_v1_2_0.py --check    # 파일을 쓰지 않고 변경 예정 현황만 출력
    python3 scripts/migrate_v1_2_0.py            # 적용 (멱등: 이미 v1.2.0이면 무변경)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_placeholders as placeholder_lib  # noqa: E402
import validate as V  # noqa: E402

MAX_AVOID_REPEAT = 2  # 전역 동일 문자열 최대 반복(테스트 invariant 유지)
MAX_CANDIDATE_TRIES = 80

# v0.9 AI 회귀 키워드 불변식(테스트와 같은 목록)
SHORT_REACTION_REQUIRED_KWS: tuple[str, ...] = (
    "설명드리겠습니다",
    "안내드리겠습니다",
    "문의해 주시기 바랍니다",
    "답변을 드리겠습니다",
)
REFUSAL_REQUIRED_KWS: tuple[str, ...] = (
    "AI로서",
    "설명드리겠습니다",
    "안내드리겠습니다",
    "알려드리겠습니다",
    "프로그래밍 언어",
    "불가능하며",
    "입니다.",
    "바랍니다.",
    "도움이 됩니다",
    "좋습니다",
)

# ---------------------------------------------------------------------------
# P0-2: Track E 전수 검수 — 바꾼 레코드의 text와 짝을 이루는 avoid_examples
# ---------------------------------------------------------------------------
TRACK_E_TEXT_FIX: dict[str, str] = {
    # em0001: "가끔 연락하는 지인" 관계에 맞게 cynical/angry 톤 조정 (지어낸 비난 표현 제거)
    "em0001_cynical": "요즘 연락이 뜸하시네요. 바쁘신 건지, 절 잊으신 건지 모르겠어요.",
    "em0001_angry": "며칠 연락이 없으면 괜찮으신지 물어볼 정도는 해야죠. 저도 조금 섭섭해요.",
    # em0002: 화자=빵집 사장 → 청자=단골님. 지어낸 지각/연락 부재 배경 제거, playful 호칭 반전 수정
    "em0002_angry": "이사 도와주셔서 고맙긴 한데, 그렇게 무리하시면 저는 화가 나요. 다치시면 어떡해요?",
    "em0002_playful": "단골님, 이사 도와주셔서 정말 살았어요! 다음에는 저희 빵집 일손이 필요하시면 제가 도와드릴게요. 공평하게 갚는 거죠?",
    # em0003: email 채널 인사·맺음말 추가 + 지어낸 "네 번", "다음 회의 불가능" 제거
    "em0003_calm": "안녕하십니까. 오늘 오후 다섯 시까지 보고서 초안을 제출해 주십시오. 감사합니다.",
    "em0003_urgent": "안녕하십니까. 시간이 얼마 남지 않았습니다. 지금 바로 보고서를 제출해 주십시오. 부탁드립니다.",
    "em0003_cynical": "안녕하십니까. 마감이 오후 다섯 시라는 안내를 여러 번 드렸습니다. 확인 부탁드립니다.",
    "em0003_angry": "안녕하십니까. 마감을 어기면 안 됩니다. 오늘 오후 다섯 시까지 반드시 제출해 주십시오. 부탁드립니다.",
    "em0003_playful": "안녕하십니까. 오늘 다섯 시 마감인데, 혹시 시계가 느리신 건 아닌지 모르겠습니다. 확인 부탁드립니다.",
    # em0004: email 채널 인사·맺음말 추가 + 지어낸 "업무 범위 밖", "갑작스러운/일정을 지켜" 제거
    "em0004_calm": "안녕하세요, 디자이너님. 이번 일정은 조정이 어려워서 아쉽게도 요청을 거절드려야 할 것 같아요. 양해 부탁드려요.",
    "em0004_urgent": "안녕하세요, 디자이너님. 이미 마감이 겹쳐서 지금은 정말 어렵습니다. 바로 말씀드려요. 양해 부탁드려요.",
    "em0004_cynical": "안녕하세요, 디자이너님. 이미 마감이 겹치는데 수정까지 맡아 달라니 솔직히 부담스러워요. 양해 부탁드려요.",
    "em0004_angry": "안녕하세요, 디자이너님. 이미 마감이 겹치는데 수정 요청까지 받아들일 수는 없습니다. 양해 부탁드려요.",
    "em0004_playful": "안녕하세요, 디자이너님. 이번 수정까지 맡으면 저는 주말에도 컴퓨터 앞에 앉아 있어야 해요. 양해 부탁드려요.",
    # em0005: 지어낸 "오늘 예약 마감", "놀자고 할 때마다 연락 끊으면" 제거
    "em0005_urgent": "야, 지금 당장 대답해 줘. 자리 하나뿐이라 빨리 정해야 돼!",
    "em0005_angry": "주말 캠핑 같이 가자고 했으면 대답은 해야지. 이렇게 말이 없으면 나는 화가 나.",
    "em0005_playful": "도망치면 안 돼! 캠핑 오면 바비큐 담당은 너로 정했어.",
    # em0006: "항상 느리잖아" 반복 이력 제거
    "em0006_cynical": "형 시계는 오늘따라 느리네. 몇 분 늦은 거야?",
    # em0007: "오늘 예약해야 돼", "자꾸만 고집" 제거
    "em0007_urgent": "다른 데 빨리 정하자. 비싼 데 가면 부담돼.",
    "em0007_angry": "회비도 빠듯한데 왜 비싼 데만 고집하는 거야?",
    # em0008: "지난번에도 넘기셨잖아요" 지어낸 과거사 제거, 부탁 내용 명시
    "em0008_urgent": "선배님, 죄송한데 지금 급하게 내일 발표 자료 정리 하나만 부탁드려도 될까요?",
    "em0008_angry": "선배님, 바쁘신 거 알지만 내일 발표라서 정말 급해요. 이번 한 번만은 도와주셔야 해요.",
    "em0008_playful": "선배님, 이번 한 번만 착한 후배 된다고 생각해 주시면 안 될까요?",
    # em0009: "또"·"몇 번을 말해야" 반복 이력, "파티" 지어낸 사실 제거
    "em0009_urgent": "내일 일곱 시 강남역 맞음? 지금 답 필요함.",
    "em0009_cynical": "장소 헷갈리는 거 아님? 내일 일곱 시 강남역 맞음 확인.",
    "em0009_angry": "내일 일곱 시 강남역. 이번엔 틀리지 마.",
    "em0009_playful": "내일 일곱 시 강남역! 알림 설정해 둬 ㅇㅋ.",
    # em0010: "항상 똑같구나" 반복 이력 제거
    "em0010_cynical": "시험 앞두고 떠는 모습은 누구나 비슷하지. 이번에는 다르게 해 보자.",
    # em0011: "몇 번을 말해야" 반복 이력 제거
    "em0011_angry": "지금 안 움직이면 늦어! 당장 줄 서야지.",
    # em0012: "백업도 없이", "시험용으로 보는 태도", "방금 누르셨다면" 지어낸 배경 제거
    "em0012_cynical": "삭제 쿼리를 확인 없이 실행하는 건 위험합니다.",
    "em0012_angry": "운영 데이터를 삭제하는 쿼리입니다. 즉시 작업을 중단해야 합니다.",
    "em0012_playful": "실행 버튼을 누르시면 저도 같이 손 떼겠습니다. 그 쿼리는 운영 테이블을 삭제합니다.",
    # em0013: 비문("아죠?") 수정
    "em0013_cynical": "연락 두절이면 걱정하는 쪽이 더 지치는데, 그건 아시죠?",
    # em0014: "매번 같은 변명" 지어낸 배경 제거
    "em0014_angry": "매번 늦으면 듣는 쪽도 지칩니다. 다음부터는 먼저 출발하겠습니다.",
    # em0015: "안내도 없었던", "같은 지연이 반복" 지어낸 배경 제거
    "em0015_cynical": "오래 기다리셨는데 이렇게 안내가 늦어진 건 저희 쪽 문제입니다. 죄송합니다.",
    "em0015_angry": "연결이 이렇게 늦어진 건 저희 실수입니다. 불편을 드려 정말 죄송합니다.",
    # em0016: "해가 지기 전", "그 먼 길/헛걸음", "길을 묻는 말씀도 없이" 지어낸 배경 제거
    "em0016_urgent": "노인장, 오래 서 계시면 힘드실 테니 제가 곧바로 모셔다 드리겠소.",
    "em0016_cynical": "길을 잃으신 채 혼자 가시겠다는 말씀이오? 제가 안내하겠소.",
    "em0016_angry": "그대로 가시면 길을 잃으십니다. 제가 안내하겠소.",
    # em0017: "다른 안", "이전 순서" 지어낸 비교 대상 제거
    "em0017_cynical": "제안 순서가 유일하게 효율적. 동의 확인",
    "em0017_angry": "오류 위험 확인. 제안 순서만 동의 확인",
    # em0018: "얼른 달려왔지?", "공부 안 하는 줄만 알았더니" 지어낸 배경 제거
    "em0018_urgent": "어서 와서 얼굴 좀 보여 줘. 합격 소식 들으니 얼른 보고 싶구나.",
    "em0018_angry": "시험에 붙었으면 얼른 와서 밥 먹어. 말로만 좋아하지 말고.",
    # em0019: "이번 주 토요일" 지어낸 날짜, "지난번에도 말했잖아" 과거사 제거
    "em0019_calm": "민규야, 나 하나만 부탁해. 깜짝 파티 몰래 준비하는 거야.",
    "em0019_angry": "이번에 소문내면 진짜 서운해할 거야. 아무한테도 말하지.",
    # em0020: "거래처에서 전화 왔어", "보고가 늦으면" 지어낸 배경 제거
    "em0020_urgent": "자네가 처리한 자료, 지금 바로 봤어. 깔끔하게 잘 끝났군.",
    "em0020_angry": "이번 건은 칭찬이야. 하지만 처음 맡은 일이니 다음에 실수하면 나는 용납 안 해.",
}

# 바꾼 text와 짝을 맞추기 위해 avoid_examples를 고친 레코드 (순서 유지, 개수 동일).
TRACK_E_AVOID_FIX: dict[str, list[str]] = {
    "em0001_cynical": ["연락이 뜸한 이유에 대한 해명을 요구합니다.", "근황을 확인하고자 하는 바입니다."],
    "em0001_angry": ["연락 부재에 대해 섭섭함을 표합니다.", "안부 연락은 기본적인 예의라고 생각합니다."],
    "em0002_angry": ["이사 도움에 감사를 표하는 것입니다.", "무리하게 도와주신 점에 대해 걱정을 전달드립니다."],
    "em0003_angry": ["마감을 어길 경우 제출이 지연된다는 점을 경고드립니다.", "기한을 반드시 준수해 주시기 바랍니다."],
    "em0004_urgent": ["일정이 급박하여 거절 의사를 전달드립니다.", "마감이 겹쳐 수락이 어렵습니다."],
    "em0004_cynical": ["일정이 겹친 상태에서 추가 수정은 부담스럽다는 점을 말씀드립니다.", "현재 일정상 추가 수정을 맡기 어렵다는 점을 안내드립니다."],
    "em0004_angry": ["마감이 겹친 상태의 추가 요청은 수용할 수 없습니다.", "이번 수정 요청은 받아들일 수 없다는 점을 전달드립니다."],
    "em0005_urgent": ["자리 확보를 위해 즉시 회신을 요청합니다.", "참석 여부를 빠르게 확정해 주시기 바랍니다."],
    "em0005_angry": ["답변이 없는 태도에 대해 문제를 제기합니다.", "참석 여부에 대한 의사를 즉시 밝혀 주시기 바랍니다."],
    "em0007_urgent": ["신속히 장소를 확정해야 합니다.", "가격이 저렴한 곳으로 빠르게 결정해 주시기 바랍니다."],
    "em0008_angry": ["급한 사정으로 다시 부탁드린다는 점을 말씀드립니다.", "이번 부탁은 예외적으로 수락해 주시기 바랍니다."],
    "em0008_playful": ["착한 후배가 되기 위한 부탁을 드립니다.", "이번 한 번만 도움을 주시면 감사하겠습니다."],
    "em0009_cynical": ["장소를 혼동하지 않았는지 재확인을 요청합니다.", "정확한 장소인지 다시 확인해 주시기 바랍니다."],
    "em0009_angry": ["일정을 다시 한번 정확히 확인해 주시기 바랍니다.", "약속 시간과 장소를 틀리지 않도록 주의해 주시기 바랍니다."],
    "em0009_playful": ["내일 일정을 알림으로 설정해 두라는 점을 안내드립니다.", "약속 시간과 장소를 다시 확인해 주시기 바랍니다."],
    "em0010_cynical": ["시험 전 불안 증상이 나타나고 있습니다.", "이번에는 다른 접근 방식이 필요합니다."],
    "em0011_angry": ["아직 이동하지 않은 태도에 유감을 표합니다.", "즉시 줄을 서 주시기 바랍니다."],
    "em0012_cynical": ["확인 없는 삭제 쿼리 실행은 위험합니다.", "실행 전 확인 절차를 먼저 거쳐야 합니다."],
    "em0012_angry": ["운영 데이터를 삭제하는 쿼리임을 경고드립니다.", "즉시 작업을 중단하시기 바랍니다."],
    "em0012_playful": ["실행 시 함께 작업을 중단하겠다는 점을 안내드립니다.", "운영 테이블 삭제 위험을 안내드리겠습니다."],
    "em0013_cynical": ["연락 두절은 걱정하는 사람을 지치게 만듭니다.", "걱정하는 쪽의 마음도 고려해 주시기 바랍니다."],
    "em0014_angry": ["반복되는 지각은 더 이상 듣지 않겠습니다.", "향후에는 예정대로 먼저 출발하겠습니다."],
    "em0015_cynical": ["안내 지연에 대한 책임을 인정합니다.", "저희 측의 안내 지연을 사과드립니다."],
    "em0015_angry": ["상담 연결이 지연된 점에 대해 사과드립니다.", "불편을 드려 깊이 사과드립니다."],
    "em0016_urgent": ["오래 서 계시면 힘드시니 서둘러야 합니다.", "즉시 목적지로 안내해 드리겠습니다."],
    "em0016_cynical": ["길을 잃으신 채 혼자 가시는 것은 무리입니다.", "동행하지 않으시면 위험할 수 있습니다."],
    "em0016_angry": ["그대로 가시면 길을 잃을 수 있다는 점을 말씀드립니다.", "도움이 필요하시면 말씀해 주셔야 합니다."],
    "em0017_cynical": ["제안 순서가 유일하게 효율적이라는 판단을 보고드립니다.", "해당 순서에 한하여 동의합니다."],
    "em0017_angry": ["오류 위험이 확인되었음을 보고드립니다.", "현 제안에 대해서만 동의합니다."],
    "em0018_urgent": ["합격 소식을 들으니 얼른 보고 싶다는 마음을 전합니다.", "얼른 와서 얼굴을 보여 주시기 바랍니다."],
    "em0018_angry": ["얼른 와서 밥을 먹으라는 점을 전달드립니다.", "말로만 좋아하지 말고 얼른 오라고 말씀드립니다."],
    "em0019_calm": ["깜짝 파티 준비를 비밀로 유지해 주시기 바랍니다.", "비밀 유지를 위한 협조를 요청드립니다."],
    "em0019_angry": ["소문을 낼 경우 문제를 제기합니다.", "비밀을 지키지 않을 경우 서운할 수 있다는 점을 전달합니다."],
    "em0020_urgent": ["처리한 자료를 즉시 확인했음을 안내드립니다.", "처리한 자료가 깔끔하게 마무리되었습니다."],
    "em0020_angry": ["향후 실수에 대해서는 용납하기 어렵다는 점을 전달드립니다.", "처음 맡은 업무라도 다음부터는 신중해야 합니다."],
}

# ---------------------------------------------------------------------------
# P1-2: 방언 밈 남용 정리 — dialect_jeolla "~잉" 130건 중 소수만 남기고 정리
# ---------------------------------------------------------------------------
DIALECT_MEME_KEEP_IDS: frozenset[str] = frozenset(
    {
        "g0299_dialect_jeolla",
        "g0515_dialect_jeolla",
        "g1935_dialect_jeolla",
        "g2799_dialect_jeolla",
        "g3735_dialect_jeolla",
        "p0025_dialect_jeolla",
        "p0040_dialect_jeolla",
        "g3231_dialect_jeolla",
        "g0731_dialect_jeolla",
        "g4447_dialect_jeolla",
    }
)
_ING_ENDING_RE = re.compile(r'잉(?=[\s.!?…~ㅋㅎ,)\]"\'”’]|$)')

# "~잉"을 떼어내면 전라도 말투 표지가 사라지는 레코드는 자연스러운 전라도 어미로 다시 채운다.
DIALECT_TEXT_FIX: dict[str, str] = {
    "p0028_dialect_jeolla": "회의를 삼십 분만 늦춰도 되겠어? 미안허여.",
    "p0031_dialect_jeolla": "미안허여. 오늘은 사정이 있어 못 가겠어.",
    "p0033_dialect_jeolla": "늦어서 미안허여. 차가 막혔어.",
    "p0051_dialect_jeolla": "아따, 이번 주 토요일에 생일 파티 하는디 꼭 와.",
    "p0052_dialect_jeolla": "이번 달 회비 시방 내 줘야 해. 다음 주까지 부탁한다.",
    "p0054_dialect_jeolla": "조금만 깎아 주면 바로 살게. 값이 많이 세다.",
    "p0064_dialect_jeolla": "괜찮어여. 천천히 오고. 기다리고 있을게.",
    "p0067_dialect_jeolla": "강아지 돌보는 거? 내가 잘할 수 있어. 걱정하지 말라우.",
    "p0070_dialect_jeolla": "미안허여. 오늘은 일이 많아서 못 도와주겠어.",
    "p0071_dialect_jeolla": "미안허여. 오늘은 차가 없어서 못 태워 줄 것 같어.",
    "p0072_dialect_jeolla": "미안허여. 오늘은 약속이 있어서 못 봐 줄 것 같어.",
    "p0073_dialect_jeolla": "미안허여. 주말에는 약속이 있어서 못 도와줄 것 같어.",
    "p0074_dialect_jeolla": "미안허여. 그날 약속이 있어서 진행은 못 맡겠어.",
    "p0075_dialect_jeolla": "미안허여. 일하느라 답장이 늦었어.",
    "p0076_dialect_jeolla": "괜찮어여. 어서 와라. 아직 다 안 왔어.",
    "p0080_dialect_jeolla": "고생 많이 했어. 밥 한 끼 사 줄게.",
    "p0084_dialect_jeolla": "커피 고맙다, 그려. 내가 다음에는 맛있는 거 사 줄게.",
    "p0089_dialect_jeolla": "첫 출근이라니 기특하네. 잘할 수 있어. 힘내라우.",
    "p0094_dialect_jeolla": "장 보러 가자. 시장에 맛있는 거 많이 있어.",
    "p0117_dialect_jeolla": "보고서를 내일까지 내야 해? 밤새지 말고 빨리 해라우.",
    "p0119_dialect_jeolla": "회의록 보냈어? 확인했으면 말해 줘라우.",
    "p0120_dialect_jeolla": "외식이라니 좋겠구만. 오메, 맛집으로 가자.",
    "p0122_dialect_jeolla": "여행이라니 좋겠구만. 오메, 부모님 모시고 꼭 다녀와라.",
    "p0123_dialect_jeolla": "미안허여. 오늘은 내가 일이 있어서 못 봐 줄 것 같어.",
    "p0125_dialect_jeolla": "소풍이라니 좋겠구만. 오메, 다들 도시락 싸 오라.",
}
_DANGKKE_YO_RE = re.compile(r"왔당께요")


def _has_batchim(word: str) -> bool:
    if not word:
        return False
    code = ord(word[-1]) - 0xAC00
    return 0 <= code < 11172 and code % 28 != 0


def _eul(word: str) -> str:
    return "을" if _has_batchim(word) else "를"


def _gwa(word: str) -> str:
    return "과" if _has_batchim(word) else "와"


def _ro(word: str) -> str:
    return "으로" if _has_batchim(word) else "로"


# ---------------------------------------------------------------------------
# P1-1: 미묘한 번역투(하드 네거티브) 생성기
# ---------------------------------------------------------------------------
# ~할 수 있다 → ~하는 것이 가능하다
_CAPABILITY_ENDING = {
    "어요": "해요",
    "습니다": "합니다",
    "습니까": "합니까",
    "다": "하다",
    "어": "해",
    "나": "한가",
    "나요": "한가요",
    "니": "하니",
    "을까요": "할까요",
    "을까": "할까",
    "으세요": "하세요",
    "으신가요": "하신가요",
    "으십니까": "하십니까",
    "죠": "하죠",
    "지": "하지",
    "는지": "한지",
    "는가": "한가",
    "음": "함",
}
_CAPABILITY_RE = re.compile(
    r"([가-힣]{1,5})\s*수\s*있(" + "|".join(sorted(_CAPABILITY_ENDING, key=len, reverse=True)) + r")"
)
_DOEEOYJYEOT_RE = re.compile(r"([가-힣]+)(?:됐|되었)(어요|습니다|다|어|어서|고|으면|으니|습니까)")
_BY_PHRASE_RE = re.compile(r"([가-힣]+?)(?:으로 인해|로 인해|때문에)")
_PLURAL_NOUNS: tuple[str, ...] = (
    "사람", "문제", "질문", "말씀", "생각", "물건", "친구", "동료", "손님", "고객",
    "자료", "서류", "파일", "메시지", "옷", "음식", "선물", "이야기", "소식", "계획", "요청", "의견",
)
_PLURAL_RE = re.compile(
    r"(?<![가-힣])(" + "|".join(_PLURAL_NOUNS) + r")(?!들)"
    r"(?=은|는|이|가|을|를|과|와|도|만|에|에서|에게|로|으로|부터|까지|처럼|\s|$|[,.!?…])"
)
_PROGRESS_NOUNS: tuple[str, ...] = (
    "예약", "취소", "변경", "확인", "요청", "문의", "신청", "주문", "결제", "환불",
    "교환", "반품", "배송", "수정", "검토", "보고", "연락", "안내", "제안", "초대",
    "약속", "준비", "정리", "예매", "접수", "해지", "등록", "사용", "이용", "작업",
    "점검", "교체", "수리", "세탁", "추천", "답변", "설명", "전달", "공유", "알림",
    "조율", "협의", "상담",
)
_PROGRESS_RE = re.compile(
    r"(?<![가-힣])(" + "|".join(_PROGRESS_NOUNS) + r")(?:을|를)?\s*(하|해|했|할|합)([가-힣]*)"
)
_DAEHAE_RE = re.compile(r"에 대해(?:서)?")
_THROUGH_RE = re.compile(r"(을|를) 통해")
_DANGSIN_RE = re.compile(r"(?<![가-힣])(너의|네가|니가|너를|너에게|너도|너는|너)(?![가-힣])")
_DANGSIN_MAP = {
    "너의": "당신의",
    "네가": "당신이",
    "니가": "당신이",
    "너를": "당신을",
    "너에게": "당신에게",
    "너도": "당신도",
    "너는": "당신은",
    "너": "당신",
}
_BAD_PREFIX_STARTS = (
    "안녕", "어서", "반가", "오랜만", "아이고", "아이쿠", "어,", "아,", "네,", "네.", "예,", "예.",
    "음,", "음.", "오,", "와,", "와 ", "헐", "야,", "야 ", "어이", "여보", "형,", "형 ", "누나",
    "오빠", "선배", "사장", "팀장", "고객", "손님", "여기", "저기", "잠깐", "혹시", "뭐", "왜",
    "어디", "언제", "누가", "몇", "좋은", "고마", "고맙", "미안", "죄송", "감사", "실례",
    "부탁", "그냥", "진짜", "완전", "정말", "아주", "좀", "잘", "다 ", "같이", "우리", "다들",
    "아따", "오메", "어이구", "와우", "헉", "앗", "아하", "오호",
    "제가", "내가", "저는", "저희", "우리", "그건", "그게", "이건", "이게", "저건", "저게",
    "무슨", "어느", "어떻게", "어떤", "이런", "그런", "저런", "뭐라고", "잠시", "그렇게",
)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _prefix_pronoun(rec: dict[str, Any]) -> str:
    style = rec.get("style") if isinstance(rec.get("style"), str) else ""
    if style in {
        "casual_friend", "casual_playful", "casual_blunt", "casual_shy", "chat_short",
        "teen_casual", "elder_grandma", "elder_grandpa", "senior_warm", "senior_blunt",
        "boss_oldschool", "witty_deadpan", "office_meme",
    }:
        return "나는"
    return "저는"


# "~할 수 있다" → "~하는 것이 가능하다"로 바꾸면 의미가 어색해지는 관형형·형용사 표현.
_CAPABILITY_SKIP = frozenset(
    {"그럴", "이럴", "저럴", "어떨", "어려울", "촉박할", "나쁠", "함정일", "아쉴", "쉴", "놀랄", "가능할"}
)


def _transform_capability(gold: str) -> str | None:
    def repl(m: re.Match[str]) -> str:
        verb = m.group(1)
        ending = m.group(2)
        if verb in _CAPABILITY_SKIP:
            return m.group(0)
        if verb.endswith("을"):
            base = verb[:-1] + "는"
        else:
            code = ord(verb[-1]) - 0xAC00
            if not (0 <= code < 11172) or code % 28 != 8:  # ㄹ 받침이 아니면 변환 불가
                return m.group(0)
            # ㄹ 받침만 떼고 '는'을 붙인다: 옮길→옮기는, 알→아는, 줄→주는
            base = verb[:-1] + chr(ord(verb[-1]) - 8) + "는"
        return f"{base} 것이 가능{_CAPABILITY_ENDING[ending]}"

    out = _CAPABILITY_RE.sub(repl, gold)
    return out if out != gold else None


def _transform_doeeojyeotda(gold: str) -> str | None:
    out = _DOEEOYJYEOT_RE.sub(lambda m: f"{m.group(1)}되어졌{m.group(2)}", gold)
    return out if out != gold else None


def _transform_by_phrase(gold: str) -> str | None:
    out = _BY_PHRASE_RE.sub(lambda m: f"{m.group(1)}에 의해", gold)
    return out if out != gold else None


def _transform_plural(gold: str) -> str | None:
    out = _PLURAL_RE.sub(lambda m: f"{m.group(1)}들", gold)
    return out if out != gold else None


def _transform_progress(gold: str) -> str | None:
    def repl(m: re.Match[str]) -> str:
        noun, head, rest = m.group(1), m.group(2), m.group(3)
        return f"{noun}{_eul(noun)} 진행{head}{rest}"

    out = _PROGRESS_RE.sub(repl, gold)
    return out if out != gold else None


def _transform_dangsin(gold: str) -> str | None:
    out = _DANGSIN_RE.sub(lambda m: _DANGSIN_MAP[m.group(1)], gold)
    return out if out != gold else None


def _transform_stiff(gold: str) -> str | None:
    out = _DAEHAE_RE.sub("에 관한", gold)
    out = _THROUGH_RE.sub(lambda m: f"{m.group(1)} 통하여", out)
    return out if out != gold else None


# 인사·감탄·호칭으로 시작하는 발화 앞부분(lead)을 떼어내 뒤 문장에 번역투 변형을 적용한다.
_LEAD_TOKEN_RE = re.compile(
    r"^(?:"
    r"안녕하세요|안녕하십니까|안녕하시우|안녕하십서|어서 오세요|어서 오십시오|어서 오이소|어서 오쇼|어서 와|"
    r"반갑습니다|반갑시우|반가워요|오랜만이에요|오랜만이야|오랜만입니다|오랜만이네요|"
    r"아이고|아이쿠|어이구|오메|아따|어이|헐|와우|여보|저기|잠깐|잠시만요|수고하셨|수고 많|고생 많|"
    r"미안하지만|미안해요|죄송하지만|죄송합니다|감사합니다|감사해요|"
    r"팀장님|부장님|대표님|담당자님|선생님|고객님|사장님|선배님|원장님|사모님|형님|형|누나|오빠|선배|사장|"
    r"[가-힣]{2,4}(?:야|님|씨)|"
    r"어|아|네|예|음|오|와"
    r")(?:\s*[,،.!?…~ㅋㅎ]+\s*|\s+)"
)


def _split_lead(gold: str) -> tuple[str, str]:
    """인사·감탄·호칭으로 시작하면 (lead, 나머지)로 나눈다. 아니면 ('', gold)."""
    m = _LEAD_TOKEN_RE.match(gold)
    if m and m.end() < len(gold) and len(gold) - m.end() >= 4:
        return gold[: m.end()], gold[m.end() :]
    return "", gold


def _gold_candidates(rec: dict[str, Any], gold: str) -> list[str]:
    """실제 발화(gold)를 미묘한 번역투로 변형한 하드 네거티브 후보들."""
    if not gold:
        return []
    gold = gold.strip()
    if len(gold) < 6 or "{" in gold or "<" in gold:
        return []
    lead, body = _split_lead(gold)
    candidates: list[str] = []
    for source in (body, gold) if body != gold else (gold,):
        for fn in (
            _transform_capability,
            _transform_doeeojyeotda,
            _transform_by_phrase,
            _transform_plural,
            _transform_progress,
            _transform_dangsin,
            _transform_stiff,
        ):
            try:
                out = fn(source)
            except Exception:  # pragma: no cover - defensive
                out = None
            if out and out != source:
                cand = _clean(lead + out) if source == body else _clean(out)
                if cand != gold:
                    candidates.append(cand)

    category = rec.get("category") if isinstance(rec.get("category"), str) else ""
    pron = _prefix_pronoun(rec)
    if category and body and not body.startswith(_BAD_PREFIX_STARTS):
        candidates.append(_clean(f"{lead}{pron} {body}"))
        candidates.append(_clean(f"{lead}{category}에 대해 말씀드리면, {body}"))
        candidates.append(_clean(f"{lead}{category}에 관한 말씀을 드리면, {body}"))
        candidates.append(_clean(f"{lead}{category}{_eul(category)} 통해 말씀드리면, {body}"))
        candidates.append(_clean(f"{lead}{category}에 대한 이야기를 통해 말씀드리면, {body}"))
        candidates.append(_clean(f"{lead}이 메시지를 통해 말씀드리면, {body}"))
        candidates.append(_clean(f"{lead}이 연락을 통해 전달드리면, {body}"))
        candidates.append(_clean(f"{lead}당신의 {category}에 대해 말씀드리면, {body}"))
        # '당신은/당신이' 주어 삽입(번역투의 전형)
        subject = "당신은" if _prefix_pronoun(rec) == "저는" else "너는"
        candidates.append(_clean(f"{lead}{subject} {body}"))
    # 조금의 변형을 더한 파생(주어 + 변형)으로 다양성 확보
    derived: list[str] = []
    for cand in list(candidates)[:8]:
        if len(cand) >= 60 or cand.startswith(_BAD_PREFIX_STARTS):
            continue
        if cand.startswith((pron, "저는", "나는", "제가", "내가", "당신", "너는", "이 메시지", "이 연락")):
            continue
        derived.append(_clean(f"{pron} {cand}"))
    candidates.extend(derived)
    return [c for c in candidates if c != gold]


# v0.9 키워드 불변식용 꼬리말(하드 네거티브에 AI 회귀 키워드를 붙여 둔다)
_KEYWORD_SUFFIXES: dict[str, tuple[str, ...]] = {
    "short_reactions": (
        "추가 문의 사항은 문의해 주시기 바랍니다.",
        "이 부분은 안내드리겠습니다.",
        "자세한 내용은 안내드리겠습니다.",
    ),
    "refusal": (
        "추가 문의 사항은 문의해 주시기 바랍니다.",
        "이 부분은 안내드리겠습니다.",
        "자세한 내용은 알려드리겠습니다.",
    ),
}

# metadata 기반 fallback 번역투 문장 프레임 (초단문·발화 변형 불가 레코드용).
# `{P}`=주어(저는/나는), `{C}`=category, `{CE}`=category+을/를, `{CG}`=category+과/와, `{CR}`=category+로/으로
_FALLBACK_FRAMES: tuple[str, ...] = (
    "{P} {C}에 대해 확인하는 것이 가능합니다.",
    "{P} {C}에 관한 안내를 진행하고자 합니다.",
    "{C}에 대한 말씀을 통해 전달드리는 것이 가능합니다.",
    "{P} {CG} 관련된 내용들을 정리하는 것이 가능합니다.",
    "당신의 {C} 요청에 대해 답변드리는 것이 가능합니다.",
    "{P} {C}에 대해 말씀드리기 위해 연락을 진행하였습니다.",
    "{C}에 관한 내용을 통해 확인하는 것이 가능합니다.",
    "{P} 지금의 {C} 상황에 의해 연락드리게 되어졌습니다.",
    "{C}에 대한 요청이 접수되어졌습니다.",
    "{P} {C} 건에 관해 검토를 진행하는 것이 가능합니다.",
    "{C}에 관한 말씀들이 필요하다고 판단되어집니다.",
    "{P} {C}에 대해 안내드리는 것이 가능합니다.",
    "{CR} 인해 확인이 필요하게 되어졌습니다.",
    "{P} {C} 관련 질문들에 대해 답변하는 것이 가능합니다.",
    "당신의 {C}에 관한 요청을 확인하는 것이 가능합니다.",
    "{C}에 대한 처리들을 진행하는 것이 가능합니다.",
    "{P} {C}에 관련된 말씀을 전달드리고자 합니다.",
    "{C}에 관한 문제들을 확인하는 것이 가능합니다.",
    "{P} {C} 요청에 대해 안내드리기 위해 연락을 드립니다.",
    "{C}에 대한 상담을 진행하는 것이 가능합니다.",
    "당신의 {C} 건을 통해 확인하는 것이 가능합니다.",
    "{P} {C}에 대해 회신드리는 것이 가능합니다.",
    "{C}에 관한 내용을 정리하여 전달드리고자 합니다.",
    "{P} {CG} 관련된 사항들을 확인하는 것이 가능합니다.",
    "{C}에 대한 절차를 안내드리는 것이 가능합니다.",
    "{P} {C}에 관한 답변을 드리는 것이 가능합니다.",
    "{C}에 대한 요청들을 검토하는 것이 가능합니다.",
    "{P} {C}에 대해 문의드리기 위해 연락드렸습니다.",
    "{C}에 관한 말씀을 전달드리는 것이 가능합니다.",
    "당신의 {C}에 대해 확인하는 것이 가능합니다.",
    "{P} {C} 건에 대한 안내를 진행하고자 합니다.",
    "{CG} 관련된 요청이 접수되어졌습니다.",
    "{P} {C}에 대해 말씀드리는 것이 가능합니다.",
    "{C}에 관한 확인을 진행하는 것이 가능합니다.",
    "당신의 {C} 요청에 관한 처리를 진행하고자 합니다.",
    "{P} {C}에 관련된 문의를 받아 확인하는 것이 가능합니다.",
    "{C}에 대한 말씀들을 전달드리는 것이 가능합니다.",
    "{P} {C} 상황에 대해 안내드리는 것이 가능합니다.",
    "{C}에 관한 질문을 확인하는 것이 가능합니다.",
    "{P} {C}에 대해 응답드리는 것이 가능합니다.",
    "당신의 {C}에 관한 말씀을 통해 전달드리는 것이 가능합니다.",
    "{C}에 대한 요청을 확인하여 안내드리는 것이 가능합니다.",
    "{P} {C} 관련 말씀을 드리는 것이 가능합니다.",
    "{C}에 관한 안내가 필요하게 되어졌습니다.",
    "{C}에 대한 문의들을 확인하는 것이 가능합니다.",
    "{P} {C} 요청에 관한 답변을 드리는 것이 가능합니다.",
    "{C}에 대해 안내를 진행하는 것이 가능합니다.",
    "{P} {C}에 대한 확인을 진행하는 것이 가능합니다.",
    "{C}에 관한 요청들을 확인하는 것이 가능합니다.",
)

# v0.9 불변식을 지키기 위한 키워드 포함 프레임
_KEYWORD_FALLBACK_FRAMES: dict[str, tuple[str, ...]] = {
    "short_reactions": (
        "{P} {C}에 대해 안내드리겠습니다.",
        "{P} {C}에 관해 설명드리겠습니다.",
        "{C}에 대한 추가 문의 사항은 문의해 주시기 바랍니다.",
        "{P} {C}에 대한 답변을 드리겠습니다.",
        "{C}에 대해 안내드리겠습니다. 추가 문의 사항은 문의해 주시기 바랍니다.",
        "{P} {C} 관련 내용을 설명드리겠습니다.",
        "{C}에 관한 안내를 진행해 드리겠습니다. 추가 문의 사항은 문의해 주시기 바랍니다.",
        "{C} 건에 대해 답변을 드리겠습니다.",
    ),
    "refusal": (
        "{P} {C}에 대해 안내드리겠습니다.",
        "{P} {C}에 관해 설명드리겠습니다.",
        "{C}에 대한 안내가 가능합니다. 추가 문의 사항은 문의해 주시기 바랍니다.",
        "{P} {C}에 대한 답변을 드리겠습니다. 추가 문의는 접수 가능합니다.",
        "{C}에 대해 알려드리겠습니다.",
        "{P} {C} 관련 안내를 드리겠습니다. 이 부분은 안내가 가능합니다.",
        "{C}에 관한 답변을 드리겠습니다. 궁금하신 사항은 문의해 주시기 바랍니다.",
        "{C} 건은 설명드리기 어렵지만 안내는 가능합니다.",
    ),
}


def _render_frame(frame: str, rec: dict[str, Any]) -> str:
    cat = rec.get("category") if isinstance(rec.get("category"), str) else ""
    cat = cat.strip() or "문의"
    return _clean(
        frame.format(
            P=_prefix_pronoun(rec),
            C=cat,
            CE=cat + _eul(cat),
            CG=cat + _gwa(cat),
            CR=cat + _ro(cat),
        )
    )


def _short_gold(rec: dict[str, Any]) -> str:
    """레코드의 대표 발화(변형 원본)를 고른다."""
    if isinstance(rec.get("turns"), list):
        turns = rec["turns"]
        b_texts = [
            t["text"]
            for t in turns
            if isinstance(t, dict) and t.get("speaker") == "B" and isinstance(t.get("text"), str)
        ]
        pool = b_texts or [t["text"] for t in turns if isinstance(t, dict) and isinstance(t.get("text"), str)]
        return max(pool, key=len) if pool else ""
    if isinstance(rec.get("response"), str):
        return rec["response"]
    style = rec.get("style") if isinstance(rec.get("style"), str) else ""
    if style.startswith("dialect") and isinstance(rec.get("base_text"), str) and rec["base_text"]:
        return rec["base_text"]
    if isinstance(rec.get("text"), str) and rec["text"]:
        return rec["text"]
    if isinstance(rec.get("base_text"), str):
        return rec["base_text"]
    return ""


def _candidate_pool(rec: dict[str, Any], keyword_kind: str | None) -> list[list[str]]:
    """우선순위 tier 목록을 돌려준다.

    1) 실제 발화를 번역투로 변형한 하드 네거티브(v0.9 키워드가 필요한 레코드는 키워드를
       붙인 변형이 먼저, 그다음 키워드 프레임, 그다음 일반 변형)
    2) metadata 기반 fallback 프레임.
    앞 tier가 모두 조건을 못 맞출 때만 다음 tier로 내려간다.
    """
    gold = _short_gold(rec)
    gold_pool = _gold_candidates(rec, gold)
    fallback_pool = [_render_frame(f, rec) for f in _FALLBACK_FRAMES]
    tiers: list[list[str]] = []
    if keyword_kind:
        frames = list(_KEYWORD_FALLBACK_FRAMES[keyword_kind])
        keyword_pool = [_render_frame(f, rec) for f in frames]
        suffixes = list(dict.fromkeys(_KEYWORD_SUFFIXES[keyword_kind]))
        kw_gold = [_clean(f"{cand} {suffix}") for cand in gold_pool for suffix in suffixes]
        tiers.extend([kw_gold, keyword_pool, gold_pool])
    else:
        tiers.append(gold_pool)
    tiers.append(fallback_pool)
    return [t for t in tiers if t]


def _candidate_ok(
    cand: str,
    rec: dict[str, Any],
    *,
    existing: set[str],
    global_counts: Counter[str],
    file_skeleton_counts: Counter[str],
) -> bool:
    if not isinstance(cand, str) or len(cand.strip()) < 4:
        return False
    cand = _clean(cand)
    if cand in existing:
        return False
    if global_counts.get(cand, 0) >= MAX_AVOID_REPEAT:
        return False
    if "“" in cand or "”" in cand or '"' in cand or "‘" in cand or "’" in cand or "'" in cand:
        return False
    if V.find_avoid_stage2_boilerplate(cand):
        return False
    if V.find_meta_wrapper(cand):
        return False
    if placeholder_lib.find_literal_josa_errors(cand):
        return False
    if V.AVOID_EXAMPLE_BOILERPLATE_RE.search(cand):
        return False
    if isinstance(rec.get("text"), str) and _clean(cand) == _clean(rec["text"]):
        return False
    skeleton = V.normalize_avoid_skeleton(cand, rec)
    if file_skeleton_counts.get(skeleton, 0) >= V.AVOID_SKELETON_MAX_PER_FILE:
        return False
    return True


def _pick_candidate(
    rec: dict[str, Any],
    *,
    used_candidates: list[str],
    keyword_kind: str | None,
    global_counts: Counter[str],
    file_skeleton_counts: Counter[str],
) -> str:
    """조건을 만족하는 첫 후보를 고른다. 변형 개수에 따라 start offset을 달리해 다양성을 확보한다."""
    tiers = _candidate_pool(rec, keyword_kind)
    if not tiers:
        raise SystemExit(f"no candidate pool for {rec.get('id')}")
    rid = str(rec.get("id", ""))
    existing = set(used_candidates)

    def _rotated(items: list[str]) -> list[str]:
        offset = int(hashlib.sha256(rid.encode("utf-8")).hexdigest()[:8], 16) % len(items)
        return items[offset:] + items[:offset]

    for tier in tiers:
        for cand in _rotated(tier):
            cand = _clean(cand)
            if _candidate_ok(
                cand,
                rec,
                existing=existing,
                global_counts=global_counts,
                file_skeleton_counts=file_skeleton_counts,
            ):
                used_candidates.append(cand)
                return cand
    raise SystemExit(f"could not find valid avoid_example candidate for {rid}")


# ---------------------------------------------------------------------------
# 파일 입출력
# ---------------------------------------------------------------------------


def iter_data_files(data_dir: Path) -> list[Path]:
    return [p for p in sorted(data_dir.rglob("*.jsonl")) if "sheets" not in p.parts]


def load_records(path: Path) -> list[dict[str, Any]]:
    recs = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        rec = json.loads(raw)
        if not isinstance(rec, dict):
            raise SystemExit(f"{path}:{line_no}: record must be a JSON object")
        recs.append(rec)
    return recs


def dump_records(recs: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs) + "\n"


def _apply_dialect_cleanup(rec: dict[str, Any]) -> int:
    """방언 밈(~잉·왔당께요) 남용을 레코드 단위로 정리한다. 바꾼 필드 수를 돌려준다."""
    changed = 0
    rid = rec.get("id")
    keep_ing = rid in DIALECT_MEME_KEEP_IDS

    def fix_text(text: str, style: str | None) -> str:
        out = text
        if style == "dialect_jeolla":
            if not keep_ing:
                out = _ING_ENDING_RE.sub("", out)
            out = _DANGKKE_YO_RE.sub("왔어요", out)
        return out

    if isinstance(rec.get("text"), str) and rec.get("style") == "dialect_jeolla":
        new_text = fix_text(rec["text"], rec.get("style"))
        if rid in DIALECT_TEXT_FIX:
            new_text = DIALECT_TEXT_FIX[rid]
        if new_text != rec["text"]:
            rec["text"] = new_text
            changed += 1
    if isinstance(rec.get("turns"), list):
        for turn in rec["turns"]:
            if not isinstance(turn, dict) or not isinstance(turn.get("text"), str):
                continue
            style = turn.get("style") if isinstance(turn.get("style"), str) else rec.get("style")
            new_text = fix_text(turn["text"], style)
            if new_text != turn["text"]:
                turn["text"] = new_text
                changed += 1
    # 한 레코드에 밈 종결이 2회 이상 남으면 뒤쪽 것을 정리
    if keep_ing:
        hits = V.find_dialect_meme_hits(rec)
        if len(hits) > V.DIALECT_MEME_MAX_PER_RECORD:
            fields = [(kind, idx) for kind, idx in _iter_text_locations(rec)]
            for kind, idx in reversed(fields):
                if len(V.find_dialect_meme_hits(rec)) <= V.DIALECT_MEME_MAX_PER_RECORD:
                    break
                if kind == "turn":
                    text = rec["turns"][idx]["text"]
                    new_text = _ING_ENDING_RE.sub("", text)
                    if new_text != text:
                        rec["turns"][idx]["text"] = new_text
                        changed += 1
                else:
                    text = rec[kind]
                    new_text = _ING_ENDING_RE.sub("", text)
                    if new_text != text:
                        rec[kind] = new_text
                        changed += 1
    return changed


def _iter_text_locations(rec: dict[str, Any]) -> list[tuple[str, int | None]]:
    locs: list[tuple[str, int | None]] = []
    if isinstance(rec.get("text"), str):
        locs.append(("text", None))
    if isinstance(rec.get("turns"), list):
        for i, turn in enumerate(rec["turns"]):
            if isinstance(turn, dict) and isinstance(turn.get("text"), str):
                locs.append(("turn", i))
    return locs


def migrate(data_dir: Path = DATA_DIR, apply: bool = True) -> dict[str, Any]:
    files = iter_data_files(data_dir)
    loaded: list[tuple[Path, str, list[dict[str, Any]]]] = []
    for path in files:
        track = V.track_for_path(path, data_dir)
        loaded.append((path, track, load_records(path)))

    report: dict[str, Any] = {
        "files": len(files),
        "track_e_changed": [],
        "dialect_changed": {},
        "avoid": {},
    }

    # 1) Track E 전수 검수 반영
    for _path, track, recs in loaded:
        if track != "emotion_matrix":
            continue
        for rec in recs:
            rid = str(rec.get("id"))
            if rid in TRACK_E_TEXT_FIX and rec.get("text") != TRACK_E_TEXT_FIX[rid]:
                report["track_e_changed"].append(
                    {"id": rid, "before": rec.get("text"), "after": TRACK_E_TEXT_FIX[rid]}
                )
                rec["text"] = TRACK_E_TEXT_FIX[rid]
            if rid in TRACK_E_AVOID_FIX:
                fixed = list(TRACK_E_AVOID_FIX[rid])
                if rec.get("avoid_examples") != fixed:
                    rec["avoid_examples"] = fixed

    # 2) 방언 밈 정리
    for path, _track, recs in loaded:
        n = 0
        for rec in recs:
            n += _apply_dialect_cleanup(rec)
        if n:
            report["dialect_changed"][path.name] = n

    # 3) avoid_examples 골격 반복 · 상투어 교체
    #    먼저 "보존되는" 항목을 전역 카운터에 넣는다.
    flagged_indices: dict[int, list[int]] = {}
    file_skeleton_counts: dict[str, Counter[str]] = {}
    global_counts: Counter[str] = Counter()
    before_problems: dict[str, Counter[str]] = {}
    for f_idx, (path, _track, recs) in enumerate(loaded):
        skel_counts: Counter[str] = Counter()
        for rec in recs:
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str):
                    skel_counts[V.normalize_avoid_skeleton(ex, rec)] += 1
        flagged: list[int] = []
        before_skeletons = 0
        before_boilerplate = 0
        for rec in recs:
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            for idx, ex in enumerate(av):
                if not isinstance(ex, str):
                    continue
                is_skel = skel_counts[V.normalize_avoid_skeleton(ex, rec)] > V.AVOID_SKELETON_MAX_PER_FILE
                is_boiler = V.find_avoid_stage2_boilerplate(ex) is not None
                if is_skel or is_boiler:
                    flagged.append(idx)
                    before_skeletons += 1 if is_skel else 0
                    before_boilerplate += 1 if is_boiler else 0
        flagged_indices[f_idx] = flagged
        file_skeleton_counts[path.name] = skel_counts
        before_problems[path.name] = Counter(
            {"entries": len(flagged), "skeleton_hits": before_skeletons, "boilerplate": before_boilerplate}
        )

    # 보존 항목으로 전역 카운터 초기화
    for f_idx, (path, _track, recs) in enumerate(loaded):
        flagged = set(flagged_indices[f_idx])
        for rec in recs:
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            for idx, ex in enumerate(av):
                if isinstance(ex, str) and idx not in flagged:
                    global_counts[ex] += 1

    # 교체 적용
    replaced_per_file: dict[str, int] = {}
    replaced_records: dict[str, int] = {}
    samples: list[tuple[str, list[str]]] = []
    for f_idx, (path, _track, recs) in enumerate(loaded):
        flagged = flagged_indices[f_idx]
        if not flagged:
            continue
        is_short_reactions = path.name == "short_reactions_v9.jsonl"
        is_refusal = path.name == "in_character_refusal_v9.jsonl"
        n_replaced = 0
        n_records = 0
        for rec in recs:
            av = rec.get("avoid_examples")
            if not isinstance(av, list) or not av:
                continue
            hit_indices = [
                i
                for i, ex in enumerate(av)
                if isinstance(ex, str)
                and (
                    file_skeleton_counts[path.name][V.normalize_avoid_skeleton(ex, rec)]
                    > V.AVOID_SKELETON_MAX_PER_FILE
                    or V.find_avoid_stage2_boilerplate(ex) is not None
                )
            ]
            if not hit_indices:
                continue
            kept = [ex for i, ex in enumerate(av) if i not in hit_indices]

            def _has_kw(values: list[str], kws: tuple[str, ...]) -> bool:
                return any(k in v for v in values for k in kws)

            need_kw: str | None = None
            if is_short_reactions and not _has_kw(kept, SHORT_REACTION_REQUIRED_KWS):
                need_kw = "short_reactions"
            if is_refusal and not _has_kw(kept, REFUSAL_REQUIRED_KWS):
                need_kw = "refusal"

            used = list(kept)
            for pos, idx in enumerate(hit_indices):
                kw_kind = need_kw if pos == len(hit_indices) - 1 else None
                cand = _pick_candidate(
                    rec,
                    used_candidates=used,
                    keyword_kind=kw_kind,
                    global_counts=global_counts,
                    file_skeleton_counts=file_skeleton_counts[path.name],
                )
                av[idx] = cand
                global_counts[cand] += 1
                file_skeleton_counts[path.name][V.normalize_avoid_skeleton(cand, rec)] += 1
                n_replaced += 1
            n_records += 1
            if len(samples) < 24:
                samples.append((str(rec.get("id")), list(av)))
        replaced_per_file[path.name] = n_replaced
        replaced_records[path.name] = n_records

    report["avoid"] = {
        "replaced_per_file": replaced_per_file,
        "records_per_file": replaced_records,
        "replaced_total": sum(replaced_per_file.values()),
        "records_total": sum(replaced_records.values()),
        "before_problems": {k: dict(v) for k, v in before_problems.items() if v["entries"]},
        "samples": samples,
    }

    # 4) 결과 검증
    all_pairs: list[tuple[str, str, Any]] = []
    for path, track, recs in loaded:
        for idx, rec in enumerate(recs, start=1):
            all_pairs.append((track, f"{path}:{idx}", rec))
    errors = []
    errors.extend(V.validate_avoid_example_skeletons(all_pairs))
    errors.extend(V.validate_avoid_example_hygiene(all_pairs))
    errors.extend(V.validate_dialect_meme_cross(all_pairs))
    errors.extend(V.validate_dialect_ending_cross(all_pairs))
    new_values: list[str] = []
    for _t, _w, rec in all_pairs:
        for ex in rec.get("avoid_examples", []) or []:
            if isinstance(ex, str):
                new_values.append(ex)
    dup_counter = Counter(new_values)
    over_repeat = [k for k, v in dup_counter.items() if v > MAX_AVOID_REPEAT]
    report["problems"] = {
        "skeleton_errors": sum(1 for e in errors if "skeleton repeated" in e),
        "boilerplate_errors": sum(1 for e in errors if "blocked boilerplate" in e),
        "hygiene_errors": len(V.validate_avoid_example_hygiene(all_pairs)),
        "dialect_meme_errors": len(V.validate_dialect_meme_cross(all_pairs)),
        "dialect_ending_errors": len(V.validate_dialect_ending_cross(all_pairs)),
        "over_repeat": len(over_repeat),
        "unique_avoid_strings": len(dup_counter),
        "max_repeat": max(dup_counter.values()) if dup_counter else 0,
    }
    report["problem_examples"] = {
        "skeleton": [e for e in errors if "skeleton repeated" in e][:10],
        "boilerplate": [e for e in errors if "blocked boilerplate" in e][:10],
        "dialect_meme": [e for e in errors if "dialect meme" in e][:10],
        "hygiene": V.validate_avoid_example_hygiene(all_pairs)[:10],
        "over_repeat": over_repeat[:10],
    }

    if apply:
        for path, _track, recs in loaded:
            path.write_text(dump_records(recs), encoding="utf-8")

    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.2.0 데이터 마이그레이션")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 변경 예정 현황만 출력")
    ap.add_argument("--samples", type=int, default=12, help="미리보기 샘플 수")
    args = ap.parse_args(argv)

    report = migrate(args.data_dir, apply=not args.check)
    verb = "would replace" if args.check else "replaced"
    print(
        f"{'CHECK' if args.check else 'DONE'}: {report['files']} file(s), "
        f"{report['avoid']['records_total']} record(s), "
        f"{report['avoid']['replaced_total']} avoid_examples {verb}"
    )
    print(f"Track E records changed: {len(report['track_e_changed'])}")
    print(f"Dialect meme cleanup: {sum(report['dialect_changed'].values())} field(s) in {len(report['dialect_changed'])} file(s)")
    for name in sorted(report["avoid"]["replaced_per_file"]):
        n = report["avoid"]["replaced_per_file"][name]
        if n:
            print(f"  {name}: records={report['avoid']['records_per_file'][name]} avoid_replaced={n}")
    print("problems:", report["problems"])
    for key, items in report["problem_examples"].items():
        if items:
            print(f"  {key}:")
            for item in items[:10]:
                print(f"    - {item}")
    print(f"\n[샘플 {args.samples}건]")
    for rid, av in report["avoid"]["samples"][: args.samples]:
        print(f"  {rid}: {av}")
    if any(
        report["problems"][k]
        for k in (
            "skeleton_errors",
            "boilerplate_errors",
            "hygiene_errors",
            "dialect_meme_errors",
            "dialect_ending_errors",
            "over_repeat",
        )
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
