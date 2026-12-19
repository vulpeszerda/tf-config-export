---
name: image-gen
description: "아이콘·UI 그래픽·일러스트·사진 같은 그림(sfw)이 필요할 때 — 디스패처 큐로 티켓당 8장까지 스스로 만들고 확인하기, 후보 비교 페이지 붙이기"
---

# 스킬 image-gen — 그림(sfw) 만들기 (LEADER-1100, DV-1845)
만드는 길은 `python3 bin/dvops.py image …` 하나다. 8장·sfw·큐만 쓰기는 스크립트가 지킨다(거절되면 다른 명령으로 돌아가지 않고 이유를 적는다).

## 사용 규칙 (집주인 확인)
- 디스패처(GPU 작업을 줄 세우는 프로세스) 큐로만 만든다. Pod를 직접 켜거나 끄지 않는다. 디스패처가 멈췄다고 나오면 /Leader에 알리고 멈춘다.
- 묻지 않고 만드는 것은 티켓당 8장까지(장면 수 × `-n`, 실행이 나뉘어도 합쳐서, 실패한 장도 센다). 더 필요하면 /Leader decision. 새 티켓을 만들어 나누지 않는다.
- sfw만. 노출·실존 인물 합성은 하지 않고 금칙어를 돌려 쓰지 않는다. 인물은 성인 나이를 적는다.
- 앱 아이콘 교체처럼 눈에 띄는 변경은 비교 HTML을 첨부해 /Leader decision으로 올린다. Leader가 집주인에게 묻고, 고른 뒤에만 반영한다.
- Ideogram(icon) 가중치는 비상업이다 — 가족용 Moonlet 안에서만 쓴다(UP-305).

## 고르기
| 원하는 것 | 인자 | 어디서·비용 |
|---|---|---|
| 앱 아이콘·UI 그래픽 | `--recipe icon "<설명 한 줄, 한국어도 됨>"`(기본 8장) | Serverless, 8장 약 5분·$0.08 |
| 영어 글자 포스터·썸네일 | `--recipe poster "<글자를 따옴표로 적은 영어 장면>"` | Pod(아래) |
| 일러스트 | `--model illust "<영어 장면>"` | Pod |
| 실사 사진 · 인물 스냅 | `--model photo "<영어 장면>"` · `--recipe portrait [--variant redhead]` | Pod |

- Pod 모델은 디스패처가 Pod를 켜고(약 4분) 30분 쉰 뒤 끈다 — 한 장만 만들어도 약 $0.5. UI 그래픽은 icon을 먼저 본다.
- 한글 글자는 어느 모델도 정확히 못 그린다. `icon`·`moss`는 가로·세로가 16의 배수.

## 순서
1. `python3 bin/dvops.py image gen <내 ID> --recipe icon "<설명>" [-n 8]` — 큐에 넣고 바로 끝난다. 실행이 끊겨 다시 불러도 같은 요청이면 다시 넣지 않고 넣은 작업을 알려 준다(다른 그림을 원하면 설명이나 `--seed`를 바꾼다).
   - icon은 설명을 JSON 캡션으로 바꾸려고 `claude` haiku를 부른다. 사용량 한도 등으로 답이 없으면 `bad_request`로 끝나고 아무것도 넣지 않는다(돈 안 씀). 그때는 설명 자리에 캡션 JSON을 직접 써도 된다(형식 `~/workspace/image-gen/image_gen/caption.py`).
2. 기다리기: `tf await <내 ID> --timeout 45m --then "image fetch로 확인" -- python3 bin/dvops.py image wait <내 ID> 2400` 하고 실행을 끝낸다. 0 모두 done · 1 시간 끝 · 3 실패·취소.
3. `python3 bin/dvops.py image fetch <내 ID>` — 열리는 그림인지, 노출 판별, 아이콘 검사(`check.json`), 백엔드·장부 비용을 찍고 `work/image/<ID>/<세트>/`로 복사한다. 노출로 걸리면 복사하지 않으니 열지도 공유하지도 말고 /Leader에 알린다.
4. 복사본의 `sheet.png`를 Read로 눈으로 본다. icon은 `compare.html`(외부 파일 없이 열림)을 `tf done --attach`로 붙인다. 크기별 파일은 `icons/<장>/`.

- 결과 폴더 `~/Pictures/image-gen`은 Read·Glob으로 열린다(셸 `ls`·`cp`는 막힘). 남의 세트는 열지 않는다.
- 흐름만 볼 때는 `--dummy --test-root work/image/test`(운영 큐를 안 건드린다).
- 만든 세트는 치우지 않는다(LEADER-1106). 결과에 세트 ID를 적는다.
- `media tool`의 만들기·지우기·Pod 명령은 승인 티켓에서만 열린다.
