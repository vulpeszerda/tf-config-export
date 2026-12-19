---
name: module-install
description: "승인된 모듈 설치·계약·R&R·코드 갱신 반영(build · ops install·update_contract·update_charter)"
---

# 스킬 module-install — 승인된 모듈 설치·계약·R&R 반영 (build · ops `install`·`update_contract`·`update_charter`)
엔진이 거절하면 고쳐서 다시 밀지 않고 그 이유로 drop한다(RULES.md). 결과에 무엇을·어느 승인 티켓으로 했는지 적는다.

- **build**(새 모듈): 팩을 `builds/<ID>/`에 만든다(module.toml · CHARTER.md · RULES.md · GOALS.md · MODULE.md · schemas/).
  `tf install <팩> --approval <승인 티켓>` → done. approval(승인 결정 티켓)·design(AR 티켓 또는 첨부) 중 하나라도 없거나 못 따라가면 drop.
  Moonlet 기능 build(Moonlet 소스를 고침)는 `moonlet-fix` 스킬대로 개발 자리·머지·서버 반영까지 한다.
  끝내기 직전 `app-release` 스킬 "끝 확인"(모듈 설치 build도).
- **update_contract**: `tf update-contract <target> --approval <approval>`. 거절되면 그 이유로 drop.
- **update_charter**: `tf update-charter <target> --approval <approval>`. 거절되면 drop.
- **install(코드 갱신)**: `tf install <팩> --upgrade --approval <승인>` — 팩 CHARTER가 다르면 R&R 승인(body.charter)도 필요.
  팩 해시는 `tf charter --pack <팩>`의 `pack_hash` 앞 12자(`shasum`은 끝 줄바꿈 때문에 값이 달라 거절된다).
