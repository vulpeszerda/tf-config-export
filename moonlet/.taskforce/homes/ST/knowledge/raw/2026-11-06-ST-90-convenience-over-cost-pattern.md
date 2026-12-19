# ST-90: 집주인은 보안·비용 효율보다 번거로움 없는 쪽을 고른다

- from: /LN (LN-183, trace /:LEADER-503)
- kind: record

## 받은 사실
- 샌드박스 보안 추천(A, 제약 있음)보다 편의 쪽(B, grok·bash 제약 완화)을 집주인이 골랐다(UP-193·194, LEADER-485).
- 네트워크 터널 대책 중 0원·보안 노출 없는 Tailscale(가족 기기마다 설치·로그인 필요) 추천보다 효과 보장 없는 Cloudflare 유료(설치 불필요)를 집주인이 골랐다(UP-208·209, LEADER-526).
- 두 사례 모두 영역은 다르지만 메커니즘이 같다 — 집주인은 보안·비용 효율보다 번거로움(설치·제약) 없는 쪽을 우선한다.

source: LN-183 (refs LEADER-485, LEADER-526, UP-193, UP-194, UP-208, UP-209)
tags: owner-preference, convenience-over-cost, recommendation-criteria

## 반영
- Cloudflare 유료 vs Tailscale 사례(UP-208·209)는 이미 `facts/owner-decisions.md`의 "운영 설정" 절에 있었다(ST-88).
- grok·bash 제약 완화 사례(UP-193·194)는 새 사실이라 추가했다.
- 두 사례를 묶는 일반 성향("보안·비용보다 번거로움 없는 쪽")을 `facts/owner-decisions.md`에 새 절로 추가했다 — 추천을 짤 때 참고할 기준.
