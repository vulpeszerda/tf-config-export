# ST-127 (source: DV-665)

- Moonlet 앱 net_route 기록에서 detail update는 앱 업데이트 내려받기이지 경로 바뀜이 아니다. 경로 바뀜은 PR #431(Android versionCode 69~)부터 detail switch로 남는다.
- 휴대폰 Tailscale은 쉬던 길을 확인할 때마다 다시 열어 /health 확인이 0.3~1.5초 걸린다(11-10 실측). 그래서 ServerRoute의 Tailscale 확인 제한을 3초로 두었다.
