---
name: module-registration
description: "build 티켓이나 ops action=install·update_contract·update_charter·uninstall 티켓을 처리할 때 쓴다 — 팩 만들기, 각 tf 명령, 필요한 승인, 팩 해시 구하는 법, EW 코드 갱신."
---

# 모듈 등록 (설치·계약·R&R·빼기)

모두 승인 티켓(approval)이 있어야 하고 엔진이 그 승인을 다시 확인한다. 거절되면 고쳐서 다시 밀지 않고 그 이유로 drop 하고 /Leader에 알린다.
결과 `## 확인`에 무엇을·어느 승인 티켓으로 했는지 적는다.

## build (새 모듈 설치)
- approval = 승인 결정 티켓 ID, design = 설계안을 담은 AR 티켓 ID 또는 첨부 참조. 하나라도 없거나 따라갈 수 없으면 설치하지 않고 drop.
- 설계대로 팩을 홈의 `builds/<ID>/`에 만든다(module.toml · CHARTER.md · RULES.md · GOALS.md · MODULE.md · schemas/).
- `tf install <팩 경로> --approval <승인 티켓>` → /Leader에 `report --fyi`(알림, tf issue #258) 후 done. 설치 때 CHARTER.md가 그 모듈의 R&R 등록본이 된다.

## ops
| action | 명령 | 승인 |
|---|---|---|
| install | build와 같다(팩이 이미 있음) | approval |
| install(코드 갱신) | `tf install <팩> --upgrade --approval <승인 티켓>` | approval, 팩 CHARTER.md가 등록본과 다르면 R&R 승인(data.charter)도 |
| update_contract | `tf update-contract <target> --approval <approval>` | 받는 종류 추가·스키마 형식 변경 = Leader, 받는 종류 빼기·secrets = 사람(tf issue #185) |
| update_charter | `tf update-charter <target> --approval <approval>` | Leader가 done 한 decision(data.module, data.charter = 승인한 내용 sha256 앞 12자). Leader 자신의 R&R은 사람 승인 |
| uninstall | `tf uninstall <target> --approval <approval>` | 사람이 승인한 decision(data.module = 대상) |

- update_charter는 그 모듈 홈의 CHARTER.md를 R&R 등록본으로 만든다. CHARTER.md 없이 설치된 옛 모듈의 첫 등록도 같은 길이다.
- 팩 해시는 `tf charter --pack <팩>`의 `pack_hash` 앞 12자(`differs`가 true면 R&R 승인 필요).
  파일을 `shasum`으로 그대로 해시하면 끝 줄바꿈 때문에 값이 달라 거절된다.
- **EW**는 DV가 코드 담당이라 팩이 `builds/EW`에 있다. EW 홈은 직접 고치지 않고 코드 갱신(upgrade)으로만 바꾼다(R&R 첫 등록 포함).
  EW `ew.py`의 `MAX_IN_PROGRESS`를 바꾸면 DV `[run] concurrency`도 그 값 + 1로 맞춘다(RULES.md).
- uninstall: 엔진이 타이머를 지우고 목록에서 빼고 남은 티켓을 취소한다. 홈은 남는다. 이름을 바꾼 모듈의 옛 ID를 뺄 때 쓴다.
  실행이 돌고 있어 거절되면 끝난 뒤 다시, 그 밖의 거절은 그 이유로 drop.
