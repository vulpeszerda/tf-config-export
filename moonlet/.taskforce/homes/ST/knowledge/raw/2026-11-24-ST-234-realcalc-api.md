# ST-234 record — 부동산계산기 API 키·한도·출처 표시

- **from**: /DV, source: moonlet.DV-1666, trace: LEADER-1031

- 부동산계산기 API(calcapi.fran.kr/v1) 영구 키는 ~/.secrets/vault.json의 MOONLET_REALCALC_API_KEY(서버가 환경 변수로 읽음), 콘솔 비밀번호는 REALCALC_CONSOLE_PASSWORD
- 부동산계산기 API 인증은 Authorization: Bearer, 영구 키 한도 1시간 500·하루 3000·월 50000회(KST)
- 부동산계산기 API는 계산 화면에 출처 표시(부동산계산기.com → https://eznm.me/realestate 링크, 0.9rem 이상) 의무
- 부동산계산기.com/developers 문서는 curl이 Cloudflare 봇 확인에 막혀 Chrome 헤드리스(dvops.py dump-dom)로 받는다

반영: facts/investigations.md "부동산계산기 API(calcapi.fran.kr)" 절 새로 추가.
