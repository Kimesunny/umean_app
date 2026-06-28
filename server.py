from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import json
import os

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 8000))
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def load_json(name):
    path = DATA_DIR / name
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_data():
    config = load_json("config.json")
    return {
        "MBTIS": config["mbtis"],
        "SITUATIONS": config["situations"],
        "QUESTIONS": config["questions"],
        "TONE": load_json("mbti_profiles.json"),
        "LIKES": load_json("likes.json"),
        "DATA": load_json("meanings.json"),
        "REPLIES": load_json("replies.json"),
        "AVOIDS": load_json("avoids.json"),
    }

STORE = load_data()


def norm_mbti(value):
    value = (value or "").upper().strip()
    if value in STORE["MBTIS"]:
        return value
    return "ENTJ"


def norm_situation(value):
    value = (value or "").strip()
    if value in STORE["SITUATIONS"]:
        return value
    return "썸"


def norm_q(q):
    q = (q or "").replace(" ", "").strip()

    aliases = {
        "뭐해": ["뭐해"],
        "연락할게": ["연락할게", "연락할께"],
        "달을보고네생각이났어": ["달을보고네생각이났어", "달보고네생각"],
        "배고프다": ["배고프다"],
        "생각좀해볼게": ["생각좀해볼게", "생각해볼게"],
        "너같은사람처음이야": ["너같은사람처음이야"],
        "내가문제인거같아": ["내가문제인거같아"],
        "지금은혼자가편해": ["지금은혼자가편해"],
        "너왜애인없어": ["너왜애인없어"],
        "나질투안해": ["나질투안해"],
        "그냥다귀찮아": ["그냥다귀찮아"],
        "넌너무좋은사람이야": ["넌너무좋은사람이야", "너는너무좋은사람이야"],
    }

    for key, words in aliases.items():
        if any(word in q for word in words):
            return key
    return q


def fallback_meaning(q, mbti, situation):
    axis = {
        "I": "겉으로 세게 표현하기보다 속으로 한 번 정리하는 편.",
        "E": "반응을 보면서 관계 온도를 확인하는 편.",
        "N": "말의 숨은 의미와 가능성을 크게 보는 편.",
        "S": "지금 상황과 실제 행동을 더 중요하게 보는 편.",
        "T": "감정보다 태도, 논리, 기준을 먼저 보는 편.",
        "F": "말투와 정서적 온도에 더 민감한 편.",
        "J": "애매한 흐름보다 명확한 결론을 원하는 편.",
        "P": "압박 없이 자연스럽게 흘러가길 원하는 편.",
    }
    base = " ".join(axis[c] for c in mbti)

    by_q = {
        "뭐해": "관심 확인 또는 대화 시작 신호.",
        "연락할게": "지금 대화를 잠시 닫고 여지를 남기는 말.",
        "달을보고네생각이났어": "보고 싶다는 말을 감성적으로 돌려 말한 가능성.",
        "배고프다": "챙김 받고 싶거나 만날 명분을 만드는 말.",
        "생각좀해볼게": "속도 조절이나 감정 정리 시간이 필요하다는 뜻.",
        "너같은사람처음이야": "상대를 특별하게 인식했다는 신호.",
        "내가문제인거같아": "책임감, 자책, 회피가 섞인 말일 수 있음.",
        "지금은혼자가편해": "관계보다 회복과 거리두기가 필요한 상태.",
        "너왜애인없어": "칭찬형 플러팅 또는 매력 확인.",
        "나질투안해": "대체로 신경 쓰인다는 뜻. 인정하기 싫을 뿐.",
        "그냥다귀찮아": "감정 에너지나 관계 에너지가 떨어진 상태.",
        "넌너무좋은사람이야": "칭찬일 수도 있지만 선 긋기일 수도 있음.",
    }.get(q, "아직 세부 데이터는 부족하지만, 상대의 말투와 상황을 같이 봐야 함.")

    by_situation = {
        "썸": "아직 확신 전이라 반응을 떠보는 느낌이 강함.",
        "연애중": "관계 안에서 확인받고 싶은 마음이 섞일 수 있음.",
        "서운할때": "직접 서운하다고 말하기 전의 우회 신호일 수 있음.",
        "싸움직전": "말을 잘못 받으면 방어적으로 변할 수 있음.",
        "재회고민중": "미련과 경계가 같이 있는 상태일 수 있음.",
    }.get(situation, "")

    return f"{by_q} {by_situation} {base}"


def fallback_reply(q, mbti, situation):
    if mbti[2] == "T":
        return "알겠어. 감정적으로 몰아가지 않고 정확히 얘기해볼게."
    if situation in ["서운할때", "싸움직전"]:
        return "그렇게 느꼈구나. 내가 바로 단정하지 않고 들어볼게."
    return "응. 네 말 무슨 뜻인지 조금 더 듣고 싶어."


def get_reply(q, mbti, situation):
    tone = STORE["TONE"][mbti]
    likes = STORE["LIKES"][mbti]

    meaning = STORE["DATA"].get(q, {}).get(mbti, {}).get(situation)
    if not meaning:
        meaning = fallback_meaning(q, mbti, situation)

    reply = STORE["REPLIES"].get(q, {}).get(mbti, {}).get(situation)
    if not reply:
        reply = fallback_reply(q, mbti, situation)

    avoid = STORE["AVOIDS"].get(q, {}).get(mbti)
    if avoid is None:
        avoid = STORE["AVOIDS"].get("기본", {}).get(mbti, "추궁 금지")

    return {
        "ok": True,
        "q": q,
        "their": mbti,
        "situation": situation,
        "mbtiLabel": tone["label"],
        "mbtiStyle": tone["style"],
        "meaning": meaning,
        "reply": reply,
        "avoid": avoid,
        "favoritePraise": likes["favoritePraise"],
        "praiseReason": likes["reason"],
        "hatePraise": likes["hatePraise"],
    }


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json({"ok": True})

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/health":
            self._send_json({"ok": True, "message": "uMean API alive"})
            return

        if path == "/meta":
            self._send_json({
                "ok": True,
                "mbtis": STORE["MBTIS"],
                "situations": STORE["SITUATIONS"],
                "questions": STORE["QUESTIONS"],
            })
            return

        if path in ["/ask", "/interpret"]:
            q_raw = params.get("q", [""])[0]
            their_raw = params.get("their", ["ENTJ"])[0]
            situation_raw = params.get("situation", ["썸"])[0]

            q = norm_q(q_raw)
            mbti = norm_mbti(their_raw)
            situation = norm_situation(situation_raw)

            if q not in STORE["QUESTIONS"]:
                self._send_json({"ok": False, "error": "지원하지 않는 질문"})
                return

            self._send_json(get_reply(q, mbti, situation))
            return

        self._send_json({"ok": False, "error": "없는 주소"}, status=404)


if __name__ == "__main__":
    print(f"uMean API running on http://{HOST}:{PORT}")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.serve_forever()
