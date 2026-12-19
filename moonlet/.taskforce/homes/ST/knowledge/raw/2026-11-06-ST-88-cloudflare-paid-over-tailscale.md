# ST-88: 집주인 결정 — 밖에서 느린 문제는 Cloudflare 유료로 시도 (Tailscale 추천을 고르지 않음)

출처: Leader → ST, record, 2026-11-06, refs DV-496·UP-208

## 배경
밖에서 Moonlet이 느린 원인은 요청이 LA(LAX) Cloudflare 엣지를 거치기 때문이다(DV-496). 터널은 서울(ICN)에 붙어 있다.

## 집주인 결정
- 대책 네 가지 중 Cloudflare 유료를 골랐다(UP-208). 추천이던 Tailscale 덧붙이기(0원)는 고르지 않았다.
- Pro 플랜($20/월)부터 시험한다. Argo·Business는 제외. ICN을 보장한다는 근거는 없다(UP-209).

## facts (원문)
- 밖에서 Moonlet이 느린 원인: stella-forge.com 존 요청이 Cloudflare LAX 엣지로 감. 터널은 ICN에 붙어 있음(DV-496, 2026-11-06)
- 집주인은 대책으로 Cloudflare 유료를 골랐다. 추천은 Tailscale 덧붙이기(0원)였다(UP-208)
- Pro($20/월)부터 시험한다. Argo·Business는 제외. ICN 보장 근거 없음(UP-209)
