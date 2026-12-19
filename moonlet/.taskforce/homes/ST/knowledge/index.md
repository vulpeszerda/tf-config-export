# 지식 목차 (태그 → 파일)

## ST에 담는 것 (LEADER-307 결정, ST-7)
| 종류 | 무엇 | 지금 파일 |
|---|---|---|
| 1. 집주인 결정·취향 | 집주인이 고른 것·거절한 것(이유, 근거 티켓) | facts/owner-decisions.md |
| 2. 조사로 밝힌 사실 | 원인을 찾아낸 사건, 운영 환경·tf 엔진의 실제 동작, 틀렸던 믿음 | facts/investigations.md |

## 담지 않는 것 — 주인이 따로 있다
- 디자인 시스템·서버 설계 원칙: Moonlet 레포 `docs/design-system.md`, `CLAUDE.md`
- 층 규칙(`rules.md`)과 각 모듈의 R&R·규칙·플레이북·스킬
- 티켓 기록 자체 — tf가 이미 갖고 있다

## 태그 → 파일
| 태그 | 파일 |
|---|---|
| 집주인-결정 · owner-decision · owner-decisions · owner-feedback | facts/owner-decisions.md (전체) |
| 운영설정 · secrets | facts/owner-decisions.md ("운영 설정" 절), 저장소 사실은 facts/investigations.md ("맥 전체 비밀 토큰 저장소" 절) |
| owner-preference · convenience-over-cost · recommendation-criteria | facts/owner-decisions.md ("추천 짤 때 참고할 성향" 절) |
| daily-report · 범위-불일치 · 재지적 | facts/owner-decisions.md ("moonlet tf 운영" 절, 재지적을 부르는 고침) |
| nova · 노바 · nova-glyph · rosetta · 다크모드 | facts/owner-decisions.md ("화면·디자인" 절) |
| claude-sessions · griffin · tf-module-chat · appbar-overflow-menu · decision-answer · 결정-답변 · ai-usage · ai-usage-percent · 메뉴-합치기 · message-edit · 메시지-수정 | facts/owner-decisions.md ("Claude Code 세션(그리핀)" 절) |
| tf-screen | facts/owner-decisions.md ("화면·디자인" 절), facts/investigations.md ("board·tickets 출력" 절) |
| 층-규칙 · 변경-영향-점검 · 원칙 | principles/layer-rules.md |
| tf 엔진 동작 | facts/investigations.md (제목이 "tf 엔진 동작"으로 시작하는 절들) |
| 정기 티켓 | facts/investigations.md ("정기 티켓(@timer)" 절) |
| context-window | facts/investigations.md ("Claude Code 컨텍스트 창 크기" 절) |
| claude-login · 다시-로그인 · claude-auth-login · 승인-URL · oauth-authorize · code=true · claude_login.py · claude-login-probe · CLI-2.1.331 · PR-985 · DV-6314 · 로그인-끊김 · oauth-session-expired · 키체인-맞추기 · 키체인으로-옮겼습니다 · claude-auth-status · DV-6320 · 인증-두-사본 · Claude-Code-credentials · .credentials.json · CLAUDE_CONFIG_DIR · 키체인-파일-갈라짐 · dv6914_creds.py · DV-6914 · DV-6916 · CLAUDE_CODE_OAUTH_TOKEN · 장기-토큰 · setup-token · Pastecodehereifprompted · setup-token-30초 · SIGTERM-안-끝남 · OkHttp-읽기-한도-10초 · api-ui-action-network-오류 · DV-14631 · ENV_KEEP · build_env · issue-824 · DV-6918 · 끊김-알림 · 폰-푸시 · 집주인-폰만 · UP-378 | facts/investigations.md ("Moonlet 운영 환경 — Claude 로그인" 절), 끊김 알림 결정(집주인 폰에만 한 번 푸시)은 facts/owner-decisions.md ("moonlet tf 운영" 절) |
| 사용 한도 · claude-usage · 사용량한도-정지 · 동시실행 · 대기-쏠림 | facts/investigations.md ("Claude 사용량", "사용량 한도(quota) 정지" 절) |
| 백그라운드 · execution-timeout | facts/investigations.md ("백그라운드 명령·실행 시간 제한" 절) |
| tf-board · trace · 멈춤-판정 · backoff | facts/investigations.md ("board·tickets 출력" 절) |
| tf-install | facts/investigations.md ("새 모듈 설치" 절) |
| griffin · ccengine · ccengine-backend · ccengine-usage · ccengine-effort · ccengine-log · ccengine-repos · ccengine-sessions-500 · ccengine-store-race · 500-조사 · grok · codex · opencode · kimi · mcp · 예약 · stop-task · websocket · sdui · sdui-invalidate · repo-symlink · 답-흘림 · live-trace | facts/investigations.md ("그리핀(ccengine) 세션 엔진 동작" 절), 정한 것은 facts/owner-decisions.md 그리핀 절 |
| composer | facts/investigations.md ("그리핀 말풍선·대기열 UI" 절) |
| griffin-tf-link · ui-reject-log | facts/investigations.md ("앱 링크·그리핀 글 속 tf 티켓 번호 링크" 절) |
| 메모리-스왑 · 운영-맥-메모리 · 메모리-측정 · 첫-요청-지연 · chroma-mcp | facts/investigations.md ("운영 맥 메모리·스왑" 절) |
| ai-cli-update · agent-updates · ai-usage | facts/investigations.md ("AI CLI 업데이트 방식" 절) |
| dvops · 운영 · 서버재시작 · health확인 · launchd-서비스 · svc-age · server-log · 운영-DB · sqlite · DATETIME · 날짜-비교 · 9999 · DV-2085 | facts/investigations.md ("배포 판단 도구(dvops.py)" 절) |
| release-desktop · github-actions · artifact-quota | facts/investigations.md ("앱 배포 — 데스크톱 빌드" 절) |
| sentry · sentry-billing · pytest-sentry-누출 · sentry-시험-운영-가르기 · sentry-api-token | facts/investigations.md ("Sentry(오류 모음 서비스)" 절) |
| dv-sandbox · 운영-응답시간 · 홈-밖-쓰기 · 홈-밖-rm · 모듈-권한 · 공용-notes · AU-96 | facts/investigations.md ("DV 실행 권한(샌드박스)" 절) |
| desktop-shot · windows-try · pc-idle-wait · 시험-앱-로그인-화면 · session.dpapi · 데스크톱-확인 | facts/investigations.md ("데스크톱 실제 창 확인" 절) |
| android-emulator · uiautomator · fab | facts/investigations.md ("Android 에뮬레이터 화면 캡처" 절) |
| gradle · build-cache · gradle-daemon | facts/investigations.md ("Gradle 빌드 시간·캐시" 절) |
| ime · ui-snapshot · snap-same · comic-desktop · snapshot-eof · EOFException · 실행-겹침 · ui-test · compose-test · stick-bottom · compose-animation | facts/investigations.md ("키보드(IME) 여백 중복과 스냅샷 한계" 절) |
| cloudflare-tunnel · quic | facts/investigations.md ("Cloudflare Tunnel" 절), 그대로 두기는 facts/owner-decisions.md "운영 설정" 절 |
| network-diagnosis · network-diagnosis-method · trace-colo | facts/investigations.md ("네트워크 지연 조사 방법" 절) |
| lan-proxy · caddy · net-route · net-route-detail · tailscale · net-route-tailscale | facts/investigations.md ("LAN 프록시" 절) |
| github-ssh | facts/investigations.md ("GitHub SSH 인증" 절) |
| squash-merge · pr-merge · worktree | facts/investigations.md ("PR 머지" 절, worktree는 "Gradle 빌드 시간·캐시"·그리핀 절도) |
| incident · 중복조사-같은사건반복 | facts/investigations.md ("incident 중복 조사 방지" 절) |
| 원지시갱신누락 · close-on-done · leader-handoff | facts/investigations.md ("원 지시 갱신이 넘김 전에 안 잡히면 빠짐" 절) |
| bash-writes | facts/investigations.md ("그리핀 bash_writes 오탐" 절) |
| issuewatcher · 중복-넘김 | facts/investigations.md ("IssueWatcher가 다른 모듈이 맡은 issue를 다시 넘김" 절) |
| 사용 요약 · client-error · screen-time · 이용-기록 · cc-file · 오프라인-오류 · http-502 · admin-remote · 화면-지연-p95 · home-deploy · usage_events.ms · 업로드-느림 · admin.cc/new · DV-2643 · 짧은-머묾 · 이탈 · chat · chat/new · stay-buckets · DV-5705 | facts/investigations.md ("이용 요약·오류 조사" 절) |
| 다크모드 · 면-높이-단계 · 색-차이-시험 | facts/investigations.md ("다크 모드 면 높이 단계" 절) |
| max_concurrency · 프로세스-상한 · 세션-상한 · tf-await · UP-326-철회 · LEADER-476 · LEADER-1104 · LEADER-1107 · issue-462 | facts/investigations.md, 상한 10 유지(20 철회) 결정은 facts/owner-decisions.md ("moonlet tf 운영" 절) |
| gpu-디스패처-재시작 · 디스패처-상시-승인 · 다시-켜기 · UP-327 · LEADER-1099 · LEADER-1104 | facts/owner-decisions.md ("moonlet tf 운영" 절, 미디어 도구 레포와 RunPod 돈 아래) |
| 쓰기-게이트 · ikran-policy | facts/investigations.md (그리핀 절) |
| 어긋남 | facts/investigations.md (server-deploy·엔진 재시작, DV curl 권한), facts/owner-decisions.md (노바 색) |
| push-ack · fcm · 푸시 | facts/investigations.md ("기기 푸시(FCM)와 ack" 절) |
| common-md · worker-dir · 말투 | facts/investigations.md (그리핀 절, 사용자 덮어쓰기 폴더) |
| 재시작-오류 | facts/investigations.md (이용 요약·오류 조사 절) |
| instance-pause · 노드-멈춤 · 일시-멈춤 | facts/investigations.md ("인스턴스 멈춤·다시 켜기" 절) |
| 파일-탐색기 · file-explorer · 원격-조종 · 파일-주고받기 | facts/owner-decisions.md ("기능 범위" 절) |
| 파일-노바 · 주간-정리안 · 정리-비서 · 다운로드-정리 · 일요일-10시 · 파일-첫-화면-줄 · 휴지통 · UP-418 · UP-419 · LEADER-1372 · LEADER-1362 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "파일 노바 주간 정리안") |
| 파일-노바 · 파일-읽기 · zip · 압축-해제 · zip-진단 · 노바에게-묻기 · 뷰어-열기-실패 · 여러-파일-선택 · UP-409 · UP-410 · LEADER-1363 · LEADER-1360 · UX-433 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "파일 노바의 파일·zip 읽기") |
| 꺼진-기기 · 마지막-목록 · 최근-폴더-50개 · 켜기 · Wake-on-LAN · WOL · UP-412 · LEADER-1365 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "꺼진 기기") |
| 파일-첫-화면 · 즐겨찾기 · 최근-연-파일 · 최근-파일 · 기기-카드 · 이어-읽기 · LEADER-1076 · UP-411 · LEADER-1366 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "파일 첫 화면 맨 위") |
| 파일-미리보기 · PDF · 동영상 · 썸네일 · 앱-안-재생 · 받아서-열기 · UP-413 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "PDF·동영상 미리보기") |
| 둘-다 · 배타적이지-않음 · 하나만-추천 · UP-303 · UP-413 | facts/owner-decisions.md ("추천 짤 때 참고할 성향" 절, '둘 다' 경향) |
| 기기끼리-보내기 · 다른-기기로-보내기 · 위치-시트 · 다른-폴더 · 복사 · UP-414 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "기기끼리 바로 보내기") |
| 휴지통 · 되돌리기 · 되살리기 · 30일 · 이름-(2) · Android-숨은-휴지통 · UP-416 · LEADER-1370 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "휴지통·되돌리기") |
| 파일-노바 · 읽기-범위 · 읽는-폴더 · 문서·다운로드·데스크톱 · 처음-한-번-묻기 · 읽지-않는-곳 · .ssh · 키체인 · UP-417 · LEADER-1371 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "파일 노바가 스스로 읽는 폴더") |
| 저장-공간-분석 · 사용량-막대 · 큰-파일 · 중복-파일 · 기기-시트 · 분석-화면 · UP-421 · LEADER-1361 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "저장 공간 분석") |
| 휴대폰-자동-백업 · backup · 사진-백업 · 다운로드-백업 · 충전-와이파이 · 지금-백업 · Moonlet-백업 · iOS-제외 · UP-415 · LEADER-1361 · UX-434 | facts/owner-decisions.md ("기능 범위" 절, 파일 탐색기 아래 "휴대폰 자동 백업") |
| prompt-suggestions · 입력어-추천 · total_cost_usd · resume-비용 | facts/investigations.md (그리핀 절, 입력어 추천 실측), facts/owner-decisions.md (그리핀 절, 입력어 추천 A안 UP-282) |
| 흐린-글 · ghost-text · 전송-버튼 | facts/owner-decisions.md (그리핀 절, 입력어 추천 A안 UP-282) |
| 못-한-확인 · 조건-되면-확인 · 미룬-확인 · 기기-꺼짐 | facts/owner-decisions.md ("moonlet tf 운영" 절, LEADER-984) |
| sdui-아이콘 · icon_button · glyph · NovaGlyph · 그라데이션-아이콘 · 렌더러-34 · DV-1522 | facts/investigations.md ("SDUI로 그릴 수 있는 아이콘의 한계" 절, UX-274), nova-glyph 결정은 facts/owner-decisions.md |
| briefing · 브리핑 · 뉴스-피드 · cost · claude-구독 · api-키 · AR-52 · 뉴스-카드 · 링크-복사 · 공유 · 디스커버 | facts/owner-decisions.md ("기능 범위" 절, 브리핑 UP-284·UP-283·UP-285) |
| 브리핑-목록 · 넓은-창 · 데스크톱-브리핑 · 여러-열 · 다단 · 카드-격자 · UP-357 · LEADER-1173 · DV-655 | facts/owner-decisions.md ("기능 범위" 절 브리핑 "피드 보기", 넓은 창 여러 열 UP-357) |
| 관점-칩 · perspective · 칩-줄-넘침 · 가로-스크롤 · 부동산 · real_estate · 신규-개수-라벨 · UX-278 | facts/owner-decisions.md ("기능 범위" 절 브리핑, 관점 칩 한 줄 UP-289), 다른 칩 줄 넘침 결정은 같은 파일 UX-112/UP-225 |
| 대화-답-꾸미기 · 리치-ui · moonlet-ui · chat_ui · check_ui · 템플릿 · card · stats · steps · actions · gallery · UP-292 · UP-293 · UX-286 | facts/owner-decisions.md ("기능 범위" 절, 대화 답 꾸미기 UP-292·UP-293) |
| 3절-해석 · 오버엔지니어링 · 범위-축소 · 줄이는-추천 · 집주인-요청 · UP-295 · LEADER-1024 · DV-1644 | principles/layer-rules.md ("집주인 요청·곧바로 쓸 것은 3절로 빼지 않는다"), facts/owner-decisions.md ("추천 짤 때 참고할 성향" 절) |
| 그리핀-목록 · 목록-미리보기 · 마지막-답 · 목록-대화-왕복 · UP-294 · UX-287 | facts/owner-decisions.md ("Claude Code 세션(그리핀)" 절, 목록 줄 미리보기 거절 UP-294) |
| 부동산-계산기 · realcalc · calcapi · 부동산계산기-api · api-한도 · 출처-표시 · MOONLET_REALCALC_API_KEY · DV-1666 | facts/investigations.md ("부동산계산기 API" 절), 키 저장소 자체는 같은 파일 "맥 전체 비밀 토큰 저장소" 절 |
| 비밀-저장소 · vault · ~/.secrets · UP-214 · UP-215 · UP-219 · AR-38 | facts/owner-decisions.md ("운영 설정" 절), facts/investigations.md ("맥 전체 비밀 토큰 저장소" 절) |
| 전체-묶음 · 생활-묶음 · 결과-화면 · 역할-스위치 · Captain-만 · UP-296 · UP-297 · UP-298 · LEADER-1031 · LEADER-1032 | facts/owner-decisions.md ("기능 범위" 절, 부동산 계산기 메뉴) |
| 새-기사-표시 · N-뱃지 · 하단-탭-뱃지 · 해외-기사 · 번역 · 구글-번역 · 읽기-화면 · UP-299 · UP-300 · LEADER-1033 · UX-298 · DV-1679 | facts/owner-decisions.md ("기능 범위" 절 브리핑, 새 기사 표시·해외 기사 번역) |
| 번역-비용 · 브리핑-비용 · 출력-토큰 · 회차-시간 · 본문-못-가져옴 · bloomberg · ft · hn · PR-808 · DV-1679 · 회차별-번역 · started_at · news_translation · news_translation_pairs · news-pairs · DV-2085 | facts/investigations.md ("브리핑 해외 기사 번역 비용(실측)" 절), 번역 방식 결정은 facts/owner-decisions.md (브리핑 UP-300, 지금 표시 방식은 기사 화면 절 번역 표시 UP-337) |
| 하단-막대 · 하단-탭 · 탭-순서 · PhoneTabsTest · 브리핑-탭 · 미디어-스튜디오 · LEADER-463 · LEADER-1033 · LEADER-1039 · UX-298 · PR-808 | facts/owner-decisions.md ("화면·디자인" 절 하단 막대) |
| 회선-끊김 · probe · action-rows · network-오류-가르기 · DV-1691 | facts/investigations.md ("이용 요약·오류 조사" 절, admin.cc/session 항목 아래) |
| release_queue · 낡은-목록 · 지금-배포 · 400 · 배포를-기다리는-변경이-없어요 · DV-1691 | facts/investigations.md ("이용 요약·오류 조사" 절, home/deploy 항목 아래) |
| 비용보다-moonlet-화면 · UP-300 · UP-284 · LEADER-1036 | facts/owner-decisions.md ("추천 짤 때 참고할 성향" 절), 결정 자체는 같은 파일 "기능 범위" 절 브리핑 |
| media · 미디어-도구 · media-kit · image-gen · shorts-factory · runpod · gpu-디스패처 · 예산-상한 · pod · serverless · nsfw · UP-302 · LEADER-1050 · LEADER-179 · AR-18 | facts/owner-decisions.md ("moonlet tf 운영" 절, 미디어 도구 레포와 RunPod 돈) |
| 뷰어 · 텍스트-뷰어 · 만화-뷰어 · 서재 · 뷰어-입구 · 드래그-앤-드롭 · 끌어다-놓기 · 입구-둘 · UP-303 · UP-262 · LEADER-1054 · LEADER-1055 · UX-304 | facts/owner-decisions.md (그리핀 절 아래 UP-262 "같은 일로 가는 메뉴" 항목의 하위 줄) |
| ideogram · ideogram-4 · comfyui · worker-comfyui · runpod · serverless · network-volume · 콜드-스타트 · delayTime · executionTime · xazolcsm19 · 템플릿-삭제 · rest.runpod.io · graphql · gpu-디스패처 · DV-1711 | facts/investigations.md ("미디어 도구 — RunPod Serverless로 Ideogram 4 돌리기" 절) |
| media-gpu · com.stella.media-gpu · gpu-디스패처 · media switch · ideogram · json-캡션 · safety-filter · runpodctl · RUNPOD_API_KEY · runpodkey · launchd · bootout · bootstrap-io-error · jre42azyxrhsph · xazolcsm19 · DV-1733 | facts/investigations.md ("미디어 도구 — 공용 GPU 디스패처 운영" 절) |
| ideogram · ideogram-4 · 라이선스 · 비상업 · non-commercial · 가중치 · hugging-face · 상업적-사용 · UP-305 · LEADER-1060 | facts/owner-decisions.md ("moonlet tf 운영" 절, Ideogram 4 가중치 라이선스) |
| 그리핀-샌드박스 · os-샌드박스 · sandbox-exec · 인젝션-방어 · 겹-샌드박스 · issue-819 · PR-840 · UP-304 · 편의-우선 | facts/owner-decisions.md ("추천 짤 때 참고할 성향" 절, 그리핀 샌드박스 줄) |
| 주식 · 주식-메뉴 · 토스증권 · toss-invest · 매수 · 매도 · 주문-취소 · 본인-확인 · 매도-자동-발송 · 사용자별-api-키 · 증권-키 · LEADER-1081 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴), API 동작은 facts/investigations.md ("토스증권 Open API" 절) |
| 주식-홈 · 요약-카드 · 오름-빨강 · 내림-파랑 · 등락-색 · 손익-색 · 소수점-매도 · 1주-단위 · 역할-스위치 · Captain · Crew · UP-313 · UP-314 · UP-315 · UP-316 · LEADER-1083 · UX-314 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴 "시안에서 고른 네 가지") |
| 주식-보안 · 본인-확인 · 휴대폰-지문 · 주문-비밀번호 · 원격-조종-거절 · 증권-키-암호화 · 맥-비밀-저장소 · MOONLET_STOCK_KEY · stock_credentials · 집주인-키-등록 · 운영-DB-예외 · UP-310 · UP-311 · UP-312 · AR-56 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴 "보안에서 고른 세 가지") |
| 주문용-휴대폰 · 휴대폰-등록 · 칩-증명 · 구글-재로그인 · 개조한-휴대폰 · 휴대폰-지문 · PC-주문 · 확인을-기다리는-주문 · 2분 · 휴대폰-알림 · 등록-입구 · 주식-홈-맨-위 · 진행-중-주문 · UP-317 · UP-318 · UP-319 · UP-320 · AR-57 · LEADER-1088 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴 "주문용 휴대폰에서 고른 네 가지") |
| 노바-위임장 · 전략-위임 · 노바-위임-칸 · 위임-철회 · 서명-대기 · 주식-노바 · UP-344 · LEADER-1143 · UX-334 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴 "노바 전략 위임장의 자리") |
| 위임장-실행 · 장중-30분 · 노바-자동-주문 · 위임장-한도 · 서버-검사기 · 토스-조건주문 · 토스-약관 · 자동-주문-허용 · UP-352 · LEADER-1149 · LEADER-1141 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴 "노바 전략 위임장의 실행 방식") |
| 주식-개편 · 지수-칸 · 비중-도넛 · 종목-차트 · 호가 · 투자자-동향 · 시장-화면 · 거래내역 · 예상-수수료 · 추세-그림-없음 · 주식-차트-선-색 · 빨강-파랑-선 · 구글-뉴스 · DART · DART_API_KEY · 공시 · 분기-실적 · SEC-EDGAR · 홈-⋮-메뉴 · UP-345 · UP-346 · UP-347 · UP-348 · UP-351 · LEADER-1142 · LEADER-1144 · UX-335 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴 "개편 시안에서 고른 네 가지") |
| 주식-개선 · 올해-손익 · 실현손익 · 양도세-추정 · 주문-정정 · 가격-정정 · 미체결-주문 · 가격-알림 · 손절가 · 자동-매도-아님 · 보유-종목-일정 · 일정-달력 · 전날-저녁-8시 · 미국-위임장 · 밤-체결-알림 · 방해-금지-모드 · UP-400 · UP-401 · UP-402 · UP-403 · UP-404 · LEADER-1354 · LEADER-1357 · UX-430 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴 "주식 개선 새 화면 다섯 곳") |
| 주식-AI-에이전트 · AI-리포트 · 아침-정리 · 9시-브리핑 · 보유-종목-브리핑 · 찬반-토론 · 사자-팔자 · 토론-결론-카드 · 관심-종목 · 관심-10개 · 휴장-다음-날 · 쉬는-날-알림 · AI-사용량 · UP-405 · UP-406 · UP-407 · UP-408 · LEADER-1356 · LEADER-1359 · UX-431 | facts/owner-decisions.md ("기능 범위" 절, 주식 메뉴 "주식 AI 에이전트 2건") |
| 출근-알림 · 아침-알림 · 홈-오늘-카드 · 오늘-꼭-알-것 · 버스 · 버스-줄 · 날씨 · 기온 · 평일-8시10분 · 주말-공휴일 · android-알림 · 집주인-홈만 · 가족-홈 · 공공데이터포털 · DATAGO_KEY · UP-396 · LEADER-1342 · LEADER-1346 · UX-423 | facts/owner-decisions.md ("기능 범위" 절, 평일 아침 출근 알림·홈 '오늘' 카드), 비밀 저장소는 같은 파일 "운영 설정" 절(UP-214) |
| 요리 · 요리-메뉴 · 장보기 · 레시피 · 레시피북 · recipe-book · qol · 인분 · 재료-양 · 모자란-재료 · 냉장고-사진 · 메뉴-추천 · 가족-공용-할-일 · 생활-묶음 · 역할-스위치 · UP-395 · LEADER-1343 · LEADER-1345 · UX-422 | facts/owner-decisions.md ("기능 범위" 절, 요리·장보기 도우미) |
| 생일 · 기념일 · 음력 · 사람-챙기기 · 미리-알림 · 2주-전 · 3일-전 · 아침-9시 · 선물-후보 · 선물-예산 · 메시지-초안 · 말투 · 노바-입력 · 가족-각자-목록 · 생활-묶음 · 역할-스위치 · 홈-오늘-카드 · UP-397 · LEADER-1344 · UX-424 | facts/owner-decisions.md ("기능 범위" 절, 생일·기념일 미리 알림) |
| 토스-open-api · 토스증권-토큰 · token-revoked · 401 · 토큰-끊김 · clientOrderId · 멱등-키 · dvops-toss · probe · live-check · toss-guard · 토스-응답-칸 · v1.2.28 · KR_ETC · 집주인-키-등록 · stock_credentials · DV-1787 · DV-1795 | facts/investigations.md ("토스증권 Open API" 절) |
| market-indicators · 시장-지표 · 미국-지수-없음 · 국채 · candles · 봉-단위 · 분봉 · 일봉 · investor-trading · 투자자별-매매동향 · UX-335 | facts/investigations.md ("토스증권 Open API" 절, 시세 자료 한계) |
| chart-색-이름 · 선-색 · chart_1 · info-색-없음 · figure.py · Figures.kt · UX-335 | facts/investigations.md ("SDUI `chart` 노드의 선 색 이름" 절), 색 결정은 facts/owner-decisions.md 차트(UP-324) |
| sentry-이벤트-내용 · 비밀-누출 · sentry-leak-scan · 지역-변수 · 요청-본문 · 예외-문구 · ERROR-로그 · PR-879 · DV-1788 | facts/investigations.md ("Sentry(오류 모음 서비스)" 절 끝) |
| 서버-로그 · moonlet-server.log · 요청-줄 · 접근-줄 · access_log · uvicorn.access · rc_local · 요청-0줄 · 401-0줄 · 이용-기록-빈칸 · auth-codes · action-rows · owner-log · vpn-nodes · VPN-노드 · issue-886 · PR-887 · issue-833 · DV-881 · DV-1817 · DV-1820 | facts/investigations.md ("Moonlet 운영 환경 — 배포 판단 도구(dvops.py)" 절, moonlet-server 로그 줄) |
| 에뮬레이터 · android-shot · stockkey · dvops-android · 주식-지문 · 지문-등록 · 칩-증명 · 증명-사슬 · softwareEnforced · 504 · 가짜-토스 · 가짜-구글-로그인 · DV-1799 | facts/investigations.md ("Android 에뮬레이터 화면 캡처(android-shot.sh)" 절), 결정은 facts/owner-decisions.md 주식 메뉴(UP-311·UP-317) |
| turns · num_turns · 턴-수 · 응답-수 · 도구-호출-수 · 도구-묶어-부르기 · atis · dv1831_atis.py · DV-1831 | facts/investigations.md ("tf 엔진 동작 — 실행 지표의 턴 수(turns)" 절) |
| tf-observe · 실행-수 · 층-전체-실행 · run-기록 · 게이트-실행 · 한도-쉼 · engine-464 · DV-1874 · LEADER-1131 | facts/investigations.md ("tf 엔진 동작 — 층 전체 실행 수 재기(tf observe)" 절) |
| canvas · 캔버스 · 자유-드로잉 · 그리기-노드 · 손-그리기판 · 그림-누르기 · 도형-누르기 · chart · 차트-노드 · 차트-종류 · 차트-색 · 계열-색 · 색약 · 도넛 · 원-차트-목록 · 범례-자리 · 이름-두-줄 · 목록-원-아래 · UP-322 · UP-323 · UP-324 · UP-325 · UP-354 · LEADER-1152 · LEADER-1092 · LEADER-1096 · UX-317 · DV-1830 | facts/owner-decisions.md ("기능 범위" 절, 대화 답 꾸미기 아래 자유 드로잉 캔버스·차트) |
| 이미지-생성-스킬 · image-gen · 그리핀-기본-스킬 · dv-스킬 · 8장 · sfw · 비교-html · 앱-아이콘 · 디스패처-큐 · pod-직접-켜지-않기 · LEADER-1100 · DV-1845 · DV-1847 | facts/owner-decisions.md ("moonlet tf 운영" 절, 이미지 생성 스킬 사용 규칙) |
| 잔액-대조 · 장부 · ledger · media-gpu.log · 차이-경고 · 볼륨-저장-요금 · xazolcsm19 · rest.runpod.io · graphql · DV-1750 | facts/investigations.md ("미디어 도구 — 공용 GPU 디스패처 운영" 절, 잔액 대조 경고) |
| gpu-디스패처-멈춤 · 멈춤-알림 · gpu_watch · gpu-watch · heartbeat · dispatcher.json · PR-899 · DV-1843 | facts/investigations.md ("미디어 도구 — 공용 GPU 디스패처 운영" 절) |
| 브리핑-피드 · 왜-중요한지 · 한-줄 · 회차-머리글 · 지난-소식 · 읽은-기사 · 신규-맨-위 · lazy-loading · 새-소식-양 · 기준-점수-5점 · 본문-보관-14일 · UP-328 · UP-329 · UP-330 · UP-331 · LEADER-1101 · UX-320 | facts/owner-decisions.md ("기능 범위" 절 브리핑, 피드 보기) |
| 브리핑-기사-화면 · 웹뷰 · kcef · 데스크톱-앱-안-열기 · 원문-보기 · 번역-치환 · 노바-칸 · 두-칸 · 넓은-화면 · 시스템-웹뷰 · chromium · 기사-배치 · 노바-대화-링크 · 읽기-화면-자동-전환 · UP-287 · UP-337 · UP-338 · UP-339 · LEADER-987 · LEADER-1101 · UX-321 · DV-1855 | facts/owner-decisions.md ("기능 범위" 절 브리핑, 기사 화면) |
| 브리핑-ai-고르기 · 기사-모음-ai · 에이전트-고르기 · 모델-고르기 · 추론-노력 · 단계별-모델 · 에이전트-목록 · codex · kimi-code · grok · openrouter · opencode-뺌 · openrouter-시험-1달러 · claude-한도 · 한도-대신-에이전트 · UP-340 · UP-341 · UP-342 · LEADER-1101 · LEADER-1121 · UX-322 · DV-2021 | facts/owner-decisions.md ("기능 범위" 절 브리핑, 기사 모음 AI 고르기) |
| opencode-권한 · permission · ask · deny · 밖-폴더-읽기 · 답-없이-끝난-턴 · opencode-run · 헤드리스 · send-file · moonlet-files · filestore-sendable · issue-915 · PR-919 · DV-1883 | facts/investigations.md (그리핀 절, OpenCode 1.19.5 권한 값) |
| gpu-대기열 · 영상 · shorts-factory · comfyui · history · status_str · interrupt · wan-2.2 · realvis · 모델-다시-올리기 · 웜 · pod.sh · images-only-pod · 노드-반영 · 영상-비용 · 예상-시간 · DV-2235 | facts/investigations.md ("미디어 도구 — GPU 대기열로 영상 만들 때 ComfyUI·Pod 실측" 절) |
| lora-학습 · kohya · sd-scripts · sdxl · 학습-시간 · 스텝당-시간 · 4090 · secure · community · cuda-unknown-error · setsid · 묶음-term · accelerate · 고아-pod · orphan-delete · pod.sh · ssh-정보-10분 · DV-2236 | facts/investigations.md ("미디어 도구 — LoRA 학습 실측과 고아 Pod 원인" 절) |
| 홈-.git · vcs.home_skipped · 홈-건너뜀 · 결과-글로만-맡김 · 넘김-끊김 · tf-send · AU-89 · LN-307 · ST-156 · DV-4465 | facts/investigations.md ("tf 엔진 동작 — 모듈 홈 안의 별도 .git" 절), 같은 방향 결정은 facts/owner-decisions.md LEADER-984 |
| 롤플레이 · roleplay · 캐릭터-말투 · ~/workspace/roleplay · 롤플레이-노바 · grok-4.7 · 기본-노력 · 롤플레이-effort · UP-363 · UP-364 · UP-365 · UP-366 · LEADER-1210 · 롤플레이-카드 · 되풀이-소재 · LEADER-1213 · OOC · 진행-지시 · 지시-칸 · 대사-칸 · OOC-칩 · 포커스-토글 · UP-369 · LEADER-1222 · LEADER-1223 · UX-371 · 노바-쓰기-범위 · plays · rp.py · UP-371 · LEADER-1229 · 번역투 · 본보기 · 다듬기-단계 · UP-372 · LEADER-1234 · DV-5944 · 빠른-모델-다듬기 · grok-4.7-build-fast · 문체-다듬기 · UP-373 · DV-5950 · DV-6107 | facts/owner-decisions.md ("Claude Code 세션(그리핀)" 절, 그리핀 롤플레이) |
| tf-restart · execv · 같은-pid · launchd-plist · bootout · bootstrap · 시작-환경 · engine.restarting · CLAUDE_CODE_OAUTH_TOKEN · DV-7999 · LEADER-1273 | facts/investigations.md ("tf 엔진 동작 — tf restart는 시작 환경을 다시 읽지 않는다" 절), 장기 토큰 적용 자리는 "Moonlet 운영 환경 — Claude 로그인" 절 |
| 진행-안내-문장 · 메타-문장 · 캐릭터-밖-문장 · 도구-앞-글 · grok-backend · rp-turn · AGENTS.md · DV-5508 · DV-5520 · LEADER-1213 | facts/investigations.md ("그리핀(ccengine) 세션 엔진 동작" 절, 롤플레이 진행 안내 문장 원인) |
| 노바-파일-보내기 · save_file · moonlet_share · outbox · 받기-링크 · /api/cc/file · html-보고서 · file-share · cc-live-share · PR-1016 · DV-10419 · LEADER-1304 | facts/investigations.md ("그리핀(ccengine) 세션 엔진 동작" 절, 노바 파일 보내기) |
| 노바-묶음-시험 · novatest_yeonmal · 시험-파일 · mk_bundle_files · files-check · nova-put · nova-clean · 맥미니에-만들기 · 작업-PC-대기 · find-10초 · DESKTOP-P6RCEVE · issue-1084 · DV-14469 | facts/investigations.md ("그리핀(ccengine) 세션 엔진 동작" 절, 노바 파일 보내기 바로 아래) |
| 음성-입력 · 받아쓰기 · 마이크 · whisper · stt · 맥미니-whisper · ChatComposer · 입력창-마이크 · UP-387 · UP-388 · LEADER-1305 · LEADER-1306 · UX-402 | facts/owner-decisions.md ("Claude Code 세션(그리핀)" 절, 그리핀 음성 입력) |
| openrouter-기본-모델 · opencode-기본-모델 · deepseek-chat · deepseek-v4.1-flash · claude-haiku-5.5 · 모델-교체 · 도구-안-부름 · 글만-쓰고-끝남 · issue-909 · UP-335 · LEADER-1114 · DV-1871 | facts/owner-decisions.md ("Claude Code 세션(그리핀)" 절, OpenRouter 기본 모델) |

## 층별 파일
- principles/: layer-rules.md
- facts/: owner-decisions.md, investigations.md
- archive/: compact로 facts에서 빠진 원문
  - 2026-11-04-github-ssh-detail.md (GitHub SSH 조사 과정, ST-48)
  - 2026-11-06-artifact-quota-detail.md (artifact quota 조사 과정, ST-147)
  - 2026-11-18-compact-ST-200.md (그리핀 쓰기 게이트·서버 로그 시각·노바 버튼·그리핀 두 벌 관리)
  - 2026-11-25-compact-ST-283.md (사용량·백그라운드 명령·IME·Cloudflare·client_error·net_route·재지적 교훈 등)
- raw/: 들어온 기록 그대로. 이름이 `<날짜>-ST-<번호>-<주제>.md`라 목록을 따로 적지 않는다 — 번호·근거 티켓으로 Glob·Grep한다.
