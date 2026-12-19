"""DV-10457: 그리핀 받아쓰기(moonlet_server.dictation) 한국어 정확도·지연 재기 — `dvops.py dictation-bench <트리> <out.json> [모델…]`가
그 트리 server/에서 `uv run python`으로 부른다.

- 소리: macOS `say`(한국어 목소리 Yuna)로 만든 16kHz 모노 16비트 WAV(앱이 올리는 형식과 같다). 합성음이라 실제 마이크보다 깨끗하다.
- 정확도: 글자 오류율(CER, 띄어쓰기·문장부호 뺌)과 틀린 낱말 수(문장부호 뺀 띄어쓰기 단위 편집 거리).
- 지연: dictation.transcribe 한 번(WAV 읽기 + whisper) 걸린 초. 모델마다 처음 한 번(읽기 포함)은 따로 적는다.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.getcwd())  # 트리 server/(dvops가 cwd로 준다)
from moonlet_server import dictation  # noqa: E402

SHORT = [
    "지금 열린 풀 리퀘스트 목록을 보여줘",
    "서버 테스트를 다시 돌려 줄래",
    "로그인 화면의 버튼 색을 조금 더 진하게 바꿔 줘",
    "어제 배포한 버전에서 생긴 오류를 찾아봐",
    "이 함수 이름을 더 알기 쉽게 고쳐 줘",
    "그리핀 입력창에 마이크 버튼이 잘 보이는지 확인해 줘",
]
LONG = [
    "오늘은 가족 앱의 할 일 목록 화면을 손보려고 해. 먼저 완료한 항목이 맨 아래로 내려가게 해 주고, "
    "항목을 길게 누르면 순서를 바꿀 수 있으면 좋겠어. 그리고 마감일이 지난 항목은 빨간 글씨로 보여 줘. "
    "고친 다음에는 테스트를 돌려서 기존 기능이 깨지지 않았는지 꼭 확인하고, 결과를 짧게 정리해서 알려 줘.",
]


def norm_chars(s):
    return re.sub(r"[\s\W_]+", "", s)


def norm_words(s):
    return re.sub(r"[^\w\s]", "", s).split()


def edit(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def speak(text, path):
    subprocess.run(["say", "-v", "Yuna", "--file-format=WAVE", "--data-format=LEI16@16000", "-o", path, text], check=True)
    with open(path, "rb") as f:
        return f.read()


def main(out, models):
    rows = []
    with tempfile.TemporaryDirectory() as d:
        clips = []
        for kind, texts in (("short", SHORT), ("long", LONG)):
            for i, t in enumerate(texts):
                data = speak(t, os.path.join(d, f"{kind}{i}.wav"))
                clips.append((kind, t, data, round(len(dictation.read_wav(data)) / dictation.RATE, 1)))
        for model in models:
            dictation.MODEL = model
            t0 = time.monotonic()
            dictation.transcribe(clips[0][2])
            cold = round(time.monotonic() - t0, 2)
            for kind, ref, data, secs in clips:
                t0 = time.monotonic()
                hyp = dictation.transcribe(data)
                took = round(time.monotonic() - t0, 2)
                rc, hc = norm_chars(ref), norm_chars(hyp)
                rw, hw = norm_words(ref), norm_words(hyp)
                rows.append({"model": model, "kind": kind, "audio_s": secs, "took_s": took, "cold_s": cold,
                             "cer": round(edit(rc, hc) / max(1, len(rc)), 3), "word_err": edit(rw, hw), "words": len(rw),
                             "ref": ref, "hyp": hyp})
                print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:] or [dictation.MODEL]))
