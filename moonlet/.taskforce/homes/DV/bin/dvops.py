"""DV의 반복 운영 일을 한 번에 하는 고정 스크립트 — DV-179(LEADER-253, 층 규칙 4절).

Claude가 여러 턴에 걸쳐 하던 정해진 순서를 명령 하나로 줄인다. 판단은 하지 않고, 결과를 출력하고 종료 코드로 알린다.
  release-signing <트리> keygen|pubkey|check [DesktopUpdater.kt] — issue #826 데스크톱 업데이트 서명 키(공개 키만 찍음)
  screens add|now|gate|list|mark|base …  — DV-5945 화면 검증 장부(머지된 화면 변경을 모아 따로 검증), bin/dvops_screens.py 머리말
  dictation-bench <트리> <out.json> [모델…] — DV-10457 받아쓰기 한국어 정확도·지연(say 합성음, bin/dictation_bench.py)
  slot take <ID> | slot free <ID>       — 개발 자리(work/dev.slot1~6) 잡기·풀기. take: 0 잡음(경로 출력) · 2 모두 참(주인 출력)
  lock take <server|release> <ID> | lock free <server|release> <ID>
                                         — 잠금 잡기·풀기. take: 0 잡음 · 2 다른 실행이 잡고 있음(주인 출력)
  server-deploy <ID> <PR 번호>            — 서버 잠금 → 배포 클론 pull --ff-only → 재시작 → /health → 머지 커밋 포함 확인
                                           → pull 전..HEAD에 엔진 경로 변경이 있으면 도는 턴이 빌 때까지 6분 기다려 세션 엔진 재시작(DV-878) → 잠금 풀기
                                           0 반영됨(또는 다른 실행의 반영에 포함) · 3 남음(다른 실행이 반영 중) · 1 실패(출력이 에러 원문)
                                           · 4 서버는 반영, 엔진은 턴이 돌아 재시작 남음(출력의 `cc-restart <커밋>`을 다시 — 끊지 않는다)
  release-due <ID>                       — 앱 배포 묶기 끝 확인. 0 배포할 것 있음(앱·클라이언트 커밋과 화면 파일 출력) · 10 넘김·대기 · 11 배포할 변경 없음
                                           기준(DV-261): 다른 개발 티켓이 줄에 없고 마지막 클라이언트 머지 뒤 30분 조용할 때만 0(3시간 묵으면 무조건 0)
                                           보류 PR이 실린 앱은 빼고 본다(다 빠지면 10 "앱 배포 보류: …", 3시간 강제 배포보다 먼저 — AR-37)
  release-gate                           — 타이머 release-batch의 [gates]. release-due가 0이면 1(claude가 배포), 아니면 0(claude 없이 끝)
                                           내 티켓이 띄운 배포가 있으면 1(이어 봄) · 다른 티켓의 배포가 돌면 0(다시 시작 안 함)
  release-run <ID> <android|desktop> <스크립트 인자...>
                                         — 배포 스크립트를 실행과 떨어진 프로세스로 띄우고 9분까지 기다림(DV-566). 이미 띄웠으면 다시 안 띄우고 기다림.
                                           종료 = 스크립트 종료(0·1·3·4) · 20 아직 진행 중(같은 명령 다시) · 1 문구가 앞 버전과 같음/프로세스 사라짐
                                           상태·로그는 work/release-run/<ID>-<앱>.{json,log,rc}
  release-prep <ID>                      — 앱 배포 2)~4): 작업본 main·깨끗 확인 → ff-only → 비밀 symlink(내용 안 읽음) → 전 값 tmp/rel-<ID>.json
                                           0 준비됨(HEAD·versionName 출력, 보류된 앱은 "[앱 배포 보류] <앱>" 줄) · 1 실패(게시된 version_code보다 낮으면
                                           release-catchup 안내) · 3 변경 있는 앱이 모두 보류(멈춤, 실패 아님)
  release-hold add <PR> <근거ID> "<이유>" | lift <PR> <ID> | list
                                         — 배포 보류(AR-37): 사람이 고치거나 되돌리라고 한 PR이 실린 앱은 배포하지 않는다(~/srv/moonlet/locks/release-holds.json)
  release-hold-check <ID> [--app android|desktop|windows ...] [--range A..B]
                                         — 게시 직전 확인(배포 스크립트 --precheck). 0 통과 · 3 멈춤(마지막 배포..HEAD에 보류 PR, 또는 <ID>에 tf cancel 요청)
  release-catchup <android|desktop|windows> — 끊긴 실행이 게시만 하고 커밋을 못 넣었을 때(DV-199·DV-392), 그 버전 파일을 게시된 값으로 맞춘다.
                                           새 빌드·게시는 없음 — 이어서 커밋·PR은 평소 버전 PR 절차대로
  ※ 앱(배포 단위)은 android · desktop(macOS, 릴리스 플랫폼 desktop) · windows(릴리스 플랫폼 windows). Mac·Windows는 같은 코드를
    버전 파일을 따로 두고 게시한다(LEADER-551, DV-525): client/apps/desktop/version.properties · version-windows.properties
  result-check <ID> <결과 파일>          — DV-1713: done 전에 '확인 못 함' 줄마다 '맡김: <열린 티켓 ID>' 또는 '볼 수 없음: <이유>'인지. 0 통과 · 1 빠진 줄
  release-state [파일]                  — releases/{android,desktop,windows}/latest.json의 version_code·version_name(파일로도 저장)
  release-wait <플랫폼> <기준 version_code> <초> — DV-1550: latest.json version_code가 기준보다 오를 때까지 10분마다 봄(tf await용). 0 오름 · 1 시간 끝
  screen-check <ID> [기기] [auto|live|last] — 그리핀 화면 보기(LEADER-1029) 서버 쪽: /screen/devices(moonlet-rc 로컬 창구), mode를 주면
                                           스킬처럼 화면 하나 받아 사진·트리를 work/screen-<ID>/에. 0 됨 · 2 기기 없음 · 1 실패(DV-1671)
  realcalc-probe [slug]                  — DV-1677: 작업본 server/에서 부동산계산기 API를 로그인 없이 한 번(기본 loan, 키 값 안 찍음, bin/realcalc_probe.py). 0 성공 · 1 실패
  calc-wait <초>                         — DV-1677: 부동산 계산기 '계산하기' 동작이 생길 때까지 10분마다 봄(tf await용). 생기면 calc 기록·로그 realcalc 줄. 0 생김 · 1 시간 끝
  stock-open [selftest]                  — DV-1863: 키 있는 사람이 주식 화면을 처음 열었나 한 번 봄(waits용, 값 안 찍음). 0 열고 15분 지남·500대 · 1 아직
  stock-seen <KST 시각> <화면...>         — DV-2892: 그 뒤 주식 화면들이 모두 열렸나 + 주식 로거 경고 줄(waits용, 읽기만). 0 모두 · 1 아직
  screens-seen <KST 시각> <최소 versionCode> <화면...> — DV-14010: 그 뒤 그 버전 이상 기기가 화면들을 모두 열었나 + home/all→home 튕김 수(waits용, 읽기만). 0 모두 · 1 아직
  mandate-check                          — DV-2613: 노바 위임장 서명·첫 위임장 주문이 토스로 나갔나 한 번 봄(운영 DB 읽기만, 값 안 찍음). 0 주문 생김·서명된 것 끝남 · 1 아직
  screen-wait <초> [기기 수=1]         — live hello를 보낸 기기가 그 수가 될 때까지 10분마다 봄(tf await용). 0 됨 · 1 시간 끝
  release-files                          — releases/ 아래 모든 파일의 이름·크기(바이트). 배포 파일 크기 확인용(읽기 전용)
  sls-bench <하위 명령>                  — DV-1711 RunPod Serverless 실측(일회성). 하위 명령·예산 확인은 work/sls-DV-1711/bench.py 머리말
  dl-speed <url> [max_time초]            — curl로 받아 버리고 걸린 시간·속도를 잰다(읽기 전용, 다운로드 속도 조사용). max_time 주면 그때 끊고 받은 양만 본다
  net-quality                            — macOS networkQuality로 집 회선 업로드·다운로드 대역폭을 잰다(읽기 전용)
  curl-timing <url> [--resolve host:port:ip] — DNS·TCP 연결·TLS·TTFB(첫 바이트)·전체 시간을 단계별로 나눠 본다(읽기 전용). DV-485
                                           --resolve는 DNS 기록 없이 그 IP 경로(tailnet 등)로 잰다(DV-617)
  dump-dom <url> <out_path>            — Chrome 헤드리스로 연 DOM을 저장(curl이 Cloudflare 봇 확인에 막힐 때, 읽기 전용). DV-1666
  realcalc-docs <out_dir>              — 부동산계산기 API 문서 43쪽을 <slug>.html로(이미 받은 것은 건너뜀). DV-1666
  realcalc-spec <docs_dir> <out.json>  — 받은 문서에서 엔드포인트별 파라미터·예시·응답 모양을 JSON으로
  realcalc-register <ID> <email> <서비스명> — 영구 키 등록(비밀번호 자동 생성) → 저장소 MOONLET_REALCALC_API_KEY·REALCALC_CONSOLE_PASSWORD(값 안 찍음)
                                           0 됨 · 1 실패 · 2 이미 키 있음(다시 안 함)
  realcalc-samples <spec.json> <out_dir> — 문서 예시 요청으로 41종을 한 번씩 호출, 응답·모양(_shapes.json) 저장(받은 것은 다시 안 부름)
  realcalc-md <spec.json> <_shapes.json> <out.md> — 위 두 결과로 41종 정리 마크다운(공통에서 벗어나는 것 따로)
  realcalc-call <slug> <form.json> <out> — 저장소 키로 계산 API 한 번 호출, 응답을 out에(키는 <KEY>로 가림)
  headers <url> [JSON 본문]           — 응답 헤더만(Accept-Encoding: gzip, br — 압축되는지, 읽기 전용). 본문을 주면 POST. DV-615
  fetch <url> <out_path>               — curl로 받아 내 홈 밑 out_path에 저장(조사용, 운영 파일은 안 건드림)
  env-names <접두>                       — 내 실행 환경에서 <접두>로 시작하는 변수 이름만(값은 안 찍음). 시험 게시가 운영 경로로 새지 않는지 볼 때
  local-get </경로> [body]               — DV-1828: 운영 서버(127.0.0.1:8790만) GET 확인 — 상태·종류·바이트, /health·body면 본문. 0 400 미만 · 1 그 밖
  path-mtime <경로...>                — 경로들의 수정 시각·크기(읽기 전용). 설정 파일이 언제 바뀌었는지 조사용
  tidy-run [--notify]                    — DV-14187: 파일 노바 주간 정리안을 운영 서버에서 한 번 만들기(로컬 창구 POST /files/tidy/run,
                                           토큰은 moonlet-rc가 읽음). 기본 알림 없음 — --notify는 운영에서 한 번만(UX-435 6절). 정리안 id 출력
  files-read <op> ['<args JSON>']        — DV-14474: 파일 노바 읽기 도구 한 번(로컬 창구 POST /files/<op>, 읽기 op만:
                                           read_scope·list_dir·stat·inspect·read·archive_list·archive_read·zip_check)
  cf-metrics                             — cloudflared 로컬 진단(127.0.0.1:20241/metrics) 그대로 찍기(읽기 전용)
  vault-precheck                         — 맥 전체 비밀 저장소(DV-535) 전 확인: fdesetup status · ~/.secrets 등 후보 경로 · secret 명령 유무(읽기 전용)
  vault-link                             — ~/.local/bin/secret → 배포 클론 scripts/secret 연결 + secret list를 두 python으로(값 안 찍음)
  vault-migrate-jwt <ID>                 — UP-219 답 B(DV-559): server.env의 MOONLET_JWT_SECRET을 그대로 복사해 저장소에도 넣음(값 안 찍음, 원본은 백업으로 둠)
                                           0 됨 · 1 .env에 줄 없음 · 2 저장소에 이미 다른 값 있음(사람 판단)
  vault-copy <ID> <원본 이름> <MOONLET_ 이름> — DV-1162: 저장소 안에서 값을 서버가 읽는 이름으로 그대로 복사(값 안 찍음).
                                           0 됨 · 1 원본 없음 · 2 대상에 이미 다른 값(손대지 않음)
  vault-new-key <ID> <MOONLET_ 이름> <설명> — DV-1792: 무작위 32바이트 열쇠를 새로 넣음(값·마스크 안 찍음, 승인 티켓이 정한 이름만).
                                           0 넣음 · 1 확인 실패 · 2 이미 있음(손대지 않음)
  morning-sent <YYYY-MM-DD>              — DV-13622: 그날 출근 알림이 갔나(그날 줄·메시지 본문·기기별 전달, 읽기만, waits용). 0 감 · 1 아직
  morning-probe                          — DV-13622: 배포 클론 코드로 출근 알림 API 넷(버스·기온·예보·공휴일), 실패면 코드·까닭(키 값 없음)
  vault-from-keyfiles <ID> <이름> <칸> <파일…> — DV-13622: 스킬 .key 파일들의 `<칸>=` 값(모두 같아야)을 저장소에 넣음(값 안 찍음)
  vault-has <이름>                     — 배포 클론 서버의 읽기 길로 그 이름이 있는지만(값 안 찍음)
  vault-mix-check                        — DV-1834: 감사 기록의 앱 저장 + 이름·설명·수정 시각으로 섞인 흔적 보기(읽기 전용, 값·끝 4자 안 찍음)
  stock-check                            — DV-1793: 배포 클론 코드가 증권 열쇠로 가짜 값을 잠그고 푸나 + 주식 새 표 행 수(읽기 전용, 값 안 찍음)
  apk-certs <버전 코드>                   — DV-1799: 배포한 APK의 서명 인증서 지문(공개 값)·패키지 이름(읽기 전용)
  vault-verify-jwt                       — UP-219 답 B 확인(DV-559): 배포 클론 코드로 get_settings().jwt_secret이 저장소 값과 같은지(마스크만 찍음). 0 같음 · 1 다름
  startup-check <트리>                   — issue #818: <트리>(예 work/wt/issue-818)의 서버 시작 검사(config.startup_problems)를 운영 설정
                                           (배포 클론 server/.env + 비밀 저장소)으로 돌려 문제 목록만 찍음(값 안 찍음). 0 통과 · 1 시작 거부될 것
  lan-ip                                  —맥미니 LAN IP가 고정인지(읽기 전용). networksetup 서비스별 설정 방식 + ipconfig getifaddr·getpacket(DHCP면 임대 정보). DV-468
  dns-check <사설IP>                      — 공유기 DNS의 rebinding 보호 조사(읽기 전용, 바꾸지 않음). scutil --dns로 쓰는 DNS 서버를 찾아
                                           <사설IP>.sslip.io를 그 서버와 1.1.1.1에 물어 비교. DV-468
  cf-config                              — cloudflared 버전·launchd 서비스·프로세스·설정 파일 이름/크기/수정시각(내용은 안 읽음)·나가는 경로(읽기 전용). DV-485
  cf-set-protocol <http2|remove>         — config.yaml 맨 위에 protocol 줄을 넣거나 뺀다. 먼저 타임스탬프 백업을 만든다(내용은 그대로 옮기기만, 안 찍음). DV-490
  cf-restore <백업파일명>                 — ~/.cloudflared/ 안의 백업 파일을 config.yaml로 되돌린다(내용은 안 읽음). DV-490
  cf-restart                             — cloudflared launchd 서비스를 kickstart -k로 재시작(다섯 서비스 잠깐 끊김). DV-490
  cf-check-services                       — daehan·st·ssh·games·moonlet 다섯 호스트의 http_code·걸린 시간만(읽기 전용, 재시작 전후 비교용). DV-490
  cf-log-protocol                        — cloudflared 로그 마지막 300줄에서 protocol·quic·http2 들어간 줄만(읽기 전용, 실제 전송 방식 확인용). DV-490
  cf-trace <url>                         — /cdn-cgi/trace를 받아 colo·loc과 단계별 시간을 함께 찍는다(읽기 전용). 어느 Cloudflare 엣지로 붙는지 확인용. DV-496
  secret-link <이름> <대상 경로>          — 사람이 승인한 비밀만: ~/srv/moonlet/secrets/<이름> → 대상 symlink(내용 안 읽음, 있으면 안 건드림)
  release-verify <전 파일> android=<버전> desktop=<버전> windows=<버전>
                                         — 그 플랫폼 latest.json이 게시한 버전 파일과 같고 전 값보다 올랐는지. 0 맞음 · 1 다름. changes.jsonl에 그 버전 줄이 있는지도 찍는다(DV-1431)
  tf-check                               — tf 설치본이 main 최신인지(engine-upgrade --check · direct_url.json · ls-remote). 0 정상 · 1 문제
  windows-build-check <브랜치>            — windows-desktop.yml을 머지 전 브랜치에서 시험 빌드 → draft 릴리스 MSI 받기·크기 확인 → draft 지움
                                           (게시·알림 없음). 0 됨 · 1 실패. 워크플로를 고친 PR의 머지 전 확인(DV-525)
  windows-try <브랜치>                    — 위처럼 시험 빌드 → 집주인 PC가 MSI를 받아 설치 없이 풂(%LOCALAPPDATA%/MoonletTry/app)
                                           → draft 지움. 깔린 앱은 그대로. 배포 전 실제 창 확인용(DV-658). 0 풀림 · 1 실패
                                           띄우기: rc ps로 APPDATA를 따로 줘서(깔린 앱과 한 번에 하나 잠금이 안 부딪힘) 그 Moonlet.exe 실행
  desktop-shot <ID> [창 제목 일부="Moonlet —"] — 집주인 PC의 실제 Moonlet 창을 앞으로 → 전체 화면 PNG → 원래 창 되돌림(DV-827, 실기기 확인).
                                           → work/desk-<ID>/<시각>.png. 0 찍음 · 2 지금 못 찍음(꺼짐·허용 꺼짐·사람이 2분 안에 씀) · 1 실패
                                           화면 이동·창 크기는 안 바꾼다 — 필요하면 moonlet-rc 루프(moonlet-remote 스킬)로
  pc-idle-wait <초> [빈 초=600] [없을 창] [깔린 앱 최소 버전] — DV-1785: 집주인 PC가 조종 가능하고 그만큼 입력이 없을 때까지 1분마다 봄(tf await용, 읽기만). 0 빔 · 1 시간 끝
  artifacts-all                          — 조사용(읽기 전용): 레포 전체 artifact(이름 불문) 목록·용량 합계(DV-479)
  billing-storage                        — 조사용(읽기 전용): 계정 전체 Actions/Packages 공유 저장 사용량(청구 기준) — "user" 스코프 없으면 404(DV-479)
  run-fail-log <run id>                  — 조사용(읽기 전용): 그 GitHub Actions run의 실패한 job 로그 끝부분(DV-479)
  cc-install <ID>                        — Claude Code 세션 엔진(설계 AR-30) plist 설치 → launchctl bootstrap → /v1/health. 0 됨 · 1 실패
  cc-status                              — 세션 엔진 launchctl 상태 + /v1/health(읽기 전용). 0 떠 있음 · 1 꺼짐
  cc-screen <ID>                         — 운영 DB를 안 쓰는 임시 TestClient로 admin.cc 화면을 받아 서버가 실제 엔진을 보는지 확인(읽기 전용)
  release-screen-check [<플랫폼> <버전>]  — 배포 클론 코드로 '배포 상태'(home/deploy) 화면을 실제 releases/ 데이터로 그려 확인(로그인 흉내 없이 직접 호출, 읽기 전용, DV-534). 플랫폼·버전을 주면 버전 상세(home/releases/version, DV-1431)
  requests <시작> <끝>                    — 두 KST 시각('YYYY-MM-DD HH:MM:SS') 사이 서버가 받은 요청(시각·기기·대상·상태·ms, 읽기 전용). DV-480
  griffin-native <시작> <끝>              — 그 사이 그리핀 알파 대화 데이터 요청(native) 기기별 수·분당·0.2초 안 겹침·동작 수(읽기 전용). DV-783
  cc-repos                               — 엔진에 등록된 그리핀 레포 목록(id·이름·git 여부·경로, 읽기 전용)
  cc-repo-add <경로> [이름]              — 그리핀 레포 등록(엔진 POST /v1/repos, 이미 있으면 0). LEADER-559
                                           이름을 안 주면 symlink를 푼 진짜 폴더 이름이 된다(ikran-worker → worker, DV-536)
  cc-repo-del <id>                       — 그리핀 레포 등록 지우기(열린 세션이 있으면 엔진이 거절)
  cc-events <세션 id> [개수=60]         — 엔진 API로 그 세션의 최근 이벤트를 시각(KST)·종류·짧은 내용으로(읽기 전용, 토큰은 안 찍음). DV-480
  cc-sizes <ID> <세션 id>               — AR-41 응답 크기 전후: 대화(30개·전부)·레포 목록·보관함을 렌더러 20 · 21 처음 · 21 have로 다시(읽기 전용, cc-screen과 같은 임시 TestClient)
  tf-ui-pads <티켓 ID> — DV-1886: 배포 클론 코드로 그 티켓 스레드의 UI 블록(차트·카드) padding을 찍는다(읽기 전용)
  cc-links <ID> <세션 id> <server 폴더> [렌더러=25] — DV-699: 그 대화를 그 폴더 코드 + 실제 tf board로 그려 글 속 tf 번호 링크 수·링크 안 된 번호(읽기 전용)
  ui-sizes ['YYYY-MM-DD HH:MM']      — 서버 로그 'ui 화면 크기'(AR-41) route·렌더러별 수·full·sent 중앙값·최대·build_ms(읽기 전용, DV-615)
  cc-counts                             — 엔진 DB(읽기 전용) 세션 수(상태·backend별)와 이벤트가 200·600개를 넘는 세션 수(DV-615)
  cc-busy [backend]                     — (backend를 주면 그것만, 0 빔 · 1 도는 중 — waits add용) 업데이트 대기가 세는 '도는 대화'(backend별 running·queued × 소속)를 운영 엔진에 묻는다(읽기 전용, LEADER-916)
  cc-purge-session <세션 id>        — 엔진 DB에서 그 세션 하나(와 턴·이벤트·질문)만 지운다(API에 삭제가 없어서, 시험 뒤 목록 청소용)
  cc-live-nova <ID> "<질문>" [에이전트] — DV-1212: 운영 엔진에 진짜 노바(배포 클론 그리핀 팩) 한 턴 → 질문·도구·답을 찍고 그 대화를 지운다. 0 답 있음 · 1 없음. 에이전트(codex·grok 등, DV-1240)를 주면 그것으로
  nova-ask <ID> <대상> "<질문>"          — DV-3745: 운영 엔진 진짜 노바(그 대상 팩, 예 stock:005930) 한 턴 → 질문·도구·답 찍고 지움. 0 답 있음 · 1 없음
  nova-chat <ID> <대상> "<말1>" "<말2>"… — DV-14188: 운영 엔진 진짜 노바 한 대화에서 여러 턴(계획 → 확인 말) → 턴마다 도구·결과·답 찍고 지움
  nova-tf-try <ID> <대상>              — DV-3745: 운영 엔진 진짜 노바(그 대상 팩)로 tf 창구 확인 규칙 — 초안 먼저 → "응" 뒤 send → cancel → 대화 지움. 0 셋 다 됨 · 1 아님
  news-config-try <ID> <트리>         — DV-1484: <트리> 코드로 띄운 임시 엔진(운영 구성 사본)에서 진짜 노바 브리핑 홈과 요청→초안→"그렇게 해" → update_config 기록 한 줄을 찍고 끔. 0 기록 생김 · 1 아님
  news-nova <ID> "<질문>" [이슈 id|news] — DV-1522: 운영 엔진에 진짜 기사 토론 노바(배포 클론 news.article 팩 + 운영 DB 읽기 전용 기사 맥락) 한 턴 → 답 찍고 지움. 0 답 있음 · 1 없음
                                           news = 브리핑 구성 노바. 하네스는 서버 nova.harness 그대로(우회 없음, DV-1564)
  device-versions <YYYY-MM-DD> [대상 like=%] — DV-1564: 그날 이용 기록을 기기·플랫폼·version_code·대상·종류별 처음·마지막 시각·수(읽기 전용)
  news-seen <사람 id> <YYYY-MM-DD>       — DV-1564: 그날 읽은 소식이 서버 코드의 마지막 회차 피드에서 '이미 본 소식'인지(운영 DB 읽기 전용). 0 맞음 · 1 어긋남
  nova-sessions [대상 like=%]           — DV-1564: 엔진 DB(읽기 전용) 노바 대화별 대상·만든 시각·상태·턴 수·턴 상태·마지막 오류
  cc-live-tfmod <ID> "<질문>" [모듈=/Leader] — DV-1258: 운영 엔진에 tf 모듈 대화(tf_module, 그 홈 MODULE.md 프롬프트) 한 턴 → 답 찍고 지움. 0 답 있음 · 1 없음
  cc-bootout                             — 세션 엔진 launchd 서비스 내림(설치 실패 때 되돌리기)
  cc-live-once-notify <ID> [claude|codex|codex-now] — DV-697(-now: 예약 없이 그 backend가 바로 알림): 진짜 세션이 '1분 뒤 농담 알림' 한 번짜리 예약을 걸고 → 한 번만 돌고(1분 더 봄) →
                                           moonlet-notify 푸시가 서버 로그에 sent인지(받는 사람은 집주인뿐) → 정리. 0 됨 · 1 다름
  cc-live-regen <ID>                     — LEADER-641: 진짜 claude로 [다시 받기](앞 답에서 fork → 새 ID → 다음 턴이 그 ID를 잇는지). 0 됨 · 1 다름
  cc-live-test <ID>                      — 설치한 엔진으로 진짜 claude 세션 한 번(설계 15.3): 시험 레포 등록→세션→이어 말하기→중지→끝내기→정리. 0 됨 · 1 실패
  cc-live-video <ID>                     — LEADER-549: 큰 동영상·사진을 앱처럼 8MB 조각으로 맡겨 새 세션에 붙이고, 업로드 폴더 도착(크기·sha256)과
                                           Claude가 "(Moonlet 안내)" 경로를 받았는지 + 500MB 넘는 size 413 거절을 본다. 시험 레포·세션은 지움. 0 통과
  cc-restart <이전 배포 클론 커밋>         — 설계 6.2(UP-188): <이전>..HEAD에 엔진 경로 변경이 있으면 턴이 빌 때까지 7분까지 기다려 엔진 재시작 → /v1/health
                                           끝까지 턴이 돌면 끊지 않고 4(재시작 남음, 같은 명령 다시 — DV-878)
                                           (도구 한도가 10분이라 백그라운드로 돌리면 실행이 끝날 때 같이 죽는다 — 먼저 cc-wait-idle로 나눠 기다린다, DV-536)
  cc-wait-idle <초>                      — 도는 턴이 빌 때까지 최대 <초> 기다림(15초 간격). 0 빔 · 1 시간 끝
  svc-age                                — 배포 클론에서 도는 launchd 서비스(server·ccengine·lanproxy) pid·시작 시각 vs 마지막 pull,
                                           시작 뒤 바뀐 파일 수(엔진은 엔진 경로만). 0 모두 최신 · 1 옛 코드로 도는 것 있음(읽기 전용, DV-878)
  cc-live-openrouter <ID>              — DV-443: 운영 엔진으로 진짜 OpenRouter 세션 두 턴(usage·비용·기록) → 끝내기·지우기. 0 됨 · 1 다름
  cc-live-defaults <ID> <claude|codex|kimi|grok…> — LEADER-708: 운영 엔진으로 에이전트마다 '기본' 세션 한 턴 → 배포 클론 코드로 그린 칩·시트 글과
                                           그 세션의 CLI 기록(실제 모델·노력)을 나란히 → 정리. 0 됨 · 1 실패
  cc-live-grokchip <ID>                 — DV-5464: 운영 엔진 grok 모델·노력 칩 실측(레포 git config × 칩 기본/고름/PATCH → summary.json 실제 값·칩 시트) → 정리
  defaults …                            — DV-763: 에이전트 CLI '기본' 모델·노력이 실제로 무엇인지 실측(bin/dvops_defaults.py 머리말)
  cli-help <codex|grok|kimi|opencode> [하위…] — DV-1234: 에이전트 CLI --help(읽기 전용, 도구 끄기 옵션 확인). `grok models`는 모델 목록
  rp-refine <입력> <출력> <모델> <노력>   — DV-5950: 롤플레이 답을 grok 다듬기 호출(도구 없음)에 넣어 시간·비용·전후 글·대사 같은지(bin/dvops_rprefine.py)
  grok-effort <모델> <노력>              — DV-5464: 빈 임시 폴더에서 grok 한 턴(도구 없음) → 실제 model·effort(summary.json)
  pycheck <파일.py…>                    — DV-2134: 문법 확인(python3 -m py_compile 대신, .pyc 안 씀). 0 모두 됨 · 1 하나라도 실패
  cli-wait <기준 버전> [최대 초] [간격 초] — DV-1467: claude --version이 기준보다 오를 때까지(0 오름 · 1 아직, bin/dvops_cliwait.py)
  waits add|list|sweep|await-kill …     — DV-1848: 며칠 기다리는 조건을 실행 자리 없이(아래 *-wait는 초를 0으로 주면 한 번 보고 끝, bin/dvops_waits.py 머리말)
  issue-wait <번호|engine:번호> <최대 초> [간격 초] — DV-1467: Moonlet(engine:은 엔진 레포) issue가 닫힐 때까지(0 닫힘 · 1 아직)
  prompt-sug <ID> <on|off|eof>          — DV-1428: claude --prompt-suggestions 실측(임시 폴더 4턴, eof = 결과 줄에 stdin 닫기, bin/dvops_promptsug.py)
  rp test|sync|diff|pull|live|report …          — DV-5474: 롤플레이 레포 ~/workspace/roleplay 옮기기·시험·실측(bin/dvops_rp.py 머리말)
  figure table|judge|nova|griffin|tfmod — DV-1878: 대화 답 그림(canvas) 글자와 면의 대비(bin/dvops_figure.py)
  nova-probe <ID> <codex|grok|kimi|opencode> — DV-1240: 노바 잠금 꼴로 진짜 CLI 한 턴 → 셸·쓰기·밖 읽기·레포 규칙이 실행 전에 막히나(bin/dvops_novaprobe.py)
  mcp-probe …                           — DV-618: grok·codex·opencode가 세션별 MCP·스킬을 받는지 실측(bin/dvops_mcpprobe.py 머리말)
  gatelog report|selftest               — 타이머 게이트가 돈 시각 기록·30분 넘게 늦음 알림(bin/dvops_gatelog.py, DV-1874)
  claude-token status|gate|loaded|engine-check|reload … — DV-7630: tf 엔진 1년 토큰(시작 스크립트·재시작·만료 알림), bin/dvops_ctoken.py 머리말
  past <epoch 초>                      — DV-1467: 그 시각이 지났나(waits add용). 0 지남 · 1 아직
  gh-closed <owner/repo> <issue 번호>     — DV-6912: GitHub issue가 닫혔나(waits add용, 읽기만). 0 닫힘(이유 출력) · 1 아직·조회 실패
  sug-probe <ID> [트리]                  — DV-1467: 임시 엔진 + claude 래퍼로 결과·추천·stdin 닫힌 시각 기록(bin/dvops_sugprobe.py)
  cc-live-suggest <ID>                  — DV-1467: 운영 엔진 진짜 세션의 입력어 추천 → 앱 대화 데이터 저장 → 그 글 보내기 → 정리(bin/dvops_livesug.py)
  cc-live-bang <ID> <backend…>         — LEADER-740: 운영 엔진 진짜 세션에서 `! ls`·`!false`·`! sleep 600`+중지 → 다음 턴이 ls 결과를 아나 → 정리(bin/dvops_bang.py)
  cc-live-backend <ID> grok|bash|codex|opencode — DV-453·471·470: 운영 엔진으로 진짜 세션 두 턴(launchd에서 CLI 찾기·이어 하기, codex·opencode는 [받기] 경로도) → 정리. 0 됨 · 1 다름
  cc-live-schedule <ID> <backend…>     — LEADER-701: 운영 엔진에 backend마다 시험 예약(앱 API) → [지금 한 번] → 그 backend 세션이 README 첫 줄을 답하나 → 예약·세션·레포 정리. 0 모두 됨 · 1 하나라도 다름
  image gen|wait|fetch <ID> …           — DV-1845(LEADER-1100): 이미지 생성(sfw, 티켓당 8장, 디스패처 큐만. bin/dvops_image.py 머리말, image-gen 스킬)
  media …                              — DV-1710(AR-55): 미디어 도구 RunPod REST→GraphQL 대체 시험·확인(하위 명령은 bin/dvops_media.py 머리말)
  lan …                                — DV-486(AR-36): LAN 프록시 Caddy·DNS A 기록·속도 재기(하위 명령은 bin/dvops_lan.py 머리말)
  codex …                              — DV-471: Codex 설치·헤드리스 실측(하위 명령은 bin/dvops_codex.py 머리말)
  cc-live-bg <ID>                      — DV-466(AR-35): 운영 엔진으로 진짜 claude에 백그라운드 sleep 900 → 답 끝 상태 → [멈추기]가 stop_task로 먹는지 → 정리
  cc-live-share <ID>                — DV-10419: 운영 엔진 시험 노바 대화로 save_file 한 턴 → 엔진·서버 /api/cc/file(서명 링크) 실제 받기 → 정리(bin/dvops_shareprobe.py)
  cc-live-p3 <ID>                   — 엔진 P3 확인(설계 15.3): 진짜 claude로 파일 올림 → 읽고 결과 파일 씀 → /file로 받아 비교(승인 카드 없어야). 0 됨 · 1 다름
  cc-live-context <ID>                 — DV-429: 진짜 claude 세 턴(읽기→/compact→읽기)의 턴 끝 컨텍스트 값·남은 %. 0 값 있음 · 1 없음
  cc-live-p2 <ID>                      — 엔진 P2 확인(설계 15.3): 진짜 claude로 `.claude/` 쓰기 → 승인 카드 허용·거부 + ask_choice + PATCH. 0 됨 · 1 다름
  capture <ID> <첨부 sha256:…> <이름.html> [폭=900]
                                         — 시안 HTML 첨부를 받아 Chrome headless로 전체 PNG(2배) → work/cap-<ID>/<이름>.png
                                           점검(bin/capture-tail.html): id 겹침·SVG 글자 겹침·폭 넘침·한글 글꼴. 0 문제 없음 · 1 문제(JSON 출력)
                                           폰 폭 시안은 폭을 412로. 눈으로 보는 확인(Read로 PNG)은 Claude 몫.
  menu-visits <일수>                      — 최근 <일수>일 메뉴별 방문 수를 집주인·가족으로(읽기 전용, 세는 법은 usage_rollup과 같음, DV-659)
  visits-compare <작업 트리> <시작일A> <시작일B> [화면…] — DV-1597: 7일 창 두 개의 화면 방문 수를 운영 코드·고친 코드로(읽기 전용)
  usage-shape <작업 트리> <끝날> [bounces] — DV-1631: <작업 트리> 코드로 운영 DB(읽기 전용)의 `## 쓰는 모양` 단락(끝날까지 7일)을 찍는다 · bounces면 오가기 전부(DV-4387)
  usage-latest <YYYY-MM-DDTHH:MM:SS> [초=900] — DV-1631: 운영 latest.md가 그 시각 뒤 다시 쓰일 때까지 기다려 `## 쓰는 모양`을 찍는다
  screen-leaves <시작일> <끝일> <화면>     — DV-1597: 그 화면의 screen·screen_time 원본 수(detail·플랫폼)와 떠난 뒤 이어진 것(대화 시작·다른 화면·그냥 나가기)
  stay-buckets <시작일> <끝일> <화면>     — DV-4684: 그 화면 머문 시간 구간(1초 미만·1~5초·5초 이상)별 수·플랫폼·다음 화면, 요약 '열자마자 떠나는' 셈 비교
  push-ack <경계 KST 'YYYY-MM-DD HH:MM'> [전 일수=7] — DV-1036: 푸시 도착을 경계 전후로(읽기 전용). DB: 메시지 전달(deliveries)의
                                           기기·채널별 수·ack 비율·ack까지 초 p50·p95 · 로그: 종류(메시지 폴백·질문·작업 완료·지우기)별 결과 수·FCM 오류·줄 버림
                                           (로그엔 시각이 없어 재시작 구간을 메시지 id로 전후에 붙인다. 만료로 안 보낸 수는 메모리 카운터라 기록 없음)
  usage-errors <YYYY-MM-DD>              — 그날(KST) 앱 client_error 시각·서버 5xx/느린 요청·서버 재시작 시각(읽기 전용, 이용 기록 조사용)
  action-rows <시작일> <끝일> <화면 like> [detail like] — DV-1691: 그 화면의 이용 기록 행 전부를 시각순으로(상태·ms, 읽기 전용).
                                           날짜 대신 'YYYY-MM-DD HH:MM'(KST)을 주면 그 시각부터·까지
  legacy-calls <시작일> <끝일> [화면 like=admin.cc%] — DV-5189: 화면·동작·요청을 종류·detail·플랫폼·버전별 수·기기 수·처음·마지막으로(옛 길 걷기 판정, 읽기 전용)
  net-errors <시작일> <끝일> <화면…>       — DV-1827: 그 화면 network 오류를 낱개·60초 묶음·버전·회선 끊김·쓴 양으로(읽기 전용)
  usage-week <시작일> <끝일> [요청 like]   — 이용 요약 신호를 날짜별로(읽기 전용, DV-947): client_error 날짜·화면·종류·기기·버전별 수 ·
                                           서버 5xx 전부(행 전체) · [요청 like](예 'GET /api/cc/file%' · 'action admin.cc/session%' · 'screen home/all%')의 날짜별 수·5초/30초 넘는 수·최대 ms
  ms-pct <시작> <끝> [화면 like] [detail like] — 이용 기록 ms의 수·p50·p95·최대를 출처·종류·화면·detail·플랫폼별로(읽기 전용, DV-958). 시각 KST
  cc-time [n=3] [first=repos] [idle초=0] — DV-1079: 운영 엔진 repos·backends·sessions 응답 ms를 n번씩(first를 맨 먼저) + 레포마다 git rev-parse ms(읽기 전용)
  log-ms-pct <new|state|git> ["YYYY-MM-DD HH:MM" 이후] [detail] — 서버 로그 `cc 시간 <종류>` 줄의 단계 합 ms 수·p50·p95·최대(읽기 전용, DV-958)
  griffin-usage <시작일> <끝일>            — 그리핀(admin.cc) 사용 모양을 원본 이벤트로(DV-537, LEADER-560, 읽기 전용, 날짜는 YYYY-MM-DD KST).
                                           세션당 send(턴) 수 분포 · 권한 카드 send→답 시간 p50·p95·안 답한 것 · admin.cc/new 방문→시작·이탈 ·
                                           upload 두 종류(성공·실패) · 같은 동작 3초 안 재시도 의심. 엔진 DB(cc_turns·cc_asks) + moonlet.db(usage_events)
  net-route-rows <KST시각> [플랫폼]        — net_route 줄을 하나씩 시각순으로(읽기 전용, DV-665)
  net-route [KST시각] [대기초]            — 앱 net_route 요약: 기기별 LAN probe 성공 비율·경로별 왕복 ms 중앙값(읽기 전용, LEADER-503 판정용). 대기초를 주면 그만큼(초) 20초마다 다시 보다가 새 줄이 생기면 멈춤
  vpn-nodes [초]                         — DV-1817: VPN 노드 수·켜짐·붙은 적·마지막 시각만(DB 읽기 전용, 이름·주소 안 읽음).
                                           초를 주면 붙은 노드가 생길 때까지 10분마다(tf await용). 0 붙은 적 있음 · 1 없음
  auth-codes 'YYYY-MM-DD HH:MM'(KST)     — DV-1817: 그 뒤 서버 요청 상태 코드별 수와 401 목록(이용 기록, 읽기 전용, 접근 로그 없이)
  log-wait <초> <정규식>                 — DV-1756: 서버 로그 전체에 정규식에 맞는 줄이 생길 때까지 10분마다 봄(tf await용). 0 생김 · 1 시간 끝
                                           (요청 줄은 issue #886 반영 전까지 안 남는다 — 앱 로그 줄에만 쓴다, DV-1817)
  owner-log [대상...]                 — 마지막 서버 재시작 뒤 화면 열기·동작·/api/claude/status(또는 준 target)의 상태별 횟수(이용 기록)와 WARNING·ERROR 줄(읽기 전용)
  flow-stall <작업 트리>                 — DV-1104: 이 층 board의 열린 흐름마다 멈춤 판정을 배포 클론 코드(예전)와 작업 트리 코드(새)로 비교(읽기 전용)
  tf-pause-try <작업 트리> <노드 id> "<이유>" [hold초=70]
                                         — DV-1253: 트리 서버 코드로 실제 tf 노드를 멈췄다 hold초 뒤 바로 다시 켬(state·summary·엔진 nodes 목록을 찍음)
  claude-quota                           — 배포 클론 코드로 Claude 사용량 계정 조회(UP-177)를 한 번 불러 운영에 보일 줄을 찍는다(토큰은 안 찍음)
  server-log-grep <정규식> [뒤 줄 수=25] [server|ccengine] — 서버(또는 그리핀 엔진) 로그 전체에서 맞는 줄과 그 뒤 몇 줄(traceback 확인용, 읽기 전용, DV-947)
  agent-usage                            — 배포 클론 코드로 'AI 사용량' 화면의 Codex·Kimi 한도와 CLI 버전을 한 번 계산해 찍는다(DV-1155, 읽기 전용, 업데이트 안 함)
  claude-login-probe [작업 트리|app] [login|setup-token] — 그 트리 서버 코드로 `claude auth login`(또는 setup-token, DV-14631)을 띄워 승인 URL·프롬프트 출력만 보고 코드 입력 전에 끊는다(DV-6314, 인증 안 바꿈, 쿼리 값은 길이만)
  claude-login-seen <KST 'YYYY-MM-DD HH:MM'> — DV-6320: 그 뒤 앱 Claude 다시 로그인(코드 넣기·시작 실패)이 있었나(waits용, 읽기만). 0 있음 · 1 아직
  claude-log                             — 재시작 경계 없이 로그 전체에서 "사용량" 포함 WARNING/ERROR를 찾는다(DV-366, 읽기 전용)
  sentry-test <작업 트리> <Sentry 프로젝트> <DSN 금고 이름> [environment=dev] [이름표]
                                         — DV-1157: 그 트리 server/의 crash_report로 시험 에러를 보내고 Sentry API로 도착 확인(값은 안 찍음)
                                           이름표를 주면 그 이름표로 새 Sentry 이슈가 된다(DV-1171 시험 한 바퀴)
  sentry-events <Sentry 프로젝트> [개수=5] — DV-1158: 그 프로젝트 최근 이벤트 ID·시각·environment·release·제목(읽기 전용, 토큰 안 찍음)
  sentry-issues <Sentry 프로젝트>          — DV-1170: 안 닫힌 이슈 전부(ID·횟수·release가 배포 클론 main 커밋인지·environment·제목, 읽기 전용)
  sentry-trace <이슈 ID>                  — DV-1868: 최신 이벤트의 스택·SQL 글·요청 경로·발자취(값 안 찍음, 읽기 전용)
  sentry-leak-scan <Sentry 프로젝트>      — DV-1788: 남은 이벤트에 요청 본문·지역 변수·비밀 꼴 칸이 있었나(날짜·건수·칸 이름만, 값 안 찍음)
  sentry-ignore <이슈 ID>...              — DV-1170: 그 이슈들을 ignored로(HTTP 403이면 토큰에 쓰기 범위 없음)
  sentry-first-run [기다릴 분=45]         — DV-1171: 설치된 SentryWatcher 첫 운영 실행 기록(state.json, 읽기만)과 앱 최근 이벤트
  sentry-lap [environment=dev] [--no-send] — DV-1171: SentryWatcher 시험 한 바퀴(팩 복사본을 tf 설치본 python으로, 상태는 내 홈)
                                           --no-send: TF_API 빼고 돌려 /Leader에 안 보내고 would_send만 찍음(DV-1255)
  sentry-daily-check                     — DV-1255: 팩 daily()를 가짜 watch로 8경우(0건이면 안 보냄·하나라도 있으면 보냄). 0 모두 맞음 · 1 틀림
  sentry-check                           — DV-1165: SentryWatcher 설치 확인(토큰 범위·청구 주기·stats_v2·substatus·app_start_time 유무, 값 안 찍음)
  sentry-dsn-put <ID>                    — DV-1163(UP-267): 금고 SENTRY_DSN_ANDROID·DESKTOP을 client.local.properties 끝에 덧붙이고(키가 있으면 안 함)
                                           GitHub 시크릿 MOONLET_SENTRY_DSN_DESKTOP 넣기(값 안 찍음)
  pytest <작업 트리> [pytest 인자...]      — DV-1031: <작업 트리>/server에서 uv run pytest(cd 없이). 트리는 work/ 아래만(예: work/wt/issue-612)
  wt-py <작업 트리> tools/<이름>.py [인자...] — DV-14312: <작업 트리>/server에서 uv run python(작업본 moonlet_server를 불러 쓰는 일회성 확인).
                                           스크립트는 홈 tools/만, 홈 기준 상대 경로 인자는 절대 경로로. `<트리>/server/.venv/bin/python …`는 막혀 있다
  kt-move <작업 트리> <계획.json> · snap-same <전 폴더> <후 폴더> [-v](DV-8390: 배치·글자만·잡음만으로 나눔)
                                         — DV-1237: Kotlin 파일 옮기기·이름 바꾸기·import 맞추기 · 스냅샷 PNG 바이트 비교(bin/dvops_kt.py 머리말)
  files-check <ID> [대상=server] [MB=20] — DV-1419: 파일 탐색기(AR-51) 운영 검증 — 목록·올리기·받기·이름·휴지통·보호·공개 401(bin/dvops_files.py 머리말)
  src-wait <초> <폴더> <글자>             — DV-1466: <폴더>(.venv·.git·node_modules 제외, 읽기만)의 파일에 <글자>가 생길 때까지 10분마다 봄(tf await용).
                                           0 생김(파일 목록) · 1 시간 끝
  nova-sheet-wait <초> "<KST 시작 YYYY-MM-DD HH:MM>" — DV-1566: 노바 시트 확인 조건(news/article client_error·admin.cc/session의
                                           network 아닌 client_error·브리핑 화면 코드를 바꾸는 새 PR)이 생길 때까지 10분마다(tf await용). 0 생김 · 1 시간 끝
  news-measure runs|funnel|lost|sim|repeat|opens|attached|dropped — DV-1854: 새 이슈가 단계마다 빠지는 수(bin/dvops_newsmeasure.py)
  news-ai prompt|run|stages|models — DV-1857: 브리핑 AI 일을 에이전트 CLI마다 시험 호출(bin/dvops_newsai.py)
  news-runs · news-wait · news-groups · news-feedback · news-pairs · news-retry — DV-1488·DV-2165(한도 다시 만들기)·DV-1526·DV-2085(번역 짝): 브리핑 회차·같은 사건 묶음을 운영 DB에서 읽기만(bin/dvops_news.py 머리말)
  feed-probe <url...>                  — DV-1533: 브리핑 출처 후보 RSS 항목 수·24시간 수·최신 시각(읽기 전용, bin/dvops_feedprobe.py)
  fg-watch <초> [간격초]                  — DV-1665: 그동안 macOS Foreground 앱이 새로 생기나·java 프로세스 type(읽기 전용, bin/dvops_fgwatch.py)
  toss …                              — DV-1787: 토스 Open API 조회 실측, 주문 호출 없음(하위 명령은 bin/dvops_toss.py 머리말)
  mem [저장 JSON]                    — DV-1083: 운영 맥 RAM·스왑·프로세스 footprint 묶음별 합계·Gradle/Kotlin daemon 목록(읽기 전용, bin/dvops_mem.py)
  build …                                — DV-678: 무거운 빌드(./gradlew·ui-snapshot.sh) 줄 세우기·worktree·daemon 정리(하위 명령은 bin/dvops_build.py 머리말)
  ui-snapshot <ID> <issue N> <before|after>
                                         — = build snap <ID> issue-<N>(또는 worktree 폴더 이름) <label>. 20이면 같은 명령 다시
  snap-html <out.html> "<제목>" <전 png 폴더> <후 png 폴더> <png 이름...>
                                         — 화면 전/후 PNG를 그림을 품은 HTML 한 장으로 나란히(인터넷 없이 열림) → tf done --attach. DV-509
  snap-seq <out.html> "<제목>" <png 폴더> <이름[=설명]|#소제목...>
                                         — 한 폴더의 PNG를 차례대로 늘어놓은 HTML 한 장(움직임을 연속 그림으로, DV-877)
  snap-pairs <out.html> "<제목>" <png 폴더> <변형...>
                                         — 한 폴더의 <이름>.<변형>.png(SDUI)와 <이름>.native.<변형>.png(네이티브)를 짝지어
                                           나란히 HTML 한 장으로(DV-753, 눈으로 비교). 변형 예: phone dark.phone desktop
  capture-measure <ID> <이름.html> [폭=1200] — capture가 받은 시안의 자리 재기(절·폰 안 줄 자리, 나감·넘침·글자 겹침, DV-1819)
  crop <ID> <y> <h> [폭=900]          — capture가 만든 PNG에서 (0,y)~(폭,y+h) CSS px만 sips로 오려냄(점검에서 겹침 난 자리를 눈으로 보기)
                                           → work/cap-<ID>/crop-<y>.png. capture를 먼저 돌려야 한다.
  palette <바탕,…> <색,…> [견줄 색,…]     — DV-1830: 색 묶음의 바탕별 대비비·이웃 색 ΔE(보통·녹색약·적색약, CIEDE2000·OKLab). 색은 RRGGBB
  px <png> <x,y> <x,y> [...]            — DV-1057: PNG 점들의 #RRGGBB와 첫 점 대비 채널 차(0~255)·대비비(WCAG). 의도한 효과(구분·대비) 재기
"""
import contextlib
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime


def _quiet_jvm(env):
    """앱 배포 스크립트의 gradlew·jpackage도 Dock 앱으로 뜨지 않게(DV-1665, dvops_build.quiet_jvm_env)."""
    import dvops_build
    return dvops_build.quiet_jvm_env(env)


HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"
WORK = f"{HOME}/work"
C = f"{WORK}/moonlet"
APP = "/Users/stella/srv/moonlet/app"
RELEASES = "/Users/stella/srv/moonlet/data/releases"
VENV = "/Users/stella/workspace/moonlet/.venv"
ENGINE = "git@github.com:vulpeszerda/taskforce-engine.git"
SLOTS = tuple(f"{WORK}/dev.slot{i}" for i in range(1, 7))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
LOCKS = {"server": f"{WORK}/server.lock", "release": f"{WORK}/release.lock"}
CC_LABEL = "com.stellaforge.moonlet.ccengine"
CC_PLIST_SRC = f"{APP}/ops/{CC_LABEL}.plist"
CC_PLIST_DST = f"/Users/stella/Library/LaunchAgents/{CC_LABEL}.plist"
CC_TOKEN = "/Users/stella/srv/moonlet/secrets/cc-engine.token"
CC_URL = "http://127.0.0.1:8793"


def run(*cmd, check=False):
    p = subprocess.run(cmd, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    if check and p.returncode != 0:
        raise RuntimeError(f"$ {' '.join(cmd)}\n(종료 {p.returncode})\n{out}")
    return p.returncode, out


def num(tid):
    try:
        return int(tid.rsplit("-", 1)[1])
    except (IndexError, ValueError):
        return -1


def finished(tid):
    """주인 티켓이 끝났나(done·drop). 못 보면 도는 것으로 친다."""
    code, out = run("tf", "show", tid)
    if code != 0:
        return False
    try:
        return json.loads(out).get("status") in ("done", "drop", "dropped", "cancelled")
    except ValueError:
        return False


def owners(path):
    return [n for n in os.listdir(path) if not n.startswith(".")] if os.path.isdir(path) else []


def take(path, tid):
    """0 잡음 · 2 다른 실행이 잡음. 끝난 주인의 남은 잠금은 치우고 다시 잡는다."""
    for _ in range(2):
        try:
            os.mkdir(path)
            os.mkdir(f"{path}/{tid}")
            return 0, tid
        except FileExistsError:
            own = owners(path)
            if tid in own:
                return 0, tid  # 다시 깨어난 내 실행
            if own and not finished(own[0]):
                return 2, own[0]
            try:  # 다른 실행이 막 잡는 중이면 rmdir이 실패한다 — 그때는 잡힌 것으로 친다
                for o in own:
                    os.rmdir(f"{path}/{o}")
                os.rmdir(path)
            except OSError:
                return 2, (owners(path) or ["?"])[0]
    return 2, "?"


def free(path, tid):
    if os.path.isdir(f"{path}/{tid}"):
        os.rmdir(f"{path}/{tid}")
        os.rmdir(path)
        return f"풀음: {path}"
    return f"내 잠금 아님(그대로 둠): {path} 주인 {owners(path)}"


def health():
    # DV-679: 재시작 뒤 실제로 뜨는 데 보통도 20초에 가깝고(18~23초), 가끔 37~40초까지 걸린다(LEADER-660·668 실측).
    # 20초(10번)로는 흔히 놓쳐 반영 성공을 실패로 보고한다 — 60초(30번)로 늘려 여유를 둔다.
    for _ in range(30):
        code, out = run("curl", "-s", "http://127.0.0.1:8790/health")
        if code == 0 and '"ok"' in out:
            return True, out
        time.sleep(2)
    return False, out


def local_get(path, show=None):
    """DV-1828: 운영 서버(127.0.0.1:8790)에 GET 한 번 — 상태·종류·바이트. /health나 show='body'면 본문 앞 2000자. 리다이렉트는 안 따라간다."""
    import http.client
    if not path.startswith("/"):
        print("경로는 /로 시작해야 한다")
        return 2
    c = http.client.HTTPConnection("127.0.0.1", 8790, timeout=30)
    try:
        c.request("GET", path)
        r = c.getresponse()
        body = r.read()
    except (OSError, http.client.HTTPException) as e:
        print(f"실패: {e}")
        return 1
    print(r.status, r.getheader("content-type"), f"{len(body)}바이트")
    if path == "/health" or show == "body":
        print(body[:2000].decode("utf-8", "replace"))
    return 0 if r.status < 400 else 1


def contains(commit):
    return run("git", "-C", APP, "merge-base", "--is-ancestor", commit, "HEAD")[0] == 0


def server_deploy(tid, pr):
    _, out = run("gh", "pr", "view", pr, "-R", "vulpeszerda/moonlet", "--json", "state,mergeCommit")
    info = json.loads(out)
    if info.get("state") != "MERGED":
        print(f"PR #{pr}이 머지되지 않음({info.get('state')}) — 반영하지 않음")
        return 1
    m = info["mergeCommit"]["oid"]
    code, owner = take(LOCKS["server"], tid)
    if code:
        run("git", "-C", APP, "fetch", "--quiet", "origin")
        ok, h = health()
        if contains(m) and ok:
            print(f"반영됨({owner}의 반영에 포함) 머지 {m[:7]} /health {h}")
            return 0
        print(f"서버 반영 남음(다른 실행 {owner}이 반영 중) 머지 {m[:7]}")
        return 3
    try:
        old = run("git", "-C", APP, "rev-parse", "HEAD")[1]
        run("git", "-C", APP, "pull", "--ff-only", check=True)
        run("launchctl", "kickstart", "-k", "gui/501/com.stellaforge.moonlet.server", check=True)
        ok, h = health()
        if not ok:
            raise RuntimeError(f"$ curl http://127.0.0.1:8790/health (60초 동안 30번)\n{h}")
        if not contains(m):
            raise RuntimeError(f"배포 클론 HEAD가 머지 커밋 {m[:7]}을 포함하지 않음")
        head = run("git", "-C", APP, "rev-parse", "--short", "HEAD")[1]
        print(f"반영됨 머지 {m[:7]} 배포 클론 HEAD {head} /health {h} 시각 {time.strftime('%H:%M:%S')}", flush=True)
        # 그리핀 세션 엔진도 같은 배포 클론에서 돈다 — 엔진 경로가 바뀌었으면 턴이 빌 때 재시작(DV-878, UP-188)
        rc = cc_restart(old, wait=6 * 60)
        if rc == 1:
            print("[운영 반영 실패] 서버는 반영됐지만 세션 엔진 재시작 또는 /v1/health 실패(위 출력)")
        return rc
    except RuntimeError as ex:
        print(f"[운영 반영 실패]\n{ex}")
        return 1
    finally:
        free(LOCKS["server"], tid)


QUIET = 30 * 60      # 마지막 클라이언트 머지 뒤 이만큼 조용해야 배포(DV-261: 17시간 6번 배포 — 머지가 몇 분 간격으로 이어졌다)
MAX_WAIT = 3 * 3600  # 배포 안 된 가장 오래된 클라이언트 머지가 이만큼 묵으면 줄·조용함과 상관없이 배포(계속 밀리지 않게)
# 배포 단위(앱) → 코드 경로·버전 파일·릴리스 플랫폼. Mac(desktop)·Windows는 같은 코드를 따로 게시한다(LEADER-551, DV-525):
# 한쪽 빌드가 실패해도 다른 쪽은 나가고, 실패한 쪽만 다음 release-due에 다시 뜬다.
# (예전 GitHub Actions artifact 저장 한도 대기 release-quota-wait는 없앴다 — MSI를 draft 릴리스 자산으로 넘겨 한도를 안 쓴다.)
# 시험 소스(src/jvmTest·commonTest 등)는 앱에 안 들어간다 — 그것만 바뀌었으면 배포하지 않는다(DV-288: #211의 시험 파일만으로 desktop 배포가 뜸)
# 버전 파일만 바꾼 커밋(버전 PR, Windows 파일을 만든 커밋)도 앱 변경이 아니다.
SRC = {"android": "android", "desktop": "desktop", "windows": "desktop"}
APP_PATHS = {app: (f"client/apps/{src}", "client/shared", ":(exclude,glob)**/src/*Test/**",
                   ":(exclude,glob)client/apps/*/version*.properties") for app, src in SRC.items()}
MAC_FILE = "client/apps/desktop/version.properties"
WIN_FILE = "client/apps/desktop/version-windows.properties"
VERSION_FILES = {"android": "client/apps/android/version.properties", "desktop": MAC_FILE, "windows": WIN_FILE}

# 배포 보류(AR-37, LEADER-511): 사람이 고치거나 되돌리라고 한 PR 번호 → {by, reason, at}. 쓰기는 release-hold만.
# 위치는 Moonlet scripts/release-now.sh('지금 배포' 버튼)가 읽는 잠금 폴더와 같다(LEADER-617, PR #406)
LOCK_DIR = os.path.expanduser("~/srv/moonlet/locks")
HOLDS = f"{LOCK_DIR}/release-holds.json"
# squash 머지 제목 끝 "(#N)" 또는 merge 커밋 "Merge pull request #N". 끝에만 맞춰 되돌리기 PR 제목('Revert "… (#298)" (#330)')은 #330으로 본다
PR_IN_SUBJECT = re.compile(r"\(#(\d+)\)$|^Merge pull request #(\d+)")


def _holds():
    try:
        with open(HOLDS) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def release_hold(op, args):
    holds = _holds()
    if op == "list":
        for pr, h in sorted(holds.items(), key=lambda x: int(x[0])):
            print(f"#{pr} 보류 — {h['by']} {h['at']} {h['reason']}")
        print(f"보류 {len(holds)}개")
        return 0
    pr = args[0].lstrip("#")
    if op == "add":
        holds[pr] = {"by": args[1], "reason": args[2] if len(args) > 2 else "", "at": datetime.now().isoformat(timespec="seconds")}
        msg = f"#{pr} 보류 걸음({args[1]})"
    else:
        if pr not in holds:
            print(f"#{pr} 보류 없음(그대로)")
            return 0
        msg = f"#{pr} 보류 풀음({args[1]}, 걸었던 것 {holds.pop(pr)['by']})"
    tmp = f"{HOLDS}.tmp"
    with open(tmp, "w") as f:
        json.dump(holds, f, ensure_ascii=False, indent=1)
    os.replace(tmp, HOLDS)
    print(msg)
    return 0


def held_prs(rng, paths):
    """rng 안에서 paths를 바꾼 커밋 중 보류된 PR — ['#298(LEADER-505)', …]. git log만 본다(네트워크·gh 없음)."""
    holds = _holds()
    if not holds:
        return []
    found = []
    for subj in run("git", "-C", C, "log", "--format=%s", rng, "--", *paths)[1].splitlines():
        m = PR_IN_SUBJECT.search(subj.strip())
        n = m and (m.group(1) or m.group(2))
        if n in holds and f"#{n}({holds[n]['by']})" not in found:
            found.append(f"#{n}({holds[n]['by']})")
    return found


def last_release(app, ref):
    """그 앱을 마지막으로 게시한 커밋. Windows 버전 파일은 나눌 때(DV-525) 새로 생겼다 — 만든 커밋 말고 바뀐 적이 없으면
    (또는 ref에 아직 없으면) 나누기 전 두 OS가 함께 쓰던 Mac 버전 파일의, 그 시점 마지막 게시. 서버 release_queue.py와 같은 기준."""
    log1 = lambda *a: run("git", "-C", C, "log", "-1", "--format=%h", *a)[1]
    if app == "windows" and not log1("--diff-filter=M", ref, "--", WIN_FILE):
        return log1(log1("--diff-filter=A", ref, "--", WIN_FILE) or ref, "--", MAC_FILE)
    return log1(ref, "--", VERSION_FILES[app])


def version_props(app, ref=None):
    """(versionCode, versionName) — ref가 없으면 작업본 파일. Windows 파일이 아직 없으면 Mac 파일(나누기 전 함께 쓰던 값)."""
    files = [VERSION_FILES[app]] + ([MAC_FILE] if app == "windows" else [])
    for path in files:
        if ref:
            code, text = run("git", "-C", C, "show", f"{ref}:{path}")
            if code != 0:
                continue
        elif os.path.isfile(f"{C}/{path}"):
            with open(f"{C}/{path}") as f:
                text = f.read()
        else:
            continue
        kv = dict(l.split("=", 1) for l in text.splitlines() if "=" in l and not l.startswith("#"))
        return int(kv["versionCode"]), kv["versionName"].strip()
    raise FileNotFoundError(VERSION_FILES[app])


def cancel_reason(tid):
    """그 티켓 log에 tf cancel이 남긴 cancel_request가 있으면 이유(없으면 None). 못 보면 None."""
    code, out = run("tf", "show", tid)
    if code != 0:
        return None
    try:
        for e in json.loads(out).get("log", []):
            if e.get("type") == "cancel_request":
                d = e.get("data") or {}
                d = json.loads(d) if isinstance(d, str) else d
                return f"{d.get('by', '?')}: {d.get('reason') or '이유 없음'}"
    except ValueError:
        pass
    return None


def release_hold_check(tid, apps, rng=None):
    """게시 직전 확인(배포 스크립트 --precheck). 0 통과 · 3 멈춤(보류 PR이 실림, 또는 내 티켓에 취소 요청)."""
    stop = []
    why = cancel_reason(tid)
    if why:
        stop.append(f"{tid} 취소 요청({why})")
    for app in apps:
        held = held_prs(rng or f"{last_release(app, 'HEAD')}..HEAD", APP_PATHS[app])
        if held:
            stop.append(f"{app} — {', '.join(held)} 보류")
    if stop:
        print("[앱 배포 멈춤] " + "; ".join(stop))
        return 3
    print(f"게시 전 확인 통과({'·'.join(apps)}" + (f", 범위 {rng}" if rng else "") + ")")
    return 0


def ticket_kind(tid):
    """(kind, priority) — 못 보면 (None, None)."""
    code, out = run("tf", "show", tid)
    try:
        t = json.loads(out) if code == 0 else {}
    except ValueError:
        t = {}
    return t.get("kind"), t.get("priority")


def waiting_on_await(tid, hub_only=False):
    """풀리지 않은 블로커가 있고 그것이 모두 @await(조건 대기)면 True — 못 보면 False(넘김 쪽으로).
    hub_only: 대기 자리(waits HUB)만 센다(AW- 빼고)."""
    code, out = run("tf", "show", tid)
    try:
        open_b = [b["blocker_id"] for b in json.loads(out).get("blockers", []) if not b.get("resolved_at")] if code == 0 else []
    except ValueError:
        return False
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import dvops_waits  # DV-1848: await 대신 대기 자리(paused 티켓)에 걸린 것도 조건 대기
    hub = dvops_waits.hub_id()
    return bool(open_b) and all((not hub_only and b.split(".")[-1].startswith("AW-")) or b == hub for b in open_b)


def waiting_on_release(tid):
    """앱 배포(release-wait)를 waits로 기다리는 티켓 — 배포가 이것을 기다리면 서로 기다린다(DV-1848, DV-1835)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import dvops_waits
    return (dvops_waits.waiting_for(tid) or [""])[0] == "release-wait" and waiting_on_await(tid)


def release_due(tid):
    """묶기 기준(DV-261): 배포 안 된 클라이언트 변경이 있고, 다른 개발 티켓(build·moonlet-fix·ops)이 줄에 없고,
    마지막 클라이언트 머지가 QUIET 넘게 지났을 때만 0. 아니면 10 — 타이머 release-batch(30분마다)가 다시 본다.
    가장 오래된 변경이 MAX_WAIT를 넘으면 줄·조용함과 상관없이 0. 다만 P0가 아닌 build·moonlet-fix 티켓에는 늘 10(DV-788)."""
    run("git", "-C", C, "fetch", "--quiet", "origin")
    due, commits, times, holds = [], {}, [], []
    for app, paths in APP_PATHS.items():
        last = last_release(app, "origin/main")
        diff = run("git", "-C", C, "diff", "--stat", last, "origin/main", "--", *paths)[1]
        # 보류 PR이 실린 앱은 MAX_WAIT 강제 배포보다 먼저 뺀다(AR-37). main을 통째로 빌드하니 그 앱 전체가 기다린다
        held = held_prs(f"{last}..origin/main", paths) if diff else []
        if held:
            holds.append(f"{app} — {', '.join(held)}")
        elif diff:
            due.append(f"{app}(마지막 배포 {last} 뒤 변경 있음)")
            times += [int(x) for x in run("git", "-C", C, "log", "--format=%ct", f"{last}..origin/main", "--",
                                          *paths)[1].split()]
            # 배포 뒤 /UX screen-review를 보낼 route를 고르는 재료(DV-210): 클라이언트를 바꾼 커밋과 화면 파일
            for line in run("git", "-C", C, "log", "--format=%h %s", f"{last}..origin/main", "--",
                            *paths)[1].splitlines():
                h = line.split(" ", 1)[0]
                files = run("git", "-C", C, "diff-tree", "--no-commit-id", "--name-only", "-r", h, "--",
                            "client/shared/ui/src")[1].split()
                commits[line] = sorted({f.split("/moonlet/ui/", 1)[-1] for f in files})
    if holds:
        print("앱 배포 보류: " + "; ".join(holds) + (" — 이 앱은 빼고 본다" if due else ""))
    if not due:
        if holds:
            return 10
        print("배포할 변경 없음")
        return 11
    now = time.time()
    if now - min(times) < MAX_WAIT:
        _, out = run("tf", "inbox")
        for t in json.loads(out):
            if t["id"] != tid and t.get("kind") in ("build", "moonlet-fix", "ops") and t.get("status") in ("todo", "doing"):
                if t.get("kind") == "ops" and t.get("status") == "todo" and waiting_on_await(t["id"]):
                    continue  # DV-1671: 기기·조건을 며칠씩 기다리는 ops(DV-1458 등)는 머지할 개발이 아니다
                if t.get("status") == "todo" and waiting_on_await(t["id"], hub_only=True):
                    continue  # DV-9994: 대기 자리(waits)에만 걸린 build·moonlet-fix(DV-9554: 다음 날 로그 확인)도 곧 머지할 개발이 아니다. AW-(빌드·e2e)는 곧 머지할 수 있어 넘김 유지
                if t.get("status") == "todo" and waiting_on_release(t["id"]):
                    continue
                print(f"앱 배포 넘김({t['id']}) — 그 티켓이나 타이머 release-batch가 모아 배포")
                return 10
        if now - max(times) < QUIET:
            print(f"앱 배포 대기 — 마지막 클라이언트 머지 {int((now - max(times)) // 60)}분 전, "
                  f"{QUIET // 60}분 조용하면 타이머 release-batch가 모아 배포")
            return 10
    # DV-788: 개발 티켓(P0 빼고)은 배포를 release-batch(30분마다, sonnet, 작은 맥락)에 넘긴다 —
    # 큰 개발 맥락에서 release-run을 9분씩 이어 부르면 턴마다 그 맥락을 다시 읽어 사용량을 쓴다(DV-668)
    kind, prio = ticket_kind(tid)
    if kind in ("build", "moonlet-fix") and prio != "P0":
        print("앱 배포 넘김(release-batch) — 배포할 변경은 있지만 개발 티켓 안에서는 배포하지 않는다. 30분 안에 타이머가 배포(DV-788)")
        return 10
    print("배포 필요: " + " ".join(due) + " origin/main " + run("git", "-C", C, "rev-parse", "--short", "origin/main")[1])
    for line, files in commits.items():
        print(f"  {line} | 화면 파일: {', '.join(files) or '없음'}")
    return 0


def release_state(path=None):
    state = {}
    for p in ("android", "desktop", "windows"):
        with open(f"{RELEASES}/{p}/latest.json") as f:
            d = json.load(f)
        state[p] = {"version_code": d.get("version_code"), "version_name": d.get("version_name")}
    if path:
        with open(path, "w") as f:
            json.dump(state, f)
    print(json.dumps(state, ensure_ascii=False))
    return 0


def dl_speed(url, max_time=None):
    """curl로 한 URL을 받아 걸린 시간·속도를 잰다(파일은 버림). DV-259 다운로드 속도 조사용(읽기 전용).
    max_time을 주면 그 시간(초)에서 끊고 그때까지 받은 양을 본다(끝까지 기다리기엔 너무 느릴 때)."""
    fmt = '{"http_code":%{http_code},"time_total":%{time_total},"time_starttransfer":%{time_starttransfer},"size_download":%{size_download},"speed_download":%{speed_download}}'
    cmd = ["curl", "-s", "-o", "/dev/null", "-w", fmt]
    if max_time:
        cmd += ["--max-time", str(max_time)]
    cmd.append(url)
    code, out = run(*cmd)
    print(out if out else f"[curl 종료 {code}, 출력 없음]")
    return 0


def curl_timing(url, resolve=None):
    """curl -w로 DNS·TCP 연결·TLS·TTFB(첫 바이트) 단계별 시간을 나눠 본다(읽기 전용). DV-485.
    resolve(host:port:ip)를 주면 그 IP로 붙는다 — DNS 기록 없이 다른 경로(tailnet 등)를 잴 때(DV-617)."""
    fmt = ('{"dns":%{time_namelookup},"connect":%{time_connect},"tls":%{time_appconnect},'
           '"pretransfer":%{time_pretransfer},"ttfb":%{time_starttransfer},"total":%{time_total},'
           '"http_code":%{http_code},"remote_ip":"%{remote_ip}"}')
    extra = ["--resolve", resolve] if resolve else []
    code, out = run("curl", "-s", "-o", "/dev/null", "--max-time", "10", *extra, "-w", fmt, url)
    print(out if out else f"[curl 종료 {code}, 출력 없음]")
    return 0


def cf_trace(url):
    """/cdn-cgi/trace 본문(colo·loc 등)과 연결 시간을 함께 찍는다(읽기 전용). DV-496."""
    fmt = ('\n{"connect":%{time_connect},"tls":%{time_appconnect},"ttfb":%{time_starttransfer},'
           '"total":%{time_total},"remote_ip":"%{remote_ip}"}\n')
    code, out = run("curl", "-s", "-w", fmt, url)
    print(out if out else f"[curl 종료 {code}, 출력 없음]")
    return 0 if code == 0 else 1


def net_quality():
    """macOS 내장 networkQuality로 집 회선 업로드·다운로드 대역폭을 잰다(읽기 전용). DV-259 조사용."""
    code, out = run("networkQuality", "-s")
    print(out)
    return 0 if code == 0 else 1


def fetch(url, out_path):
    """curl로 받아 내 홈 밑 out_path에 그대로 저장한다(읽기 전용 조사용, 운영 파일은 안 건드림). DV-259."""
    full = out_path if out_path.startswith(HOME) else f"{HOME}/{out_path}"
    code, _ = run("curl", "-s", "-o", full, url)
    print(full)
    return 0 if code == 0 else 1


CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
REALCALC_DOCS = "https://xn--989a00af8jnslv3dba.com/developers/docs"
REALCALC_API = "https://calcapi.fran.kr/v1"
REALCALC_SLUGS = (
    "account key acquisition transfer co-transfer holding property landHolding buildingProperty inherit inheritShare give "
    "stamp aggregate houserent deemedrent loan newdti dti ltv loanable income futureIncome rti prerepay commission profit "
    "rentIncrease leaseRentCompare leaseInsure overdue register legal bond valuation buildingPrice capacity auctionLoan "
    "auctionCost buyPrice reconstruction subscriptionScore saving").split()


def dump_dom(url, out_path):
    """DV-1666: Cloudflare 봇 확인으로 curl이 막히는 공개 문서를 Chrome 헤드리스로 열어 DOM을 내 홈 밑에 저장(읽기 전용)."""
    full = out_path if out_path.startswith(HOME) else f"{HOME}/{out_path}"
    p = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--virtual-time-budget=15000",
                        f"--user-agent={CHROME_UA}", "--dump-dom", url], capture_output=True, text=True, timeout=120)
    with open(full, "w") as f:
        f.write(p.stdout)
    ok = p.returncode == 0 and "Just a moment" not in p.stdout[:2000] and len(p.stdout) > 2000
    print(f"{'ok' if ok else 'FAIL'}\t{len(p.stdout)}\t{full}")
    return 0 if ok else 1


def realcalc_docs(out_dir):
    """DV-1666: 부동산계산기 API 문서 43쪽(사용 등록·키 관리 + 계산기 41종)을 out_dir/<slug>.html로 받는다. 이미 받은 것은 건너뜀."""
    full = out_dir if out_dir.startswith(HOME) else f"{HOME}/{out_dir}"
    os.makedirs(full, exist_ok=True)
    rc = 0
    for slug in ("_index",) + tuple(REALCALC_SLUGS):
        dest = f"{full}/{slug}.html"
        if os.path.exists(dest) and os.path.getsize(dest) > 2000:
            continue
        rc |= dump_dom(REALCALC_DOCS if slug == "_index" else f"{REALCALC_DOCS}/{slug}", dest)
    return rc


REALCALC_KEY = "MOONLET_REALCALC_API_KEY"          # 서버가 읽는 이름(config._apply_vault_env가 MOONLET_ 값을 환경에 채움)
REALCALC_PW = "REALCALC_CONSOLE_PASSWORD"          # 개발자 콘솔 로그인용 — 서버가 쓸 일 없어 MOONLET_ 밖에 둔다


def _vault():
    sys.path.insert(0, f"{APP}/server")
    from moonlet_server import secret_store as store
    return store


def _realcalc_post(path, form, key=None, as_json=False):
    import urllib.error
    import urllib.parse
    import urllib.request
    data = json.dumps(form).encode() if as_json else urllib.parse.urlencode(form).encode()
    ctype = "application/json" if as_json else "application/x-www-form-urlencoded"
    req = urllib.request.Request(f"{REALCALC_API}/{path}", data=data, method="POST",
                                 headers={"User-Agent": "MoonletServer/1.0", "Content-Type": ctype})
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def realcalc_register(tid, email, service_name):
    """DV-1666(LEADER-1031 집주인 승인): 부동산계산기 API 영구 키 등록. 비밀번호는 여기서 강하게 만들어 먼저 저장소에 넣고,
    받은 API 키도 저장소에 넣는다(~/.secrets/vault.json 0600). 값은 찍지 않는다(앞 4자·끝 4자 마스크만).
    0 됨 · 1 실패(HTTP·응답 원문에서 키 값 없음) · 2 저장소에 이미 키가 있음(다시 등록 안 함)."""
    import secrets as _s
    store = _vault()
    if store.get(REALCALC_KEY):
        print(f"{REALCALC_KEY} 이미 있음({store.mask(store.get(REALCALC_KEY))}) — 다시 등록하지 않음")
        return 2
    pw = store.get(REALCALC_PW)
    if not pw:
        pw = _s.token_urlsafe(30)  # 40자, 약 240비트
        store.put(REALCALC_PW, pw, f"부동산계산기 API 개발자 콘솔 비밀번호({email}, {service_name}) — {tid}", f"dvops:{tid}")
        print(f"vault put {REALCALC_PW} (길이 {len(pw)})")
    status, body = _realcalc_post("account", {"email": email, "service_name": service_name, "password": pw})
    try:
        j = json.loads(body)
    except ValueError:
        print(f"HTTP {status} JSON 아님: {body[:300]}")
        return 1
    key = (j.get("data") or {}).get("api_key") if isinstance(j.get("data"), dict) else None
    if not key:
        j.pop("data", None) if isinstance(j.get("data"), dict) else None
        print(f"HTTP {status} 키 없음: {json.dumps(j, ensure_ascii=False)[:500]}")
        return 1
    store.put(REALCALC_KEY, key, f"부동산계산기 API 영구 키(calcapi.fran.kr, {service_name}) — {tid}", f"dvops:{tid}")
    other = sorted(k for k in j["data"] if k != "api_key")
    print(f"HTTP {status} success={j.get('success')} vault put {REALCALC_KEY} ({key[:4]}…{key[-4:]}, 길이 {len(key)}) "
          f"data의 다른 필드 이름: {other}")
    return 0


def realcalc_call(slug, form_json, out_path):
    """DV-1666: 저장소의 키로 계산 API 한 번 호출 → 응답 JSON을 내 홈 밑 out_path에 저장(키는 안 찍음). form_json은 파일 경로."""
    key = _vault().get(REALCALC_KEY)
    if not key:
        print(f"{REALCALC_KEY} 없음")
        return 1
    with open(form_json) as f:
        form = json.load(f)
    status, body = _realcalc_post(slug, form, key)
    full = out_path if out_path.startswith(HOME) else f"{HOME}/{out_path}"
    with open(full, "w") as f:
        f.write(body.replace(key, "<KEY>"))
    print(f"HTTP {status}\t{len(body)}\t{full}")
    return 0 if status == 200 else 1


def _shape(v, depth=0):
    """응답 값의 모양(키 이름·타입)만 — 값은 안 담는다."""
    if isinstance(v, dict):
        return {k: _shape(x, depth + 1) for k, x in v.items()} if depth < 4 else "object"
    if isinstance(v, list):
        if not v:
            return []
        if all(isinstance(x, dict) for x in v):
            keys = {}
            for x in v:
                for k, y in x.items():
                    keys.setdefault(k, _shape(y, depth + 1))
            return [keys]
        return [_shape(v[0], depth + 1)]
    return type(v).__name__


def realcalc_samples(spec_json, out_dir):
    """DV-1666: spec의 문서 예시 요청(JSON)으로 41종을 한 번씩 호출 → out_dir/<slug>.json 저장, 응답 모양을 _shapes.json에."""
    key = _vault().get(REALCALC_KEY)
    if not key:
        print(f"{REALCALC_KEY} 없음")
        return 1
    full = out_dir if out_dir.startswith(HOME) else f"{HOME}/{out_dir}"
    os.makedirs(full, exist_ok=True)
    shapes, rc = {}, 0
    for e in json.load(open(spec_json if spec_json.startswith(HOME) else f"{HOME}/{spec_json}")):
        if e["slug"] in ("account", "key") or not e["sample"]:
            continue
        dest = f"{full}/{e['slug']}.json"
        if os.path.exists(dest):
            body, status = open(dest).read(), "cached"
        else:
            status, body = _realcalc_post(e["slug"], e["sample"], key, as_json=True)
            body = body.replace(key, "<KEY>")
            with open(dest, "w") as f:
                f.write(body)
            time.sleep(0.5)
        try:
            j = json.loads(body)
        except ValueError:
            print(f"{e['slug']}\tHTTP {status}\tJSON 아님 {body[:120]!r}")
            rc = 1
            continue
        shapes[e["slug"]] = {k: _shape(v) for k, v in j.items() if k not in ("basis", "notice")}
        d = j.get("data")
        rows = len(d) if isinstance(d, list) else "-"
        print(f"{e['slug']}\tHTTP {status}\tsuccess={j.get('success')}\tmsg={str(j.get('msg', ''))[:60]!r}\t"
              f"rows={rows}\tdata={json.dumps(shapes[e['slug']].get('data'), ensure_ascii=False)[:160]}")
    with open(f"{full}/_shapes.json", "w") as f:
        json.dump(shapes, f, ensure_ascii=False, indent=1)
    return rc


def _rc_flags(e):
    """입력이 단순 폼(숫자·선택·날짜 한 칸씩)으로 안 되는 이유들."""
    arr = [p["name"] for p in e["params"] if "[" in p["name"] or "배열" in p["desc"]]
    arr += [k for k, v in (e["sample"] or {}).items() if isinstance(v, (list, dict)) and k not in arr]
    cond = [p["name"] for p in e["params"] if re.search(r"[A-Za-z]+=\S+ ?일 때", p["desc"])]
    return arr, cond


def realcalc_md(spec_json, shapes_json, out_md):
    """DV-1666: spec·실제 응답 모양으로 41종 정리 마크다운을 만든다."""
    h = lambda p: p if p.startswith(HOME) else f"{HOME}/{p}"
    spec = [e for e in json.load(open(h(spec_json))) if e["slug"] not in ("account", "key")]
    shapes = json.load(open(h(shapes_json)))
    esc = lambda s: s.replace("|", "\\|").replace("\n", " ")
    multi, form_hard, top_odd, val_odd = [], [], [], []
    for e in spec:
        s = shapes.get(e["slug"], {})
        d = s.get("data")
        if d and isinstance(d[0], dict) and "title" in d[0]:
            multi.append(e["slug"])
        rowkeys = d[0].get("data", [{}])[0] if multi and multi[-1] == e["slug"] else (d[0] if d else {})
        if any(v != "str" for v in rowkeys.values()):
            val_odd.append(f"{e['slug']}({', '.join(k + '=' + v for k, v in rowkeys.items() if v != 'str')})")
        extra = sorted(set(s) - {"success", "data", "revision"})
        if extra or "revision" not in s:
            top_odd.append(f"{e['slug']}(맨 위 키: {', '.join(sorted(s))})")
        arr, cond = _rc_flags(e)
        e["_arr"], e["_cond"] = arr, cond
        if arr:
            form_hard.append(e)
    L = ["# 부동산계산기 API 41종 — 요청·응답 형식 정리 (DV-1666)", "",
         "부동산계산기.com 공식 API(`https://calcapi.fran.kr/v1/`)의 계산기 41종 입력값과 응답 모양을 정리했다. "
         "Moonlet 메뉴 화면 설계(/UX)와 서버 구현(/DV)의 기준 자료다.", "",
         "- 출처: `https://부동산계산기.com/developers/docs/<slug>` (2026-11-24 받음) + 문서 예시 요청으로 41종 실제 호출 1번씩(모두 HTTP 200, success=true)",
         "", "## 공통", "",
         "- 모두 `POST https://calcapi.fran.kr/v1/<slug>`. 본문은 `application/x-www-form-urlencoded`와 `application/json` 둘 다 받는다"
         "(JSON의 true/false는 \"Y\"/\"N\"으로, null은 안 보낸 것으로 본다).",
         "- 인증: `Authorization: Bearer <API 키>` (또는 `X-Api-Key` 헤더·`api_key` 파라미터). 키는 서버에만 둔다.",
         "- 금액 단위는 계산기마다 다르다(원 또는 만원) — 각 파라미터 설명을 따른다. 날짜는 대부분 `YYYYMMDD` 문자열. 예/아니오는 `Y`/`N`.",
         "- 응답(공통 표): `{\"success\": true, \"data\": [{\"적요\", \"값\", \"비고\", \"옵션\"?}], \"basis\": \"계산 근거 HTML\", \"revision\", \"notice\"}`.",
         "  - `적요`=항목 이름, `값`=값(금액·비율·기간·면적 문자열), `비고`=근거, `옵션`=그 행의 인라인 CSS(예: `font-weight:bold`, 일부 행만).",
         "  - `적요`·`비고`·`basis`에 HTML 태그(`<i>`, `<br>` 등)가 섞여 온다 — 화면에 그대로 넣으면 안 되고 걸러야 한다.",
         "  - `revision`(계산 로직 개정 번호)·`notice`(고정 안내)는 화면에 안 보여도 된다(문서).",
         "- 실패: `{\"success\": false, \"msg\", \"code\"}` — 401 `missing_api_key`·`invalid_api_key`, 429 `rate_limited`, 400 `missing_field`·`invalid_json`.",
         "  - 입력값 안내(예: \"건물 구조를 선택해주세요!\")는 HTTP 200 + `msg`만(code 없음)으로 온다 — 실패가 아니라 사용자에게 보여 줄 답.",
         "- 호출 한도(영구 키, 이메일 등록): **1시간 500회 · 하루 3,000회 · 한 달 50,000회**, KST 기준(정시·자정·1일부터 셈). 분당 한도는 문서에 없다. "
         "(임시 키는 60·300·3,000회)",
         "- **출처 표시 의무**: 계산 화면(입력값과 '계산하기' 버튼이 함께 보이는 곳)에 `출처: 부동산계산기.com` 같은 문구를 넣고, "
         "'부동산계산기.com'을 `https://eznm.me/realestate`로 링크해야 한다. 글자 0.9rem 이상, 배경과 대비, opacity 0.6 이상.",
         "", "## 공통에서 벗어나는 엔드포인트", "",
         f"### 응답이 표 여러 개 ({len(multi)}종)", "",
         "`data`가 행 배열이 아니라 `[{\"title\": 표 이름, \"data\": [행…], \"option\": CSS}]` 꼴이다. 행의 키는 표마다 다를 수 있다(문서).", "",
         *[f"- `{s}`" for s in multi], "",
         "### 값 칸 타입이 문자열이 아닌 것", "", *([f"- {v}" for v in val_odd] or ["- 없음"]), "",
         "### 맨 위 키가 다른 것", "", *([f"- {v}" for v in top_odd] or ["- 없음(모두 success·data·basis·revision·notice)"]), "",
         f"### 입력이 단순 폼으로 안 되는 것 — 반복 입력(배열) ({len(form_hard)}종)", "",
         "한 칸에 값 하나가 아니라, 물건·사람·층·납부 내역처럼 줄을 늘려 가며 넣는 입력이다. JSON 본문으로 배열을 보내야 한다.", ""]
    for e in form_hard:
        L.append(f"- `{e['slug']}` {e['title']}: {', '.join('`' + a + '`' for a in e['_arr'])}")
    L += ["", "### 조건부 칸(다른 값을 고를 때만 쓰는 칸)이 있는 것", "",
          "설명에 `X=값 일 때`가 적힌 파라미터. 화면에서 그 선택을 할 때만 보이게 하면 된다(단순 폼 + 보이기 조건).", ""]
    for e in spec:
        if e["_cond"]:
            L.append(f"- `{e['slug']}` {e['title']}: {', '.join('`' + c + '`' for c in e['_cond'])}")
    L += ["", "## 41종 상세", ""]
    for i, e in enumerate(spec, 1):
        kind = "표 여러 개" if e["slug"] in multi else "공통 표"
        L += [f"### {i}. {e['title']} — `{e['slug']}`", "", e["desc"], "",
              f"- 응답: {kind} · 필수 {sum(p['required'] for p in e['params'])}개 / 전체 {len(e['params'])}개",
              "", "| 이름 | 타입 | 필수 | 설명(고를 수 있는 값·기본값) |", "|---|---|---|---|"]
        for p in e["params"]:
            L.append(f"| `{p['name']}` | {p['type']} | {'Y' if p['required'] else ''} | {esc(p['desc'])} |")
        if e["sample"]:
            L += ["", "예시 요청(문서, 실제 호출 확인): `" + json.dumps(e["sample"], ensure_ascii=False) + "`"]
        extra_notes = [n for n in e["notes"] if not n.startswith("헤더를 쓸 수 없는") and not n.startswith("행의 키는")
                       and not n.startswith("위 세 필드")]
        L += [f"- 참고: {n}" for n in extra_notes]
        L.append("")
    with open(h(out_md), "w") as f:
        f.write("\n".join(L))
    print(f"{h(out_md)}\tmulti={multi}\tform_hard={[e['slug'] for e in form_hard]}\tval_odd={val_odd}\ttop_odd={top_odd}")
    return 0


def realcalc_spec(docs_dir, out_json):
    """DV-1666: realcalc-docs로 받은 문서에서 엔드포인트별 이름·설명·파라미터 표·예시 요청·응답 모양을 뽑아 JSON으로."""
    import html as _h
    d = docs_dir if docs_dir.startswith(HOME) else f"{HOME}/{docs_dir}"

    def text(s):
        return _h.unescape(re.sub(r"<[^>]+>", "", s)).strip()

    out = []
    for slug in REALCALC_SLUGS:
        src = open(f"{d}/{slug}.html").read()
        art = src[src.index('<article class="docs-content">'):src.index("</article>", src.index('<article class="docs-content">'))]
        title = text(re.search(r"<h2>(.*?)</h2>", art, re.S).group(1))
        desc = text(re.search(r"<h2>.*?</h2>\s*<p>(.*?)</p>", art, re.S).group(1))
        params = []
        for row in re.findall(r"<tr>\s*<td><code>(.*?)</code></td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", art, re.S):
            params.append({"name": text(row[0]), "type": text(row[1]), "required": text(row[2]) == "Y", "desc": text(row[3])})
        codes = [text(c) for c in re.findall(r"<pre><code>(.*?)</code></pre>", art, re.S)]
        sample = next((c for c in codes if c.startswith("curl")), "")
        m = re.search(r"-d '(\{.*\})'", sample, re.S)
        try:
            sample_body = json.loads(m.group(1)) if m else None
        except ValueError:
            sample_body = None
        shape = next((c for c in codes if c.startswith("{")), "")
        notes = [text(n) for n in re.findall(r'<p class="(?:guide-note|doc-note)">(.*?)</p>', art, re.S)]
        out.append({"slug": slug, "title": title, "desc": desc, "params": params, "sample": sample_body,
                    "response_shape": shape, "notes": notes})
    full = out_json if out_json.startswith(HOME) else f"{HOME}/{out_json}"
    with open(full, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for e in out:
        print(f"{e['slug']}\t{e['title']}\tparams={len(e['params'])}\treq={sum(p['required'] for p in e['params'])}"
              f"\tsample={'Y' if e['sample'] else 'N'}\tshape={e['response_shape'][:60]!r}")
    return 0


def headers(url, *body):
    """응답 헤더만 찍는다(gzip·br을 받겠다고 알리고 — 압축되는지 확인용, 읽기 전용). body를 주면 JSON POST. DV-615."""
    args = ["curl", "-s", "-o", "/dev/null", "-D", "-", "-H", "Accept-Encoding: gzip, br", url]
    if body:
        args += ["-X", "POST", "-H", "Content-Type: application/json", "-d", body[0]]
    code, out = run(*args)
    print(out)
    return 0 if code == 0 else 1


def path_mtime(*paths):
    """주어진 경로들의 수정 시각(ISO)과 크기를 찍는다(읽기 전용). 없으면 '없음'. DV-260(언제 바뀌었는지 조사용)."""
    for p in paths:
        if os.path.exists(p):
            st = os.stat(p)
            print(f"{p}\t{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.st_mtime))}\t{st.st_size}B\t{oct(st.st_mode & 0o777)}")
        else:
            print(f"{p}\t없음")
    return 0


def secret_link(name, target):
    """사람이 승인한 비밀 파일을 ~/srv/moonlet/secrets/<name> → target symlink로 둔다(DV-443, UP-192).
    내용은 읽지 않는다(있는지·크기만). 이미 있으면 건드리지 않는다. 0 됨(또는 같은 곳을 이미 가리킴) · 1 실패."""
    link = f"{os.path.dirname(CC_TOKEN)}/{os.path.basename(name)}"  # ~/srv/moonlet/secrets (HOME은 DV 홈이라 안 씀)
    if not os.path.isfile(target) or os.path.getsize(target) == 0:
        print(f"대상이 없거나 비었음: {target}")
        return 1
    if os.path.islink(link):
        cur = os.readlink(link)
        print(f"이미 있음: {link} -> {cur}")
        return 0 if cur == target else 1
    if os.path.exists(link):
        print(f"일반 파일로 이미 있음 — 건드리지 않음: {link}")
        return 1
    os.symlink(target, link)
    print(f"만듦: {link} -> {target} (대상 {os.path.getsize(target)}B)")
    return 0


def cf_metrics():
    """cloudflared 로컬 진단(127.0.0.1:20241/metrics)을 그대로 찍는다(읽기 전용). DV-259/260."""
    code, out = run("curl", "-s", "--max-time", "5", "http://127.0.0.1:20241/metrics")
    print(out if out else f"[curl 종료 {code}, 출력 없음]")
    return 0 if code == 0 else 1


CF_HOSTS = ("daehan.stella-forge.com", "st.stella-forge.com", "ssh.stella-forge.com",
            "games.stella-forge.com", "moonlet.stella-forge.com")


def cf_log_protocol():
    """cloudflared 로그 마지막 300줄에서 protocol·quic·http2가 들어간 줄만 본다(읽기 전용). 실제로 어느 전송 방식으로 붙었는지 확인용. DV-490(UP-205)."""
    for path in ("~/Library/Logs/com.cloudflare.cloudflared.out.log",
                 "~/Library/Logs/com.cloudflare.cloudflared.err.log"):
        full = os.path.expanduser(path)
        if not os.path.isfile(full):
            print(f"{path}\t없음")
            continue
        with open(full) as f:
            lines = f.readlines()[-300:]
        hits = [l.rstrip() for l in lines if re.search(r"protocol|quic|http2", l, re.I)]
        print(f"## {path} (마지막 300줄 중 protocol/quic/http2 포함 줄 {len(hits)}개)")
        print("\n".join(hits) if hits else "(없음)")
    return 0


def cf_check_services():
    """터널로 나가는 다섯 서비스 호스트가 응답하는지 각각 http_code·걸린 시간만 본다(읽기 전용). DV-490(UP-205).
    재시작 전후 다섯 서비스가 다시 붙었는지 비교할 때 씀. ssh는 HTTP가 아니라 아무 응답(000이 아니면 도달)만 본다."""
    for host in CF_HOSTS:
        code, out = run("curl", "-s", "-o", "/dev/null", "--max-time", "6",
                         "-w", "%{http_code} %{time_total}s", f"https://{host}/")
        print(f"{host}\t{out if out else f'[curl 종료 {code}]'}")
    return 0


def vault_precheck():
    """맥 전체 비밀 저장소(DV-535) 만들기 전 확인(읽기 전용): FileVault 상태, 후보 경로가 이미 있는지, `secret` 명령이 이미 있는지.
    파일 내용은 읽지 않고 이름·권한만 본다."""
    code, out = run("fdesetup", "status")
    print(f"## fdesetup status (종료 {code})\n{out}")
    home = os.path.expanduser("~")
    for p in (".secrets", ".config/secrets", ".local/bin", ".local/bin/secret", "bin", "bin/secret"):
        full = os.path.join(home, p)
        if os.path.lexists(full):
            st = os.lstat(full)
            kind = "dir" if os.path.isdir(full) else "file"
            names = sorted(os.listdir(full))[:40] if kind == "dir" and p != ".local/bin" and p != "bin" else []
            print(f"{p}\t{kind}\t{oct(st.st_mode & 0o777)}\t{names}")
        else:
            print(f"{p}\t없음")
    code, out = run("/bin/zsh", "-lc", "command -v secret; echo PATH=$PATH")
    print(f"## command -v secret (login zsh)\n{out}")
    return 0


def vault_link():
    """DV-535: ~/.local/bin/secret → 배포 클론 scripts/secret symlink(있으면 그대로) → `secret list`를 PATH의 python3와
    맥 기본 /usr/bin/python3 두 가지로 돌려 본다(값은 안 찍는다 — list는 이름·끝 4자만)."""
    home = os.path.expanduser("~")
    link, target = os.path.join(home, ".local/bin/secret"), os.path.join(home, "srv/moonlet/app/scripts/secret")
    if not os.path.exists(target):
        print(f"대상 없음: {target}")
        return 1
    if not os.path.lexists(link):
        os.symlink(target, link)
        print(f"연결함 {link} -> {target}")
    else:
        print(f"이미 있음 {link} -> {os.readlink(link) if os.path.islink(link) else '(파일)'}")
    rc = 0
    for py in ("python3", "/usr/bin/python3"):
        code, out = run(py, link, "list")
        ver = run(py, "--version")[1]
        print(f"## {py} ({ver}) secret list → 종료 {code}\n{out}")
        rc |= code
    code, out = run("/bin/zsh", "-lc", "command -v secret")
    print(f"## login zsh command -v secret → {out or '(없음)'}")
    return rc


def vault_migrate_jwt(tid):
    """UP-219 답 B(DV-559): server.env의 MOONLET_JWT_SECRET 값을 그대로(바꾸지 않고) 비밀 토큰 저장소에도 넣는다
    — 값이 같아 기존 로그인 토큰이 안 깨진다. server.env 원본 줄은 지우지 않고 백업으로 둔다. 값은 어디에도 찍지 않는다(마스크만).
    0 됨(또는 이미 같은 값으로 있음) · 1 .env에 그 줄이 없음 · 2 저장소에 이미 다른 값이 있음(사람 판단, 손대지 않음)."""
    home = os.path.expanduser("~")
    env_path = f"{home}/srv/moonlet/server.env"
    value = None
    with open(env_path) as f:
        for line in f:
            s = line.strip()
            if s.startswith("MOONLET_JWT_SECRET=") and not s.startswith("#"):
                value = s.split("=", 1)[1]
    if value is None:
        print(f"MOONLET_JWT_SECRET 줄 없음: {env_path} — 손대지 않음")
        return 1
    quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in "'\""
    if quoted:  # python-dotenv(pydantic이 .env를 읽을 때 씀)는 양쪽이 같은 따옴표면 벗긴다 — vault도 같은 값이어야 토큰이 안 깨진다
        value = value[1:-1]
    sys.path.insert(0, f"{APP}/server")
    from moonlet_server import secret_store as store
    existing = store.get("MOONLET_JWT_SECRET")
    if existing is not None and existing != value:
        print(f"저장소에 이미 다른 값이 있음({store.mask(existing)}) — 손대지 않음, 사람 판단 필요")
        return 2
    op = store.put("MOONLET_JWT_SECRET", value, "로그인 서명 키(server.env에서 그대로 복사, DV-559)", f"dvops:{tid}")
    print(f"vault {op} MOONLET_JWT_SECRET ({store.mask(value)}, .env 줄 따옴표 {quoted}) — {env_path} 원본 줄은 그대로 둠(백업)")
    return 0


def vault_copy(tid, src, dst):
    """DV-1162: 저장소 안에서 한 이름의 값을 서버가 읽는 MOONLET_ 이름으로 그대로 복사한다(값은 안 찍음, 마스크만).
    0 됨(또는 이미 같은 값) · 1 원본 없음·대상이 MOONLET_ 아님 · 2 대상에 이미 다른 값(사람 판단, 손대지 않음)."""
    sys.path.insert(0, f"{APP}/server")
    from moonlet_server import secret_store as store
    if not dst.startswith(store.SERVER_PREFIX):
        print(f"대상은 {store.SERVER_PREFIX} 이름만: {dst}")
        return 1
    value = store.get(src)
    if not value:
        print(f"저장소에 {src} 없음 — 손대지 않음")
        return 1
    existing = store.get(dst)
    if existing is not None and existing != value:
        print(f"{dst}에 이미 다른 값이 있음({store.mask(existing)}) — 손대지 않음, 사람 판단 필요")
        return 2
    op = store.put(dst, value, f"{src}에서 복사({tid})", f"dvops:{tid}")
    print(f"vault {op} {dst} ({store.mask(value)}) ← {src}")
    return 0


def vault_from_keyfiles(tid, name, field, *files):
    """DV-13622(UP-396 ⑥): 그리핀 스킬 .key 파일들의 `<field>=` 값을 저장소에 <name>으로 넣는다(파일→파일, 값·마스크 안 찍음).
    파일마다 값이 같아야 넣는다. 0 넣음(또는 이미 같은 값) · 1 값 없음·파일끼리 다름 · 2 저장소에 다른 값이 이미 있음(손대지 않음)."""
    store = _vault()
    store.check_name(name)
    found = []
    for f in files:
        try:
            with open(os.path.expanduser(f)) as fh:
                lines = fh.read().splitlines()
        except OSError as e:
            print(f"{f}: 못 읽음 {type(e).__name__}")
            return 1
        vals = [ln.split("=", 1)[1].strip() for ln in lines if ln.strip().startswith(f"{field}=")]
        print(f"{f}: {field}= 줄 {len(vals)}개")
        found += vals[:1]
    if not found or any(not v for v in found) or len(set(found)) != 1:
        print(f"값 {len(found)}개 · 서로 같음 {len(set(found)) == 1} — 넣지 않음")
        return 1
    value = found[0]
    existing = store.get(name)
    if existing == value:
        print(f"{name} 이미 같은 값 — 그대로")
        return 0
    if existing is not None:
        print(f"{name}에 이미 다른 값이 있음 — 손대지 않음")
        return 2
    op = store.put(name, value, f"공공데이터포털 키(그리핀 스킬 .key에서, {tid})", f"dvops:{tid}")
    print(f"vault {op} {name} (길이 {len(value)}, 파일 {len(found)}개 같은 값)")
    return 0


def _vault_new_key(store, path, name, desc, actor):
    """path 저장소에 무작위 32바이트(urlsafe base64 44자)를 name으로 새로 넣는다. 잠금 안에서 '없음'을 다시 보고 넣어 덮을 수 없다.
    다른 항목은 앞뒤를 통째로 비교만 하고 값은 찍지 않는다. 0 넣음 · 1 조건·확인 실패 · 2 이미 있음(손대지 않음)."""
    import secrets as _s
    store.check_name(name)
    if not name.startswith(store.SERVER_PREFIX):
        print(f"{store.SERVER_PREFIX} 이름만: {name}")
        return 1
    if os.path.islink(path) or not os.path.isfile(path):
        print("저장소 파일이 없거나 symlink — 손대지 않음")
        return 1

    def perms():
        f, d = os.stat(path), os.stat(path.parent)
        return (oct(f.st_mode & 0o777), f.st_uid, f.st_gid, oct(d.st_mode & 0o777), d.st_uid, d.st_gid)
    before_perm = perms()
    if (before_perm[0], before_perm[3]) != ("0o600", "0o700"):  # _write·_ensure_dir가 이 권한으로 맞추므로 다르면 바뀐다
        print(f"권한이 0600/0700이 아님({before_perm[0]}, {before_perm[3]}) — 손대지 않음")
        return 1
    with store._locked(path):
        before = store._read(path)
        if name in before:
            print(f"{name} 이미 있음 — 덮지 않음")
            return 2
        data = dict(before)
        data[name] = {"value": _s.token_urlsafe(32) + "=", "description": desc, "updated_at": store._now(), "updated_by": actor}
        store._write(path, data)
        store._audit(path, actor, "add", name)
        after = store._read(path)
    same = {n: e for n, e in after.items() if n != name} == before
    print(f"넣음 {name} · 다른 항목 {len(before)}개 그대로 {same} · 전체 {len(after)}개 · 권한 앞뒤 같음 {perms() == before_perm}({before_perm[0]}/{before_perm[3]})")
    return 0 if same and name in after and len(after) == len(before) + 1 and perms() == before_perm else 1


def vault_new_key(tid, name, desc):
    """DV-1792(UP-310 승인): 승인된 새 열쇠 이름 하나를 저장소에 만든다(값은 안 찍음, 마스크도 안 찍음). 먼저 가짜 저장소로 넣기·두 번째 거절을 시험한다."""
    import tempfile
    from pathlib import Path
    store = _vault()
    with tempfile.TemporaryDirectory() as d:
        fake = Path(d) / "secrets" / "vault.json"
        store.put("MOONLET_FAKE_A", "x" * 40, "가짜", "test", path=fake)
        store.put("FAKE_B", "한글 값", None, "test", path=fake)
        rcs = [_vault_new_key(store, fake, name, desc, "test") for _ in range(2)]
    print(f"가짜 저장소 시험 종료 코드 {rcs}(기대 [0, 2])")
    if rcs != [0, 2]:
        return 1
    if os.environ.get("SECRETS_VAULT_FILE"):
        print("SECRETS_VAULT_FILE이 켜져 있음 — 진짜 저장소가 아닐 수 있어 멈춤")
        return 1
    return _vault_new_key(store, store.vault_path(), name, desc, f"dvops:{tid}")


VAULT_HAS_PY = """
import base64, sys
from moonlet_server import secret_store as store
from moonlet_server.config import Settings
name = sys.argv[1]
value = store.values(store.SERVER_PREFIX).get(name)
try:
    ok = value is not None and len(base64.urlsafe_b64decode(value)) == 32
except Exception:
    ok = False
print("있음" if value else "없음", "| 32바이트로 풀림", ok, "| Settings 칸 있음", name[len(store.SERVER_PREFIX):].lower() in Settings.model_fields)
"""


def vault_mix_check():
    """DV-1834: 비밀 토큰 저장소에 설명·값이 섞인 흔적을 기록으로만 본다(읽기 전용). 값·끝 4자·이메일은 찍지 않는다.
    설명에 값이 잘못 들어갔을 수도 있어, 띄어쓰기 없이 이어진 영문·숫자 12자 이상은 길이만 찍는다."""
    import re as _re
    from collections import Counter, defaultdict
    if os.environ.get("SECRETS_VAULT_FILE"):
        print("SECRETS_VAULT_FILE이 켜져 있음 — 진짜 저장소가 아닐 수 있어 멈춤")
        return 1
    store = _vault()
    rows = [{k: e[k] for k in ("name", "description", "updated_at", "updated_by")} for e in store.entries()]  # mask는 버린다
    log = list(reversed(store.audit(10 ** 6)))
    names = {r["name"] for r in rows}

    def who(actor):
        return "앱" if "@" in str(actor) else str(actor)

    def hide(s):
        # 이미 아는 토큰 이름·환경 변수 꼴 이름은 그대로, 그 밖의 긴 글자는 가린다
        return _re.sub(r"[A-Za-z0-9+/=_\-.:@]{12,}",
                       lambda m: m[0] if m[0] in names else f"[이어진 글자 {len(m[0])}자 가림]", s)

    print(f"저장소 {store.vault_path()} · 토큰 {len(rows)}개 · 감사 기록 {len(log)}줄 · 기록 파일 있음 {store.audit_path().exists()}")
    if log:
        print(f"기록 기간 {log[0].get('at')} ~ {log[-1].get('at')}")
    print("누가·무엇:", dict(Counter(f"{who(e.get('actor'))}/{e.get('op')}" for e in log)))
    print("## 앱이 한 것")
    for e in log:
        if who(e.get("actor")) == "앱":
            print(f"{e.get('at')} {e.get('op')} {e.get('name')}{'' if e.get('name') in names else ' (지금은 없음)'}")
    print("## 지금 목록(이름 | 마지막 수정 | 누가 | 설명)")
    for r in rows:
        print(f"{r['name']} | {r['updated_at']} | {who(r['updated_by'])} | {hide(r['description']) or '(빈 설명)'}")
    same = defaultdict(list)
    for r in rows:
        if r["description"].strip():
            same[" ".join(r["description"].split()).lower()].append(r["name"])
    print("## 같은 설명을 쓰는 이름")
    print("\n".join(" = ".join(v) for v in same.values() if len(v) > 1) or "(없음)")
    return 0


def morning_probe(*flags):
    """DV-13622: 배포 클론 코드·가상환경으로 출근 알림 API 넷(bin/morning_probe.py, --sentry면 운영처럼 Sentry를 켜고).
    0 모두 됨 · 1 실패 있음(코드·까닭 출력, 키 값 없음)."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", os.path.join(HOME, "bin", "morning_probe.py"),
                        *[f for f in flags if f == "--sentry"]],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=120)
    print(r.stdout.strip() or r.stderr.strip()[-1500:])
    return r.returncode


def morning_sent(day, db_path="/Users/stella/srv/moonlet/data/moonlet.db", rec_path="/Users/stella/srv/moonlet/data/morning.json"):
    """DV-13622: 그날(YYYY-MM-DD, KST) 출근 알림이 갔나 한 번 봄(waits용, 운영 DB·그날 줄 파일 읽기만).
    찍는 것: 그날 줄(종류·글, AI 됐나)과 메시지 제목·본문·만든 시각, 기기별 전달(플랫폼·상태·채널). 0 메시지 있음 · 1 아직"""
    import sqlite3
    from urllib.parse import quote
    try:
        with open(rec_path) as f:
            rec = json.load(f)
        print("그날 줄:", json.dumps(rec, ensure_ascii=False) if rec.get("day") == day else f"없음(파일은 {rec.get('day')})")
    except (OSError, ValueError) as e:
        print("그날 줄 파일 못 읽음", type(e).__name__)
    db = sqlite3.connect(f"file:{quote(db_path)}?mode=ro", uri=True)
    rows = db.execute("select id, title, body, datetime(created_at, '+9 hours') from messages where kind = 'morning' "
                      "and date(created_at, '+9 hours') = ? order by created_at", (day,)).fetchall()
    for mid, title, body, at in rows:
        print(f"메시지 {at} KST · 제목 {title!r}\n본문:\n{body}")
        for platform, status, channel in db.execute(
                "select d.platform, x.status, x.channel from deliveries x join devices d on d.id = x.device_id where x.message_id = ?", (mid,)):
            print(f"  전달 {platform} · {status} · {channel}")
    db.close()
    print(f"{day} 출근 알림 메시지 {len(rows)}개")
    return 0 if rows else 1


def vault_has(name):
    """배포 클론 서버 코드의 읽기 길(secret_store.values)로 이름이 있는지만 본다(값 안 찍음). 0 있음 · 1 없음."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", VAULT_HAS_PY, name],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=60)
    out = r.stdout.strip()
    print(out if r.returncode == 0 else f"확인 실패(종료 {r.returncode})")
    return 0 if r.returncode == 0 and out.startswith("있음") else 1


STOCK_CHECK_PY = """
import sqlite3
from moonlet_server.config import get_settings
from moonlet_server.stock.crypto import load_kek, seal, unseal
s = get_settings()
kek = load_kek(s.stock_key)
nonce, ct = seal(kek, 1, 1, "fake-id", "fake-secret")
print("가짜 값 잠그고 풀기", unseal(kek, 1, 1, kek.id, nonce, ct) == ("fake-id", "fake-secret"))
db = sqlite3.connect("file:" + s.database_url.removeprefix("sqlite:///") + "?mode=ro", uri=True)
for t in ("stock_credentials", "stock_listings", "stock_orders", "stock_approvers"):
    print(t, db.execute("select count(*) from " + t).fetchone()[0], "행")
print("stock_orders 칸", ",".join(r[1] for r in db.execute("pragma table_info(stock_orders)")))
import inspect
from moonlet_server.stock.orders import Orders
print("확인 기본 검사기", type(inspect.signature(Orders.confirm).parameters["approver"].default).__name__)
print("stock_approvers 칸", ",".join(r[1] for r in db.execute("pragma table_info(stock_approvers)")))
from moonlet_server.stock import attest
from moonlet_server.stock.approvers import KeyApprover, Phones
from moonlet_server.stock.models import StockApprover
k = KeyApprover(s, lambda: 0)
r = StockApprover(id=1, user_id=1, device_id="x", label="x", public_key=b"x", created_ms=1)
r.mac = k.mac(r)
ok = k.genuine(r)
r.public_key = b"y"
print("mac 맞음·고치면 틀림", ok, not k.genuine(r))
print("운영 증명 루트", len(attest.ROOTS), "개 · 주입 없는 검사기", inspect.signature(Phones.__init__).parameters["verify"].default is attest.verify, "· dev_auth", s.dev_auth)
from moonlet_server.ui.registry import ACTIONS
from moonlet_server.routers.ui import SDUI_FEATURES
print("동작", sorted(f"{a}:{b}" for a, b in ACTIONS if a.startswith("stock")), "· 메뉴 켜짐", "stock" in SDUI_FEATURES)
perms = {}  # 역할별 권한 — DV-1818(재시작 seed가 Captain에 stock 한 줄만 더했나)
for role, key in db.execute("select role_key, permission_key from role_permissions"):
    perms.setdefault(role, []).append(key)
for role in sorted(perms):
    print("역할", role, len(perms[role]), ",".join(sorted(perms[role])))
"""


def stock_check():
    """DV-1793: 배포 클론 코드·운영 설정으로 증권 열쇠를 읽어 가짜 값을 메모리에서 잠그고 푼다 + 새 표의 행 수(읽기 전용). 값은 안 찍는다. 0 됨 · 1 안 됨."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", STOCK_CHECK_PY],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=60)
    print(r.stdout.strip() if r.returncode == 0 else f"확인 실패(종료 {r.returncode}) {r.stderr.strip().splitlines()[-1:]}")
    return 0 if r.returncode == 0 and "풀기 True" in r.stdout else 1


def apk_certs(version):
    """DV-1799: 배포한 APK의 서명 인증서(공개 값)와 패키지 이름. 읽기 전용."""
    bt = os.path.expanduser("~/Library/Android/sdk/build-tools/37.0.0")
    apk = os.path.expanduser(f"~/srv/moonlet/data/releases/android/{int(version)}.apk")
    env = dict(os.environ)
    if not os.path.exists(f"{env.get('JAVA_HOME', '')}/bin/java"):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_build
        env["JAVA_HOME"] = dvops_build.JAVA21
    r = subprocess.run([f"{bt}/apksigner", "verify", "--print-certs", apk], env=env, capture_output=True, text=True, timeout=120)
    print((r.stdout + r.stderr).strip())
    p = subprocess.run([f"{bt}/aapt2", "dump", "packagename", apk], capture_output=True, text=True, timeout=60)
    print("package", p.stdout.strip() or p.stderr.strip())
    return r.returncode


VAULT_VERIFY_PY = """
from moonlet_server.config import get_settings
from moonlet_server import secret_store as store

get_settings.cache_clear()
settings = get_settings()
vault_value = store.get("MOONLET_JWT_SECRET")
print("vault_mask", store.mask(vault_value) if vault_value else None)
print("settings_mask", store.mask(settings.jwt_secret))
print("match", vault_value is not None and settings.jwt_secret == vault_value)
"""


def vault_verify_jwt():
    """UP-219 답 B 확인(DV-559): 배포 클론 코드로 get_settings()를 실제로 다시 불러 jwt_secret이 저장소 값과 같은지 본다
    (끝 4자 마스크만 찍음 — secret_store.mask()는 화면에도 쓰는 공개 표시, 원래 값은 안 찍음). 0 같음 · 1 다름(사람 판단, 손대지 않음)."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", VAULT_VERIFY_PY],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=60)
    out = (r.stdout + r.stderr).strip()
    print(out)
    return 0 if r.returncode == 0 and "match True" in out else 1


STARTUP_CHECK_PY = """
import sys
from moonlet_server import config

config._apply_vault_env()
settings = config.Settings(_env_file=sys.argv[1])
problems = config.startup_problems(settings)
print("dev_auth", settings.dev_auth, "google_ids", len(settings.google_client_id_list),
      "jwt_bytes>=min", len(settings.jwt_secret.encode()) >= config.MIN_JWT_SECRET_BYTES)
print("problems", problems)
"""


def startup_check(tree):
    """issue #818: 머지 전에 새 시작 검사가 운영 설정을 거부하지 않는지 본다(운영 서버가 재시작 뒤 안 뜨는 일을 막음).
    <트리> 코드로 배포 클론의 server/.env(운영 server.env symlink)와 비밀 저장소를 읽어 검사만 한다 — 값·길이는 찍지 않는다."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    env = {k: v for k, v in os.environ.items() if not k.startswith("MOONLET_")}
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{tree}/server", "python", "-c", STARTUP_CHECK_PY, f"{APP}/server/.env"],
                       cwd=f"{tree}/server", capture_output=True, text=True, timeout=120, env=env)
    out = (r.stdout + r.stderr).strip()
    print(out)
    return 0 if r.returncode == 0 and "problems []" in out else 1


def lan_ip():
    """맥미니 LAN IP가 고정인지 조사한다(읽기 전용, 아무것도 바꾸지 않음). DV-468(LEADER-503).
    networksetup으로 서비스별 IP 설정 방식을 보고, ipconfig getifaddr로 지금 쓰는 IP, DHCP면 getpacket으로 임대 정보를 본다."""
    code, ports = run("networksetup", "-listallhardwareports")
    print("## networksetup -listallhardwareports")
    print(ports)
    code, services = run("networksetup", "-listallnetworkservices")
    print("\n## networksetup -listallnetworkservices")
    print(services)
    for svc in [s for s in services.splitlines()[1:] if s.strip() and not s.startswith("*")]:
        code, info = run("networksetup", "-getinfo", svc)
        print(f"\n## networksetup -getinfo {svc}")
        print(info)
    for iface in ("en0", "en1"):
        code, ip = run("ipconfig", "getifaddr", iface)
        print(f"\n## ipconfig getifaddr {iface} -> {ip!r} (종료 {code})")
        if code == 0 and ip:
            code2, packet = run("ipconfig", "getpacket", iface)
            print(f"## ipconfig getpacket {iface}")
            print(packet)
            code3, ssid = run("networksetup", "-getairportnetwork", iface)
            print(f"## networksetup -getairportnetwork {iface} -> {ssid!r} (종료 {code3})")
    return 0


def dns_check(private_ip, *extra_ns):
    """공유기 DNS가 사설 IP 응답(rebinding)을 막는지 조사한다(읽기 전용, DNS·공유기를 바꾸지 않음). DV-468(LEADER-503).
    scutil --dns로 맥미니가 쓰는 DNS 서버를 찾고, 이미 있는 공개 서비스 <private_ip>.sslip.io로 그 서버와 1.1.1.1을 묻어 비교한다.
    extra_ns: scutil에 안 나와도 함께 시험할 IP(예: 공유기 자체 주소)."""
    code, scutil_out = run("scutil", "--dns")
    print("## scutil --dns (처음 40줄)")
    print("\n".join(scutil_out.splitlines()[:40]))
    nss = sorted(set(re.findall(r"nameserver\[\d+\]\s*:\s*([0-9.]+)", scutil_out)) | set(extra_ns))
    print(f"\n## 시험할 DNS 서버(scutil + 추가): {nss}")
    name = f"{private_ip}.sslip.io"
    for ns in nss:
        code, out = run("dig", f"@{ns}", name, "+short", "+time=3", "+tries=1")
        print(f"\n## dig @{ns} {name} +short -> {out!r} (종료 {code})")
    code, pub = run("dig", "@1.1.1.1", name, "+short", "+time=3", "+tries=1")
    print(f"\n## dig @1.1.1.1 {name} +short -> {pub!r} (종료 {code})")
    return 0


def cf_config():
    """cloudflared 버전·실행 중인 서비스·설정 파일(토큰 줄 가림)·나가는 경로를 본다(읽기 전용, 아무것도 안 바꿈). DV-485(LEADER-503).
    config.yml·credentials 파일 자체는 안 읽고 경로만 적는다(비밀 값이라 층 규칙 2절에 따라 내용은 안 본다)."""
    code, ver = run("cloudflared", "--version")
    print(f"## cloudflared --version (종료 {code})\n{ver}")

    code, ls = run("launchctl", "list")
    lines = [l for l in ls.splitlines() if "cloudflare" in l.lower()]
    print(f"\n## launchctl list | cloudflare 포함 줄\n" + ("\n".join(lines) if lines else "(없음 — 종료 " + str(code) + ")"))
    for line in lines:
        label = line.split()[-1]
        code, info = run("launchctl", "print", f"gui/501/{label}")
        print(f"\n## launchctl print gui/501/{label}")
        print(info)

    code, procs = run("ps", "-axo", "pid,etime,command")
    cf_procs = [l for l in procs.splitlines() if "cloudflared" in l and "grep" not in l]
    print("\n## ps에서 cloudflared 프로세스(실행 시간 포함)")
    print("\n".join(cf_procs) if cf_procs else "(없음)")

    cfg_dir = os.path.expanduser("~/.cloudflared")
    print(f"\n## {cfg_dir} 안의 파일 이름·크기·수정 시각(내용은 안 읽음, 비밀 파일일 수 있어서)")
    if os.path.isdir(cfg_dir):
        for name in sorted(os.listdir(cfg_dir)):
            full = os.path.join(cfg_dir, name)
            try:
                st = os.stat(full)
                print(f"{name}\t{st.st_size}B\t{datetime.fromtimestamp(st.st_mtime)}")
            except OSError as e:
                print(f"{name}\t(stat 실패: {e})")
    else:
        print("(디렉터리 없음)")

    cfg_path = os.path.join(cfg_dir, "config.yaml")
    print(f"\n## {cfg_path}의 protocol·hostname 줄만(토큰·credentials-file·tunnel id 줄은 비밀일 수 있어 안 봄)")
    if os.path.isfile(cfg_path):
        with open(cfg_path) as f:
            safe_lines = [l.rstrip() for l in f if re.search(r"^\s*-?\s*(protocol|hostname|service)\s*:", l)]
        print("\n".join(safe_lines) if safe_lines else "(protocol·hostname·service 줄 없음)")
    else:
        print("(파일 없음)")

    code, route = run("route", "get", "moonlet.stella-forge.com")
    print(f"\n## route get moonlet.stella-forge.com (나가는 경로가 어느 인터페이스를 타는지, 종료 {code})")
    print(route)
    code, route4 = run("route", "get", "1.1.1.1")
    print(f"\n## route get 1.1.1.1 (비교용 기본 경로, 종료 {code})")
    print(route4)
    return 0


def cf_set_protocol(mode):
    """config.yaml 맨 위에 protocol 줄을 추가(http2)/제거(remove)한다(DV-490, UP-205).
    먼저 타임스탬프 백업을 만든다. 내용은 줄 단위로 읽어 그대로 옮겨 쓰기만 하고(protocol 줄 제외) 찍지 않는다 — 비밀 줄이 섞여 있어서."""
    cfg_path = os.path.expanduser("~/.cloudflared/config.yaml")
    if not os.path.isfile(cfg_path):
        print("설정 파일 없음")
        return 1
    backup = f"{cfg_path}.bak-{time.strftime('%Y%m%d-%H%M%S')}"
    shutil.copy2(cfg_path, backup)
    with open(cfg_path) as f:
        lines = f.readlines()
    lines = [l for l in lines if not re.match(r"^\s*protocol\s*:", l)]
    if mode == "http2":
        lines.insert(0, "protocol: http2\n")
    with open(cfg_path, "w") as f:
        f.writelines(lines)
    print(f"백업: {os.path.basename(backup)}")
    print(f"protocol 줄: {'http2 추가' if mode == 'http2' else '제거'} (전체 {len(lines)}줄, 내용은 안 찍음)")
    return 0


def cf_restore(backup_name):
    """~/.cloudflared/ 안의 백업 파일을 config.yaml로 되돌린다(DV-490). 내용은 안 읽는다(복사만)."""
    cfg_dir = os.path.expanduser("~/.cloudflared")
    cfg_path = os.path.join(cfg_dir, "config.yaml")
    backup = os.path.join(cfg_dir, os.path.basename(backup_name))
    if not os.path.isfile(backup):
        print(f"백업 없음: {backup}")
        return 1
    shutil.copy2(backup, cfg_path)
    print(f"되돌림: {os.path.basename(backup)} -> config.yaml")
    return 0


def cf_restart():
    """cloudflared launchd 서비스를 kickstart -k로 재시작한다(DV-490). 다섯 서비스가 잠깐 끊긴다."""
    code, out = run("launchctl", "kickstart", "-k", "gui/501/com.cloudflare.cloudflared")
    print(out if out else f"[kickstart 종료 {code}]")
    return 0 if code == 0 else 1


def release_files():
    """releases/ 아래 모든 파일의 이름·크기(바이트) — 배포 파일 크기 확인용(읽기 전용)."""
    out = []
    for p in ("android", "desktop", "windows"):
        d = f"{RELEASES}/{p}"
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            full = os.path.join(d, name)
            if os.path.isfile(full):
                out.append({"platform": p, "name": name, "bytes": os.path.getsize(full)})
    print(json.dumps(out, ensure_ascii=False))
    return 0


SECRET_LINKS = {  # 작업본 경로 → 비밀 파일. 링크만 만들고 내용은 읽지 않는다
    f"{C}/.secrets": "/Users/stella/srv/moonlet/secrets",
    f"{C}/server/.env": "/Users/stella/srv/moonlet/server.env",
    f"{C}/client/local.properties": "/Users/stella/srv/moonlet/client.local.properties",
}


def release_prep(tid):
    """앱 배포 2)~4): 작업본 main 깨끗 → ff-only → 비밀 symlink → 다시 깨끗 → 전 값 저장 · 현재 versionName."""
    try:
        branch = run("git", "-C", C, "branch", "--show-current", check=True)[1]
        if branch != "main" or run("git", "-C", C, "status", "--porcelain", check=True)[1]:
            raise RuntimeError(f"작업본이 main에서 깨끗하지 않음(브랜치 {branch})")
        for left in (3, 2, 1, 0):  # GitHub SSH가 간헐로 publickey 거절(DV-1813) — fetch는 다시 불러도 안전
            if run("git", "-C", C, "fetch", "--quiet", "origin", check=left == 0)[0] == 0:
                break
            time.sleep(5)
        run("git", "-C", C, "merge", "--ff-only", "origin/main", check=True)
        for link, target in SECRET_LINKS.items():
            if not os.path.lexists(link):
                os.symlink(target, link)
        dirty = run("git", "-C", C, "status", "--porcelain", check=True)[1]
        if dirty:
            raise RuntimeError(f"symlink 뒤 작업본이 깨끗하지 않음:\n{dirty}")
        # 게시된 version_code보다 작으면 지난 버전 PR이 main에 안 들어간 것 — 그대로 돌리면 같은 번호로 다시 게시된다(DV-199)
        for app in VERSION_FILES:  # 앱 이름 = 릴리스 플랫폼(android·desktop=macOS·windows)
            code = version_props(app)[0]
            with open(f"{RELEASES}/{app}/latest.json") as f:
                pub = json.load(f).get("version_code") or 0
            if code < pub:
                raise RuntimeError(f"{app} versionCode {code} < 게시된 version_code {pub} — 지난 버전 PR이 main에 없음"
                                   f"(release-catchup {app}로 맞추고 버전 PR부터 머지)")
    except (RuntimeError, OSError, ValueError, IndexError, KeyError) as ex:
        print(f"[앱 배포 준비 실패]\n{ex}")
        return 1
    # 실을 내용은 위 ff-only에서 정해진다 — P0·release_app도 여기를 거치니 보류 PR이 실린 앱은 여기서 뺀다(AR-37)
    changed, held = [], []
    for app, paths in APP_PATHS.items():
        last = last_release(app, "HEAD")
        if run("git", "-C", C, "diff", "--stat", last, "HEAD", "--", *paths)[1]:
            changed.append(app)
            h = held_prs(f"{last}..HEAD", paths)
            if h:
                held.append(app)
                print(f"[앱 배포 보류] {app} — {', '.join(h)} 보류 — 이 앱은 배포하지 않음")
    if held and len(held) == len(changed):
        return 3
    print("HEAD " + run("git", "-C", C, "rev-parse", "--short", "HEAD")[1])
    for app in VERSION_FILES:
        code, name = version_props(app)
        print(f"{app} versionName {name} (versionCode {code}){' — 변경 있음' if app in changed and app not in held else ''}")
    return release_state(f"{HOME}/tmp/rel-{tid}.json")


def release_catchup(app):
    """게시된 latest.json 값으로 version.properties를 맞춘다(끊긴 실행이 게시만 하고 커밋을 못 넣은 경우, DV-199·DV-392류).
    새 빌드·게시는 하지 않는다 — 커밋·PR은 이어서 손으로."""
    with open(f"{RELEASES}/{app}/latest.json") as f:
        d = json.load(f)
    code, name = d["version_code"], d["version_name"]
    path = f"{C}/{VERSION_FILES[app]}"
    with open(path) as f:
        lines = f.readlines()
    out = []
    for line in lines:
        if line.startswith("versionCode="):
            out.append(f"versionCode={code}\n")
        elif line.startswith("versionName="):
            out.append(f"versionName={name}\n")
        else:
            out.append(line)
    with open(path, "w") as f:
        f.writelines(out)
    print(f"{app} {os.path.basename(path)}: versionCode={code} versionName={name} (게시된 값으로 맞춤)")
    return 0


def release_verify(before_path, pairs):
    with open(before_path) as f:
        before = json.load(f)
    now = {}
    for p in ("android", "desktop", "windows"):
        with open(f"{RELEASES}/{p}/latest.json") as f:
            now[p] = json.load(f)
    bad = 0
    for pair in pairs:
        app, ver = pair.split("=", 1)
        # 버전 파일(스크립트가 게시 뒤 올림)과 같고 전보다 올랐는지 — Windows는 나눌 때 한 번 번호를 건너뛰었다(44 → 46, DV-525)
        b, n, local = before[app], now[app], version_props(app)[0]
        ok = n.get("version_code") == local > b["version_code"] and n.get("version_name") == ver
        bad += not ok
        print(f"{app}: version_code {b['version_code']} → {n.get('version_code')} (버전 파일 {local}), "
              f"version_name {n.get('version_name')} (기대 {ver}) {'맞음' if ok else '다름'}")
        # 게시 때 남는 버전별 변경 목록(PR #752, LEADER-970) — 실패로 치지 않고 있는지만 알린다(결과에 적는다, DV-1431)
        rows = []
        try:
            with open(f"{RELEASES}/{app}/changes.jsonl") as f:
                rows = [json.loads(ln) for ln in f if ln.strip()]
        except (OSError, ValueError):
            pass
        got = next((r for r in rows if r.get("version_name") == ver), None)
        print(f"{app}: changes.jsonl {ver} " + (f"있음(변경 {len(got.get('changes') or [])}개)" if got
                                               else "없음 — 버전 상세가 git 재계산·'기록 없음'으로 보임(결과에 적고 조사)"))
    return 1 if bad else 0


RUNS = f"{WORK}/release-run"
RUN_WAIT = 540  # 도구 한도(10분)보다 짧게 — 넘으면 20을 돌려주고 같은 명령으로 다시 기다린다


def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except (OSError, TypeError):
        return False


def _run_state(tid, app):
    base = f"{RUNS}/{tid}-{app}"
    try:
        with open(f"{base}.json") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return base, None, None
    try:
        with open(f"{base}.rc") as f:
            rc = int(f.read().strip())
    except (OSError, ValueError):
        rc = None
    return base, st, rc


def release_run(tid, app, args):
    """배포 스크립트를 Claude 실행과 떨어진 프로세스(새 세션)로 띄우고 끝날 때까지 RUN_WAIT초 기다린다(DV-566).
    Claude의 run_in_background는 실행이 끝나면 함께 죽어서, 깨어날 때마다 처음부터 다시 걸었다(DV-562: 같은 1.0.46 Windows 빌드 9번).
    이미 이 티켓·앱으로 띄운 것이 있으면 다시 띄우지 않고 그것을 기다리거나 결과만 돌려준다.
    종료: 스크립트 종료 코드(0 게시 · 1 실패 · 3 게시 전 멈춤 · 4 한쪽만) · 20 아직 진행 중(같은 명령으로 다시) ·
    1 문구가 앞 버전과 같음(띄우지 않음) · 1 앞 프로세스가 끝 기록 없이 사라짐(다시 띄우지 않음 — 사람 아닌 /Leader에 report)."""
    script = {"android": "scripts/release-android.sh", "desktop": "scripts/release-desktop.sh"}[app]
    base, st, rc = _run_state(tid, app)
    if st is None:
        # 변경 내용은 이 배포에 실린 PR로 매번 새로 쓴다 — 앞 버전 문구를 그대로 옮기면 띄우지 않는다(LEADER-572)
        notes = args[1] if app == "android" else args[0]
        only = args[args.index("--only") + 1] if "--only" in args else None
        plats = ["android"] if app == "android" else {"mac": ["desktop"], "windows": ["windows"]}.get(only, ["desktop", "windows"])
        for p in plats:
            with open(f"{RELEASES}/{p}/latest.json") as f:
                prev = json.load(f)
            if notes.strip() == (prev.get("notes") or "").strip():
                print(f"✘ 변경 내용이 {p} {prev.get('version_name')}의 문구와 같음 — release-due의 커밋(PR)으로 새로 쓴다. 띄우지 않았다")
                return 1
        os.makedirs(RUNS, exist_ok=True)
        with open(f"{base}.log", "w") as log:
            p = subprocess.Popen(["sh", "-c", '"$@"; echo $? > "$RC"', "sh", script, *args], cwd=C,
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                 start_new_session=True, env=_quiet_jvm({**os.environ, "RC": f"{base}.rc"}))
        st = {"tid": tid, "app": app, "pid": p.pid, "args": args, "started": time.time()}
        with open(f"{base}.json", "w") as f:
            json.dump(st, f, ensure_ascii=False)
        print(f"띄움: {script} (pid {p.pid}, 로그 {base}.log)")
    else:
        print(f"이미 띄운 배포를 이어 본다: pid {st['pid']}, {int((time.time() - st['started']) // 60)}분 전 시작 — 다시 띄우지 않는다")
    end = time.time() + RUN_WAIT
    while rc is None and _alive(st["pid"]) and time.time() < end:
        time.sleep(max(0.5, min(10, end - time.time())))
        rc = _run_state(tid, app)[2]
    if rc is None and not _alive(st["pid"]):
        time.sleep(1)  # 막 끝나며 rc를 쓰는 중일 수 있다
        rc = _run_state(tid, app)[2]
    with open(f"{base}.log") as f:
        tail = f.read().splitlines()[-40:]
    print("\n".join(tail))
    if rc is not None:
        print(f"끝남: 종료 {rc}")
        # 5·6은 Moonlet 배포 잠금(PR #406)이 낸 것 — 실패가 아니다
        if rc == 5:
            print("다른 배포('지금 배포' 버튼 등)가 그 플랫폼 잠금을 쥐고 있음 — 앱 배포 남음(다른 배포 중). 끝나면 release-due로 다시 본다")
        elif rc == 6:
            print("다른 배포가 막 이 번호를 게시함 — 버전 파일이 뒤처짐. release-prep부터 다시(실패 아님)")
        return rc
    if _alive(st["pid"]):
        print(f"진행 중({int((time.time() - st['started']) // 60)}분째) — 같은 명령으로 다시 기다린다(실행을 끝내도 배포는 계속 돈다)")
        return 20
    print("✘ 배포 프로세스가 끝 기록 없이 사라짐 — 다시 띄우지 않는다(Actions 중복 빌드). latest.json으로 게시 여부를 본다")
    return 1


def _flock_held(path):
    """Moonlet scripts/release-lock.sh(macOS lockf = flock)가 쥔 잠금인지 — 잠깐 잡아 보고 바로 놓는다."""
    import fcntl
    try:
        fd = os.open(path, os.O_RDONLY)
    except FileNotFoundError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    except BlockingIOError:
        return True
    finally:
        os.close(fd)


def running_release(exclude=""):
    """다른 티켓이 띄워 아직 도는 배포(티켓 ID) — release-gate가 claude를 깨우지 않게."""
    if not os.path.isdir(RUNS):
        return None
    for n in os.listdir(RUNS):
        if n.endswith(".json"):
            tid, app = n[:-5].rsplit("-", 1)
            _, st, rc = _run_state(tid, app)
            if tid != exclude and st and rc is None and _alive(st["pid"]):
                return tid
    return None


def _cc_token():
    try:
        with open(CC_TOKEN) as f:
            return f.read().strip() or None
    except OSError:
        return None


def _cc_req(method, path, body=None, timeout=15):
    """세션 엔진(127.0.0.1:8793) HTTP API를 토큰으로 부른다. (상태코드, 응답 json|원문)."""
    import urllib.error
    import urllib.request
    token = _cc_token()
    if not token:
        return 0, "토큰 파일 없음"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(CC_URL + path, data=data, method=method,
                                  headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")
    except OSError as e:
        return 0, str(e)


def cc_busy(only=None):
    """LEADER-916: 'AI 사용량' 업데이트 대기가 세는 도는 대화(agent_updates.turns와 같은 질문 — backend마다 running·queued ×
    griffin·tf_module, limit 50)를 운영 엔진에 물어 찍는다(읽기 전용).
    DV-14041: backend 하나를 주면 그것만 보고, 도는 대화가 0이면 0 · 있으면 1(waits add용)."""
    rc = 0
    for b in ([only] if only else ("claude", "codex", "kimi", "opencode", "grok")):
        n = {}
        for st in ("running", "queued"):
            for sc in ("griffin", "tf_module"):
                code, r = _cc_req("GET", f"/v1/sessions?status={st}&limit=50&backend={b}&scope={sc}")
                if code != 200:
                    print(f"{b} {st} {sc}: {code} {r}")
                    rc = 1
                    continue
                n[f"{st}/{sc}"] = len(r)
        print(f"{b}: 합 {sum(n.values())} {n}")
        if only and sum(n.values()):
            rc = 1
    return rc


def cc_health(limit=20):
    last = None
    for _ in range(limit):
        code, body = _cc_req("GET", "/v1/health")
        if code == 200:
            return True, body
        last = f"{code} {body}"
        time.sleep(1)
    return False, last


def cc_install(tid):
    """엔진 plist 설치 → bootstrap → /v1/health 확인(설계 14절 D1, UP-187)."""
    import shutil
    import stat
    try:
        os.makedirs(os.path.dirname(CC_PLIST_DST), exist_ok=True)
        shutil.copyfile(CC_PLIST_SRC, CC_PLIST_DST)
        run("launchctl", "bootout", f"gui/501/{CC_LABEL}")  # 이미 떠 있으면 내리고 새로(없으면 실패해도 무시)
        code, out = run("launchctl", "bootstrap", "gui/501", CC_PLIST_DST)
        if code != 0 and "already" not in out.lower():
            raise RuntimeError(f"bootstrap 실패(종료 {code}): {out}")
        run("launchctl", "enable", f"gui/501/{CC_LABEL}")
        run("launchctl", "kickstart", "-k", f"gui/501/{CC_LABEL}")
        ok, h = cc_health()
        if not ok:
            raise RuntimeError(f"/v1/health 확인 실패: {h}")
        perm = oct(stat.S_IMODE(os.stat(CC_TOKEN).st_mode)) if os.path.exists(CC_TOKEN) else "없음"
        print(f"설치됨 plist={CC_PLIST_DST}\nhealth={json.dumps(h, ensure_ascii=False)}\ntoken_perm={perm}")
        return 0
    except (RuntimeError, OSError) as ex:
        print(f"[엔진 설치 실패]\n{ex}")
        return 1


CC_PATHS = ("server/moonlet_server/ccengine/", "server/run-ccengine.sh", "server/pyproject.toml", "server/uv.lock")


def cc_restart(old, wait=7 * 60):
    """설계 6.2(상시 승인 UP-188): 배포 클론 <old>..HEAD에서 엔진 경로가 바뀌었으면 도는 턴이 빌 때까지 최대 <wait>초 기다려
    엔진을 재시작하고 /v1/health를 본다. 안 바뀌었으면 하지 않는다. 0 재시작함·불필요 · 1 실패
    · 4 끝까지 턴이 돌아 재시작 안 함(끊지 않는다 — DV-878, 같은 명령을 다시). 도구 한도 10분 안에 끝나게 기본 7분."""
    changed = run("git", "-C", APP, "diff", "--name-only", f"{old}..HEAD", "--", *CC_PATHS)[1]
    if not changed:
        print(f"엔진 재시작 불필요({old[:7]}..HEAD에 엔진 경로 변경 없음)")
        return 0
    print("엔진 경로 변경:\n" + changed)
    end, busy = time.time() + wait, None
    while True:
        ok, h = cc_health(limit=5)
        busy = (h.get("running", 0) + h.get("queued", 0)) if ok and isinstance(h, dict) else None
        if busy == 0 or time.time() >= end:
            break
        time.sleep(15)
    if busy:  # 재시작하면 도는 턴이 interrupted로 끊긴다(store.recover) — 끊지 않고 미룬다
        print(f"엔진 재시작 남음(도는 턴 {busy}개, {wait}초 기다림) — `cc-restart {old}` 다시 {time.strftime('%H:%M:%S')}")
        return 4
    cut = busy or 0
    code, out = run("launchctl", "kickstart", "-k", f"gui/501/{CC_LABEL}")
    ok, h = cc_health()
    print(f"kickstart 종료 {code} {out}\n/v1/health {'ok' if ok else '실패'} {json.dumps(h, ensure_ascii=False)}\n"
          f"끊긴 턴 {cut}개(기다린 뒤 남은 running+queued) 시각 {time.strftime('%H:%M:%S')}")
    return 0 if code == 0 and ok else 1


def cc_wait_engine_idle(limit):
    """도는 턴(running+queued)이 빌 때까지 최대 <limit>초 기다린다. 0 빔 · 1 시간 끝(DV-536: 실행의 도구 한도 10분 안에서 나눠 기다리기)."""
    end = time.time() + limit
    while True:
        ok, h = cc_health(limit=5)
        busy = (h.get("running", 0) + h.get("queued", 0)) if ok and isinstance(h, dict) else None
        print(f"{time.strftime('%H:%M:%S')} busy={busy}", flush=True)
        if busy == 0:
            return 0
        if time.time() >= end:
            return 1
        time.sleep(15)


def cc_status():
    """launchctl 상태 + /v1/health를 한 번에 찍는다(읽기 전용)."""
    code, out = run("launchctl", "print", f"gui/501/{CC_LABEL}")
    info = {}
    for key in ("state", "pid", "last exit code"):
        for line in out.splitlines():
            if line.strip().startswith(key):
                info[key] = line.split("=", 1)[-1].strip()
    ok, h = cc_health(limit=5)
    print(json.dumps({"launchctl_exit": code, "launchctl": info, "health_ok": ok, "health": h}, ensure_ascii=False))
    return 0 if ok else 1


SVC_PATHS = {"com.stellaforge.moonlet.server": ("server/",), CC_LABEL: CC_PATHS,
             "com.stellaforge.moonlet.lanproxy": ("ops/caddy/",)}
SVC_LABELS = tuple(SVC_PATHS)


def svc_age():
    """DV-878: 배포 클론에서 도는 launchd 서비스마다 pid·시작 시각을 배포 클론의 마지막 pull 시각과 비교한다(읽기 전용).
    시작 뒤 pull이 있었으면 그 사이 바뀐 파일 수를 찍는다(엔진은 CC_PATHS만). 0 모두 최신 · 1 시작 뒤 pull 있음."""
    pulls = run("git", "-C", APP, "reflog", "--date=unix", "--format=%gd %H", "-n", "200")[1].splitlines()
    pulls = [(int(l.split("@{")[1].split("}")[0]), l.split()[1]) for l in pulls if "@{" in l]
    stale = 0
    for label in SVC_LABELS:
        out = run("launchctl", "print", f"gui/501/{label}")[1]
        pid = next((l.split("=", 1)[1].strip() for l in out.splitlines() if l.strip().startswith("pid =")), None)
        if not pid:
            print(f"{label}\tpid 없음")
            continue
        lstart = run("env", "LC_ALL=C", "ps", "-o", "lstart=", "-p", pid)[1]  # 한국어 locale이면 strptime이 못 읽는다
        started = int(datetime.strptime(lstart.strip(), "%a %b %d %H:%M:%S %Y").timestamp())
        after = [h for t, h in pulls if t > started]  # 시작 뒤 pull들(최신순)
        line = f"{label}\tpid {pid}\t시작 {datetime.fromtimestamp(started)}"
        if after:
            base = next((h for t, h in pulls if t <= started), None)  # 시작 때 HEAD
            paths = SVC_PATHS[label]
            diff = run("git", "-C", APP, "diff", "--name-only", f"{base}..HEAD", "--", *paths)[1] if base else "(시작 때 HEAD 모름)"
            line += f"\t시작 뒤 pull {len(after)}번, 시작 때 {base and base[:7]} → HEAD, 바뀐 파일 {len(diff.splitlines())}개"
            if label == CC_LABEL and diff:
                line += "\n" + diff
            stale += bool(diff)
        else:
            line += "\t시작 뒤 pull 없음(최신)"
        print(line)
    if pulls:
        print(f"마지막 pull {datetime.fromtimestamp(pulls[0][0])} HEAD {pulls[0][1][:7]}")
    return 1 if stale else 0


def cc_bootout():
    code, out = run("launchctl", "bootout", f"gui/501/{CC_LABEL}")
    print(out or f"내림(종료 {code})")
    return 0


def _cc_wait_idle(sid, limit=180):
    end = time.time() + limit
    while time.time() < end:
        code, info = _cc_req("GET", f"/v1/sessions/{sid}")
        if code != 200:
            raise RuntimeError(f"세션 조회 실패 {code} {info}")
        for ask in info["asks"]:
            choice = (ask["payload"].get("choices") or ["main"])[0]
            print(f"ASK {ask['kind']} {ask['payload'].get('summary')} -> answer {choice}")
            _cc_req("POST", f"/v1/asks/{ask['id']}", {"choice": choice})
        if info["session"]["status"] == "idle":
            return info
        time.sleep(1)
    raise RuntimeError("세션이 idle로 안 돌아옴(timeout)")


def cc_live_test(tid):
    """설치한 진짜 엔진으로 진짜 claude 세션 한 번(설계 15.3, DV-375). 시험 레포·세션은 끝나면 지운다."""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}"
    repo = f"{run_dir}/demo"
    rid = sid = None
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write("# DV-375 시험 레포\n둘째 줄\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)

        code, h = _cc_req("GET", "/v1/health")
        print(f"health {code} {h}")

        code, rrepo = _cc_req("POST", "/v1/repos", {"path": repo, "name": f"dv375-smoke-{tid}"})
        print(f"add_repo {code} {rrepo}")
        if code != 200:
            raise RuntimeError("레포 등록 실패")
        rid = rrepo["id"]

        code, rsession = _cc_req("POST", "/v1/sessions", {
            "repo_id": rid, "text": "README.md 첫 줄만 그대로 읽어서 답해. 다른 말은 하지 마.", "model": "haiku"})
        print(f"create_session {code} {rsession}")
        if code != 200:
            raise RuntimeError("세션 시작 실패")
        sid = rsession["session"]["id"]

        info = _cc_wait_idle(sid)
        print(f"첫 턴 끝 status={info['session']['status']} line={info['session']['last_line']!r}")

        code, _ = _cc_req("POST", f"/v1/sessions/{sid}/messages",
                          {"text": "고마워. 1부터 20까지 하나씩 숫자를 세면서 각 숫자마다 한 문장씩 아무 말이나 덧붙여 줘."})
        print(f"continue {code}")
        time.sleep(3)
        code, sinfo = _cc_req("GET", f"/v1/sessions/{sid}")
        print(f"running 중 status={sinfo['session']['status']} live={bool(sinfo.get('live'))}")

        code, _ = _cc_req("POST", f"/v1/sessions/{sid}/stop")
        print(f"stop {code}")
        info = _cc_wait_idle(sid, limit=30)
        print(f"중지 뒤 status={info['session']['status']}")

        code, events = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        kinds = sorted({e["kind"] for e in events}) if isinstance(events, list) else events
        print(f"이벤트 {len(events) if isinstance(events, list) else '?'}개 종류={kinds}")

        code, _ = _cc_req("POST", f"/v1/sessions/{sid}/close")
        print(f"close {code}")
        return 0
    except (RuntimeError, OSError) as ex:
        print(f"[진짜 세션 시험 실패]\n{ex}")
        return 1
    finally:
        if rid is not None:
            code, out = _cc_req("DELETE", f"/v1/repos/{rid}")
            print(f"delete_repo {code} {out}")
        if sid is not None:
            print(cc_purge_session(sid))
        sh.rmtree(run_dir, ignore_errors=True)
        print(f"정리함: {run_dir}")


def cc_live_regen(tid):
    """LEADER-641(DV-652): 진짜 claude로 [다시 받기] — ① 암호를 기억시킴 ② 암호를 물음 ③ regenerate ④ 이어 말하기.
    답 줄에 uuid가 남는지, ③이 앞 답(①)에서 갈라 낸 새 대화(새 session ID)로 같은 질문에 답하는지(암호를 기억 = 문맥이 이어짐),
    ④가 그 새 대화를 잇는지(같은 ID) 본다. 시험 레포·세션은 끝나면 지운다. 0 됨 · 1 다름."""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}-regen"
    repo = f"{run_dir}/demo"
    rid = sid = None

    def turn_ids(evs):
        return [e["data"].get("claude_session_id") for e in evs if e["kind"] == "turn_start"]
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write("# 다시 받기 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, rrepo = _cc_req("POST", "/v1/repos", {"path": repo, "name": f"regen-smoke-{tid}"})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {rrepo}")
        rid = rrepo["id"]
        code, rs = _cc_req("POST", "/v1/sessions", {
            "repo_id": rid, "model": "haiku", "text": "내가 좋아하는 과일은 '노란사과'야. 기억해. 도구는 쓰지 말고 '알겠어'라고만 답해."})
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {rs}")
        sid = rs["session"]["id"]
        _cc_wait_idle(sid)
        _cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": "내가 좋아하는 과일이 뭐였지? 도구 없이 그 이름 한 단어만 답해."})
        _cc_wait_idle(sid)
        code, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        texts = [e for e in evs if e["kind"] == "text"]
        print("②까지 답:", [(t["data"]["text"][:40], bool(t["data"].get("uuid")), t["data"].get("session")) for t in texts])
        code, info = _cc_req("GET", f"/v1/sessions/{sid}")
        print(f"regen 가능={info['session'].get('regen')}")
        code, r = _cc_req("POST", f"/v1/sessions/{sid}/regenerate")
        print(f"regenerate {code} {r}")
        if code != 200:
            raise RuntimeError("regenerate 거절")
        _cc_wait_idle(sid)
        code, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        ends = [e["data"] for e in evs if e["kind"] == "turn_end"]
        new = [e["data"]["text"] for e in evs if e["kind"] == "text"][-1]
        ids = turn_ids(evs)
        print(f"③ 턴 끝={ends[-1].get('status')} {ends[-1].get('error') or ''} 새 답={new[:60]!r}")
        print(f"대화 ID: {ids}")
        _cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": "방금 말한 과일 이름을 한 번 더 한 단어로."})
        _cc_wait_idle(sid)
        code, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        last = [e["data"]["text"] for e in evs if e["kind"] == "text"][-1]
        ids4 = turn_ids(evs)
        print(f"④ 답={last[:60]!r} 대화 ID: {ids4}")
        ok = (all(t["data"].get("uuid") for t in texts) and ends[-1].get("status") == "ok" and "노란사과" in new
              and len(ids) >= 3 and ids[2] not in (ids[0], ids[1]) and ids4[-1] == ids[2] and "노란사과" in last)
        print("결과:", "됨" if ok else "다름")
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, IndexError, TypeError) as ex:
        print(f"[다시 받기 시험 실패]\n{ex!r}")
        return 1
    finally:
        if sid is not None:
            _cc_req("POST", f"/v1/sessions/{sid}/close")
        if rid is not None:
            print("delete_repo", *_cc_req("DELETE", f"/v1/repos/{rid}"))
        if sid is not None:
            print(cc_purge_session(sid))
        sh.rmtree(run_dir, ignore_errors=True)


def cc_live_context(tid):
    """DV-429: 진짜 claude로 턴 끝 줄의 컨텍스트 값(context_tokens·context_window)이 오는지, `/compact` 뒤 다시 잡히는지.
    턴 ① 읽기 → ② /compact → ③ 읽기. 턴 끝마다 값과 남은 %를 찍는다. ①·③에 두 값이 다 있으면 0."""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}-ctx"
    repo = f"{run_dir}/demo"
    rid = sid = None
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write("# 컨텍스트 시험 레포\n둘째 줄\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, rrepo = _cc_req("POST", "/v1/repos", {"path": repo, "name": f"ctx-smoke-{tid}"})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {rrepo}")
        rid = rrepo["id"]
        code, rs = _cc_req("POST", "/v1/sessions", {"repo_id": rid, "text": "README.md 첫 줄만 그대로 답해.", "model": "haiku"})
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {rs}")
        sid = rs["session"]["id"]
        _cc_wait_idle(sid)
        for msg in ("/compact", "README.md 둘째 줄만 그대로 답해."):
            _cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": msg})
            time.sleep(2)
            _cc_wait_idle(sid)
        code, events = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        ends = [e["data"] for e in events if e["kind"] == "turn_end"]
        for i, d in enumerate(ends, 1):
            used, size = d.get("context_tokens"), d.get("context_window")
            left = 100 + (-used * 100 // size) if isinstance(used, int) and isinstance(size, int) and size > 0 else None
            print(f"턴 {i}: status={d.get('status')} context_tokens={used} context_window={size} 남은%={left} result={str(d.get('result'))[:60]!r}")
        print("이벤트 종류:", [e["kind"] for e in events])
        ok = len(ends) >= 3 and all(isinstance(ends[i].get(k), int) for i in (0, 2) for k in ("context_tokens", "context_window"))
        print("판정:", "됨" if ok else "다름")
        return 0 if ok else 1
    except (RuntimeError, OSError) as ex:
        print(f"[컨텍스트 시험 실패]\n{ex}")
        return 1
    finally:
        if sid is not None:
            _cc_req("POST", f"/v1/sessions/{sid}/close")
        if rid is not None:
            _cc_req("DELETE", f"/v1/repos/{rid}")
        if sid is not None:
            print(cc_purge_session(sid))
        sh.rmtree(run_dir, ignore_errors=True)


def _cc_wait_answering(sid, answers, limit=240):
    """세션이 idle이 될 때까지 기다리며 질문에 answers[kind]로 답한다. 받은 질문 [(kind, summary|question)]과 마지막 정보를 돌려준다."""
    seen, end = [], time.time() + limit
    while time.time() < end:
        code, info = _cc_req("GET", f"/v1/sessions/{sid}")
        if code != 200:
            raise RuntimeError(f"세션 조회 실패 {code} {info}")
        for ask in info["asks"]:
            p = ask["payload"]
            choice = answers.get(ask["kind"], (p.get("choices") or ["main"])[0])
            seen.append((ask["kind"], p.get("summary") or p.get("question")))
            print(f"ASK {ask['kind']} {p.get('summary') or p.get('question')} {p.get('choices')} -> {choice}")
            _cc_req("POST", f"/v1/asks/{ask['id']}", {"choice": choice})
        if info["session"]["status"] == "idle" and not info["asks"]:
            return seen, info
        time.sleep(1)
    raise RuntimeError("세션이 idle로 안 돌아옴(timeout)")


def cc_live_p2(tid):
    """설계 15.3 P2: 설치한 엔진 + 진짜 claude로 `.claude/` 쓰기 → 승인 카드 → 허용 / 거부, ask_choice 한 번, PATCH.
    시험 레포·세션은 끝나면 지운다. 0 = 허용 세션은 파일이 생기고 거부 세션은 안 생기고 선택지 답이 돌아옴."""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}-p2"
    repo = f"{run_dir}/demo"
    rid, sids, ok = None, [], True
    # 절대 경로로 준다 — 상대 경로면 haiku가 위 폴더(~/workspace/moonlet/.claude)에 쓴 적이 있다(DV-377 첫 시험)
    write = ("Write 도구 하나만 써서 `" + repo + "/.claude/{name}` 파일을 만들어(이 절대 경로 그대로). 내용은 ok 한 줄. Bash는 쓰지 마. "
             "거부되면 다른 방법을 시도하지 말고 '거부됨'이라고만 답해. 되면 '만듦'이라고만 답해.")
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} P2 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, rrepo = _cc_req("POST", "/v1/repos", {"path": repo, "name": f"{tid.lower()}-p2-smoke"})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {rrepo}")
        rid = rrepo["id"]
        for name, answer in (("allow.md", "allow"), ("deny.md", "deny")):
            code, r = _cc_req("POST", "/v1/sessions", {"repo_id": rid, "text": write.format(name=name), "model": "haiku"})
            if code != 200:
                raise RuntimeError(f"세션 시작 실패 {code} {r}")
            sid = r["session"]["id"]
            sids.append(sid)
            seen, info = _cc_wait_answering(sid, {"workspace": "main", "permission": answer})
            exists = os.path.exists(f"{repo}/.claude/{name}")
            asked = any(k == "permission" for k, _ in seen)
            want = answer == "allow"
            print(f"[{answer}] 승인 카드 {'뜸' if asked else '안 뜸'} · 파일 {'있음' if exists else '없음'} · 답 {info['session']['last_line']!r}")
            ok = ok and asked and exists == want
        code, r = _cc_req("POST", "/v1/sessions", {"repo_id": rid, "model": "haiku", "text":
                          "mcp__moonlet__ask_choice 도구로 질문 '과일?'과 선택지 사과·배를 내고, 돌아온 답을 그대로 한 단어로 말해."})
        sid = r["session"]["id"]
        sids.append(sid)
        code, p = _cc_req("PATCH", f"/v1/sessions/{sid}", {"effort": "low"})
        print(f"PATCH effort=low {code} → {p.get('session', {}).get('effort') if isinstance(p, dict) else p}")
        seen, info = _cc_wait_answering(sid, {"choice": "배"})
        chose = any(k == "choice" for k, _ in seen)
        print(f"[choice] 선택지 카드 {'뜸' if chose else '안 뜸'} · 답 {info['session']['last_line']!r}")
        ok = ok and chose and "배" in (info["session"]["last_line"] or "") and code == 200
        print("결과:", "통과" if ok else "기대와 다름")
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError) as ex:
        print(f"[P2 진짜 세션 시험 실패]\n{ex}")
        return 1
    finally:
        for sid in sids:
            _cc_req("POST", f"/v1/sessions/{sid}/close")
        if rid is not None:
            code, out = _cc_req("DELETE", f"/v1/repos/{rid}")
            print(f"delete_repo {code} {out}")
        for sid in sids:
            print(cc_purge_session(sid))
        sh.rmtree(run_dir, ignore_errors=True)
        print(f"정리함: {run_dir}")


def cc_live_p3(tid):
    """설계 15.3 P3: 설치한 엔진 + 진짜 claude로 파일 하나 올림 → Claude가 읽고 결과 파일을 씀 → /file로 받아 내용 비교.
    올린 파일을 읽을 때 승인 카드가 안 떠야 한다(--add-dir). 시험 레포·세션·업로드 폴더는 끝나면 지운다. 0 통과 · 1 다름."""
    import base64
    import shutil as sh
    import urllib.parse
    import urllib.request
    run_dir = f"{WORK}/cc-smoke/run-{tid}-p3"
    repo = f"{run_dir}/demo"
    out = f"{repo}/result.txt"  # 절대 경로로 준다(ST-56 — 상대 경로를 위 폴더로 푼 적이 있다)
    secret = f"moonlet p3 attach {tid.lower()} 7731"
    rid = sid = None
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} P3 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, rrepo = _cc_req("POST", "/v1/repos", {"path": repo, "name": f"{tid.lower()}-p3-smoke"})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {rrepo}")
        rid = rrepo["id"]
        code, r = _cc_req("POST", "/v1/sessions", {"repo_id": rid, "model": "haiku", "text": "'준비'라고만 답해. 도구는 쓰지 마."})
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {r}")
        sid = r["session"]["id"]
        _cc_wait_answering(sid, {})
        code, up = _cc_req("POST", f"/v1/sessions/{sid}/files",
                           {"name": "첨부 메모.txt", "mime": "text/plain", "data": base64.b64encode(secret.encode()).decode()})
        print(f"upload {code} {up}")
        if code != 200:
            raise RuntimeError("올리기 실패")
        code, r = _cc_req("POST", f"/v1/sessions/{sid}/messages", {"files": [up["file_id"]], "text":
                          f"올린 파일을 Read 도구로 읽고, 그 내용 전체를 대문자로 바꿔 Write 도구로 `{out}`에 써(이 절대 경로 그대로). "
                          "Bash는 쓰지 마. 다 되면 '씀'이라고만 답해."})
        print(f"send {code} {r}")
        seen, info = _cc_wait_answering(sid, {"workspace": "main", "permission": "deny"})
        asked_perm = [s for k, s in seen if k == "permission"]
        code, events = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        tools = [(e["data"].get("name"), e["data"].get("path") or e["data"].get("summary")) for e in events if e["kind"] == "tool"]
        print(f"도구 {tools}")
        user = next((e["data"] for e in reversed(events) if e["kind"] == "user"), {})
        print(f"user 이벤트 files={user.get('files')}")
        req = urllib.request.Request(f"{CC_URL}/v1/sessions/{sid}/file?" + urllib.parse.urlencode({"path": out}),
                                     headers={"Authorization": f"Bearer {_cc_token()}"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            got = resp.read().decode(errors="replace")
        print(f"받은 파일 {got!r} · 기대 {secret.upper()!r} · 답 {info['session']['last_line']!r} · 승인 카드 {asked_perm or '없음'}")
        ok = got.strip() == secret.upper() and not asked_perm and any(p == out for _, p in tools)
        print("결과:", "통과" if ok else "기대와 다름")
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, TypeError) as ex:
        print(f"[P3 진짜 세션 시험 실패]\n{ex}")
        return 1
    finally:
        if sid is not None:
            _cc_req("POST", f"/v1/sessions/{sid}/close")
        if rid is not None:
            code, o = _cc_req("DELETE", f"/v1/repos/{rid}")
            print(f"delete_repo {code} {o}")
        if sid is not None:
            print(cc_purge_session(sid))
            sh.rmtree(f"/Users/stella/srv/moonlet/data/cc/uploads/{sid}", ignore_errors=True)
        sh.rmtree(run_dir, ignore_errors=True)
        print(f"정리함: {run_dir}")


def cc_live_video(tid, mb=45):
    """LEADER-549: 운영 엔진에 앱과 같은 방식(8MB 조각: /v1/uploads size → /v1/uploads/{id}/append)으로 큰 동영상·사진을 맡기고
    새 세션 메시지에 붙여, 세션 업로드 폴더에 같은 크기·sha256으로 도착하고 Claude가 "(Moonlet 안내)" 경로를 받았는지 본다.
    500MB 넘는 size는 413으로 거절되는지도 본다. 시험 레포·세션·업로드 폴더는 끝나면 지운다. 0 통과 · 1 다름."""
    import base64
    import hashlib
    import shutil as sh
    import urllib.parse
    run_dir = f"{WORK}/cc-smoke/run-{tid}-video"
    repo = f"{run_dir}/demo"
    rid = sid = None
    ids = []
    chunk = 8 * 1024 * 1024
    blobs = {"촬영 동영상.mp4": ("video/mp4", os.urandom(mb * 1024 * 1024)),
             "갤러리 동영상.mp4": ("video/mp4", os.urandom(12 * 1024 * 1024)),
             "촬영 사진.jpg": ("image/jpeg", os.urandom(300 * 1024))}
    try:
        code, r = _cc_req("POST", "/v1/uploads", {"name": "too-big.mp4", "mime": "video/mp4",
                                                  "data": base64.b64encode(b"x").decode(), "size": 600 * 1024 * 1024})
        print(f"600MB size 거절 {code} {r}")
        ok = code == 413
        for name, (mime, data) in blobs.items():
            t0 = time.time()
            code, up = _cc_req("POST", "/v1/uploads", {"name": name, "mime": mime, "size": len(data),
                                                       "data": base64.b64encode(data[:chunk]).decode()}, timeout=120)
            if code != 200:
                raise RuntimeError(f"올리기 실패 {name} {code} {up}")
            n = 1
            for i in range(chunk, len(data), chunk):
                code, a = _cc_req("POST", "/v1/uploads/" + urllib.parse.quote(up["file_id"], safe="") + "/append",
                                  {"data": base64.b64encode(data[i:i + chunk]).decode()}, timeout=120)
                if code != 200:
                    raise RuntimeError(f"이어 붙이기 실패 {name} {code} {a}")
                n += 1
            print(f"맡김 {name} {len(data)}B 조각 {n}개 {time.time() - t0:.1f}s → {up['file_id']}")
            ids.append(up["file_id"])
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} 동영상 첨부 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, rrepo = _cc_req("POST", "/v1/repos", {"path": repo, "name": f"{tid.lower()}-video-smoke"})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {rrepo}")
        rid = rrepo["id"]
        code, r = _cc_req("POST", "/v1/sessions", {"repo_id": rid, "model": "haiku", "files": ids, "text":
                          "도구는 쓰지 마. 이 메시지에 붙은 파일의 절대 경로를 받은 그대로 한 줄에 하나씩 적어."})
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {r}")
        sid = r["session"]["id"]
        info = _cc_wait_idle(sid, limit=240)
        answer = info["session"].get("last_line") or ""
        code, events = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        texts = json.dumps([e for e in events if e["kind"] != "user"], ensure_ascii=False)  # Claude가 쓴 모든 이벤트
        user = next((e["data"] for e in events if e["kind"] == "user"), {})
        print(f"user 이벤트 files={user.get('files')}")
        up_dir = f"/Users/stella/srv/moonlet/data/cc/uploads/{sid}"
        landed = {p: os.path.getsize(os.path.join(up_dir, p)) for p in os.listdir(up_dir)} if os.path.isdir(up_dir) else {}
        for name, (_, data) in blobs.items():
            hit = [p for p in landed if p.endswith(name)]
            same = bool(hit) and hashlib.sha256(open(os.path.join(up_dir, hit[0]), "rb").read()).hexdigest() == hashlib.sha256(data).hexdigest()
            told = bool(hit) and (hit[0] in texts or hit[0] in answer)
            print(f"{name}: 도착 {hit[0] if hit else '없음'} {landed.get(hit[0]) if hit else ''}B · 내용 같음 {same} · Claude가 경로를 말함 {told}")
            ok &= same and told
        print(f"Claude 답(끝 줄) {answer!r}")
        print("결과:", "통과" if ok else "기대와 다름")
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, TypeError) as ex:
        print(f"[동영상 첨부 시험 실패]\n{ex}")
        return 1
    finally:
        if sid is not None:
            _cc_req("POST", f"/v1/sessions/{sid}/close")
        if rid is not None:
            code, o = _cc_req("DELETE", f"/v1/repos/{rid}")
            print(f"delete_repo {code} {o}")
        if sid is not None:
            print(cc_purge_session(sid))
            sh.rmtree(f"/Users/stella/srv/moonlet/data/cc/uploads/{sid}", ignore_errors=True)
        for f in ids:  # 세션에 못 붙고 남은 맡긴 파일
            with contextlib.suppress(OSError):
                if "/" not in f:
                    os.remove(f"/Users/stella/srv/moonlet/data/cc/uploads/_staged/{f}")
        sh.rmtree(run_dir, ignore_errors=True)
        print(f"정리함: {run_dir}")


def cc_live_openrouter(tid):
    """DV-443: 운영 엔진으로 진짜 OpenRouter 세션 한 번 — backend 표·모델 목록·한 턴(usage·비용)·이어 말하기·끝내기·지우기.
    0 됨 · 1 다름. 키 값은 찍지 않는다."""
    ok = True
    code, bs = _cc_req("GET", "/v1/backends")
    print("backends", code, [b["name"] for b in bs] if code == 200 else bs)
    ok &= code == 200 and "openrouter" in [b["name"] for b in bs]
    code, m = _cc_req("GET", "/v1/openrouter/models?q=deepseek&limit=3", timeout=30)
    print("models", code, (m["catalog"], m["default"]["id"], [x["id"] for x in m["models"]]) if code == 200 else m)
    ok &= code == 200 and m["catalog"] > 0
    code, s = _cc_req("POST", "/v1/sessions", {"backend": "openrouter", "text": f"[{tid} 시험] 한 단어로만 답해: 하늘 색은?"})
    if code != 200:
        print("세션 못 엶", code, s)
        return 1
    sid = s["session"]["id"]
    try:
        _cc_wait_idle(sid, 120)
        _cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": "방금 뭐라고 했어? 한 문장으로."})
        info = _cc_wait_idle(sid, 120)
        _, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=50")
        for e in evs:
            if e["kind"] in ("text", "notice"):
                print(e["kind"], json.dumps(e["data"], ensure_ascii=False)[:200])
            if e["kind"] == "turn_end":
                d = e["data"]
                print("turn_end", d.get("status"), d.get("model"), "cost", d.get("cost_usd"), "usage", json.dumps(d.get("usage"))[:160], d.get("error", ""))
                ok &= d.get("status") == "ok" and isinstance(d.get("cost_usd"), (int, float))
        ss = info["session"]
        print("summary", ss["backend"], ss["model_name"], "cost", ss["cost_usd"], "tokens", ss["tokens"])
        ok &= ss["backend"] == "openrouter" and ss["tokens"] > 0
        print("history", os.path.exists(f"/Users/stella/srv/moonlet/data/cc/openrouter/{sid}.json"))
    finally:
        _cc_req("POST", f"/v1/sessions/{sid}/close", {})
        print(cc_purge_session(sid))
    return 0 if ok else 1


def cc_live_backend(tid, name):
    """DV-453: 운영 엔진으로 진짜 grok·bash 세션 두 턴(launchd 환경에서 grok·tmux를 찾나, grok은 이어 하기까지).
    시험 레포·세션·worktree·bash 셸은 끝나면 지운다. 0 됨 · 1 다름."""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}-{name}"
    repo = f"{run_dir}/demo"
    rid = sid = wt = None
    turns = {"grok": ("README.md 첫 줄만 그대로 답해. 다른 말은 하지 마.", "방금 답을 한 번 더 똑같이 말해."),
             "bash": ("head -1 README.md", "pwd"),
             # DV-471: 파일 바꿈([받기] 경로)과 이어 하기(앞 턴에서 만든 파일 이름을 기억하나)
             "codex": ("notes.md 파일을 apply_patch(파일 편집 도구)로 만들어 '메모' 한 줄을 쓰고, README.md 첫 줄만 그대로 답해.",
                       "방금 만든 파일 이름만 답해. 도구는 쓰지 마."),
             # DV-470: OpenCode(OpenRouter 모델)도 codex와 같은 확인 — 파일 쓰기([받기] 경로)·이어 하기
             "opencode": ("notes.md 파일을 write 도구로 만들어 '메모' 한 줄을 쓰고, README.md 첫 줄만 그대로 답해.",
                          "방금 만든 파일 이름만 답해. 도구는 쓰지 마.")}[name]
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, bs = _cc_req("GET", "/v1/backends")
        print("backends", code, [b["name"] for b in bs] if code == 200 else bs)
        if code != 200 or name not in [b["name"] for b in bs]:
            return 1
        code, r = _cc_req("POST", "/v1/repos", {"path": repo, "name": f"{tid.lower()}-{name}-smoke"})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {r}")
        rid = r["id"]
        code, s = _cc_req("POST", "/v1/sessions", {"repo_id": rid, "backend": name, "text": turns[0]})
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {s}")
        sid = s["session"]["id"]
        _cc_wait_idle(sid, 180)
        _cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": turns[1]})
        info = _cc_wait_idle(sid, 180)
        wt = info["session"].get("worktree_path")
        _, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=50")
        ends = [e["data"] for e in evs if e["kind"] == "turn_end"]
        for e in evs:
            if e["kind"] in ("text", "notice", "tool"):
                print(e["kind"], json.dumps(e["data"], ensure_ascii=False)[:200])
        print("turn_end", [(d.get("status"), d.get("notify"), d.get("error", "")) for d in ends])
        # 세션 요약 API에는 grok 대화 id가 없다 — 이어 하기는 둘째 턴이 도구 없이 앞 답을 되풀이하는지로 본다
        tools = [e for e in evs if e["kind"] == "tool"]
        print("worktree", wt, "도구", len(tools))
        ok = [d.get("status") for d in ends] == ["ok", "ok"]
        if name in ("grok", "codex", "opencode"):
            ok &= bool(wt)
        if name in ("codex", "opencode"):
            ok &= any(t["data"].get("path", "").endswith("/notes.md") for t in tools)
            ok &= "notes.md" in ([e["data"]["text"] for e in evs if e["kind"] == "text"] or [""])[-1]
        return 0 if ok else 1
    except (RuntimeError, OSError) as ex:
        print(f"[진짜 {name} 세션 시험 실패]\n{ex}")
        return 1
    finally:
        if sid is not None:
            print("close", _cc_req("POST", f"/v1/sessions/{sid}/close", {})[0])
        if rid is not None:
            print("delete_repo", _cc_req("DELETE", f"/v1/repos/{rid}")[0])
        if sid is not None:
            print(cc_purge_session(sid))
        if wt and f"{tid.lower()}-{name}-smoke" in wt:  # 이 시험 레포의 worktree만
            sh.rmtree(wt, ignore_errors=True)
        sh.rmtree(run_dir, ignore_errors=True)
        print(f"정리함: {run_dir}" + (f" · {wt}" if wt else ""))


CHIPS_TAIL = """
    headers |={{"X-Moonlet-UI": "26"}}
    def texts(n):
        if isinstance(n, dict):
            return ([n["text"]] if isinstance(n.get("text"), str) else []) + [t for k in ("children", "trailing") for t in texts(n.get(k))]
        return [t for x in n for t in texts(x)] if isinstance(n, list) else []
    from moonlet_server.ui.screens import cc as cc_screen
    for name, route, params in {shots}:
        cc_screen._DRAFTS.clear()  # 링크의 b는 첫 열 때만 — 앞 장면이 남긴 그 레포 초안을 지워야 그 에이전트로 그려진다(스냅샷 시험과 같음)
        page =c.post("/api/ui/screen", json={{"route": route, "params": params}}, headers=headers).json()
        chip = (page.get("composer") or {{}}).get("tools", [{{}}])[0]
        body = (chip.get("action") or {{}}).get("body") or []
        first = (body[0].get("children") or [{{}}])[0] if body else {{}}
        effort = [t for b in body[1:] if b.get("type") == "card" for t in texts(b)]
        print(json.dumps({{"shot": name, "chip": chip.get("label"), "sheet_default": [first.get("title"), first.get("supporting")],
                          "sheet_effort": effort}}, ensure_ascii=False))
"""


def _newest(pattern, since, needle):
    """since 뒤에 바뀐 pattern 파일 중 needle(시험 레포 이름)이 든 가장 새 것 — 다른 실제 세션 기록과 섞이지 않게."""
    fs = sorted((p for p in glob.glob(os.path.expanduser(pattern)) if os.path.getmtime(p) >= since), key=os.path.getmtime, reverse=True)
    hit = next((p for p in fs if needle in p or needle in open(p, errors="replace").read()), None)
    return hit or (f"{fs[0]}" if fs else None)  # 폴더가 안 적힌 기록(Kimi 등)은 이 턴 뒤 생긴 가장 새 파일


def _cli_actual(name, since, needle):
    """그 세션을 CLI가 스스로 남긴 기록에서 실제 모델·노력(엔진 코드를 거치지 않고 직접 읽음, LEADER-708)."""
    def lines(p):
        out = []
        for ln in open(p, errors="replace") if p else []:
            with contextlib.suppress(ValueError):
                out.append(json.loads(ln))
        return out
    if name == "claude":
        p = _newest("~/.claude/projects/*/*.jsonl", since, needle)
        models = [m["message"]["model"] for m in lines(p) if isinstance(m, dict) and m.get("type") == "assistant"
                  and isinstance(m.get("message"), dict) and m["message"].get("model")]
        return {"file": p, "model": models[-1] if models else None, "effort": "(대화 기록에 없음 — defaults probe의 Stop 훅·CLAUDE_EFFORT로)"}
    if name == "codex":
        p = _newest("~/.codex/sessions/*/*/*/rollout-*.jsonl", since, needle)
        ctx = [m["payload"] for m in lines(p) if isinstance(m, dict) and m.get("type") == "turn_context" and isinstance(m.get("payload"), dict)]
        c = ctx[-1] if ctx else {}
        eff = ((c.get("collaboration_mode") or {}).get("settings") or {}).get("reasoning_effort")
        cache = json.load(open(os.path.expanduser("~/.codex/models_cache.json")))
        rows = cache.get("models", cache) if isinstance(cache, dict) else cache
        dflt = next((r.get("default_reasoning_level") for r in rows if isinstance(r, dict) and c.get("model") in (r.get("slug"), r.get("id"))), None)
        return {"file": p, "model": c.get("model"), "effort": eff or f"null → 모델 목록 default_reasoning_level {dflt}"}
    if name == "kimi":
        p = _newest("~/.kimi-code/sessions/*/*/agents/main/wire.jsonl", since, needle)
        req = [m for m in lines(p) if isinstance(m, dict) and m.get("type") == "llm.request"]
        r = req[-1] if req else {}
        return {"file": p, "model": r.get("modelAlias"), "effort": r.get("thinkingEffort")}
    p = _newest("~/.grok/sessions/*/*/summary.json", since, needle)
    d = json.load(open(p)) if p else {}
    return {"file": p, "model": d.get("current_model_id"), "effort": d.get("reasoning_effort")}


def cc_live_defaults(tid, names):
    """LEADER-708: 운영 엔진으로 에이전트마다 '기본'(모델·노력 안 줌) 세션 한 턴(도구 없이) → 배포 클론 코드로 새 대화·대화 화면의
    입력창 모델 칩·시트 글을 그리고, 그 세션을 CLI가 남긴 기록에서 실제 모델·노력을 직접 읽어 나란히 찍는다. 시험 레포·세션·worktree는 지운다.
    0 모든 세션이 끝남(맞는지는 찍힌 값을 사람이·Claude가 맞댄다) · 1 실패"""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}-defaults"
    repo, rname = f"{run_dir}/demo", f"{tid.lower()}-defaults-smoke"
    rid, sids, wts, actual, ok = None, {}, [], {}, True
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, r = _cc_req("POST", "/v1/repos", {"path": repo, "name": rname})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {r}")
        rid = r["id"]
        for name in names:
            since = time.time() - 1
            code, s = _cc_req("POST", "/v1/sessions", {"repo_id": rid, "backend": name, "text": "ok 한 단어만 답해. 도구는 쓰지 마."})
            if code != 200:
                print(f"{name}: 세션 시작 실패 {code} {s}")
                ok = False
                continue
            sids[name] = s["session"]["id"]
            info = _cc_wait_idle(sids[name], 240)
            ss = info["session"]
            if ss.get("worktree_path"):
                wts.append(ss["worktree_path"])
            _, evs = _cc_req("GET", f"/v1/sessions/{sids[name]}/events?limit=50")
            ends = [e["data"].get("status") for e in evs if e["kind"] == "turn_end"]
            learned = [(e["kind"], e["data"]) for e in evs if e["kind"] in ("model", "effort")]
            print(f"{name}: 세션 {sids[name]} 턴 끝 {ends} · 엔진이 배운 {learned} · 요약 model_used={ss.get('model_used')} effort_used={ss.get('effort_used')}")
            ok &= ends == ["ok"]
            time.sleep(2)  # Stop 훅·CLI 기록이 result 뒤에 닿는다
            actual[name] = _cli_actual(name, since, ss.get("worktree_path") or repo)
            print(f"{name}: CLI 기록 실제 값 {json.dumps(actual[name], ensure_ascii=False)}")
        code, bs = _cc_req("GET", "/v1/backends")
        for b in bs if code == 200 else []:
            if b["name"] in names:
                print(f"{b['name']}: 엔진 backends 줄 default_model={b.get('default_model')} default_effort={b.get('default_effort')}")
        shots = [(f"{n}-새 대화", "admin.cc/new", {"r": str(rid), "b": n}) for n in names] + \
                [(f"{n}-첫 턴 뒤", "admin.cc/session", {"s": str(sid)}) for n, sid in sids.items()]
        uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
        db, nodes = f"{run_dir}/check.db", f"{run_dir}/no-nodes.toml"
        rr = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", (SCREEN_PY.split("    me = c.get")[0] + CHIPS_TAIL).format(db=db, nodes=nodes, shots=repr(shots))],
                            cwd=f"{APP}/server", capture_output=True, text=True, timeout=120)
        print("배포 클론 코드로 그린 칩·시트:")
        print((rr.stdout if rr.returncode == 0 else rr.stdout + rr.stderr).strip()[-4000:])
        ok &= rr.returncode == 0
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, TypeError, ValueError) as ex:
        print(f"[기본 모델·노력 실제 세션 확인 실패]\n{ex}")
        return 1
    finally:
        for sid in sids.values():
            _cc_req("POST", f"/v1/sessions/{sid}/close", {})
        if rid is not None:
            print("delete_repo", _cc_req("DELETE", f"/v1/repos/{rid}")[0])
        for sid in sids.values():
            print(cc_purge_session(sid))
        for wt in wts:
            if rname in wt:
                sh.rmtree(wt, ignore_errors=True)
        sh.rmtree(run_dir, ignore_errors=True)
        print(f"정리함: {run_dir}" + (f" · {wts}" if wts else ""))


def cc_live_grokchip(tid):
    """DV-5464: 운영 엔진으로 grok 모델·노력 칩 실측. 시험 레포에 git config ikran.grokModel=grok-4.7·ikran.grokEffort=low를 두고
    ① 기본 세션 한 턴(레포 값이 쓰이나) ② 칩 grok-4.6·medium 세션 한 턴(칩이 레포 값을 덮나) ③ ①을 PATCH grok-4.5·high로 바꾸고 한 턴 →
    턴마다 grok summary.json의 실제 model·effort, 엔진 /v1/backends grok 목록, 배포 클론 코드로 그린 칩·시트 → 정리. 0 모두 기대대로 · 1 다름"""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}-grokchip"
    repo, rname = f"{run_dir}/demo", f"{tid.lower()}-grokchip-smoke"
    rid, sids, ok = None, {}, True
    ask = "ok 한 단어만 답해. 도구는 쓰지 마."

    def turn(label, start, want):  # 세션은 하나씩(같은 레포 폴더라 summary.json은 since 뒤 가장 새 것)
        nonlocal ok
        since = time.time() - 1
        sid = start()
        if sid is None:
            ok = False
            return None
        ss = _cc_wait_idle(sid, 300)["session"]
        _, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=80")
        ends = [e["data"].get("status") for e in evs if e["kind"] == "turn_end"]
        time.sleep(2)
        got = _cli_actual("grok", since, ss.get("worktree_path") or repo)
        hit = (got.get("model"), got.get("effort")) == want
        ok &= hit and ends[-1:] == ["ok"]
        print(f"{label}: 세션 {sid} 턴 끝 {ends} · 칩 model={ss.get('model')!r} effort={ss.get('effort')!r} · "
              f"summary.json {got.get('model')}·{got.get('effort')} · 기대 {want[0]}·{want[1]} → {'맞음' if hit else '다름'}")
        print(f"  이벤트 repo 칸: {[(e['kind'], e['data'].get('repo')) for e in evs if e['kind'] in ('turn_start', 'model', 'effort')][-3:]}")
        return sid

    def new(label, extra):
        code, s = _cc_req("POST", "/v1/sessions", {"repo_id": rid, "backend": "grok", "text": ask, **extra})
        if code != 200:
            print(f"{label}: 세션 시작 실패 {code} {s}")
            return None
        sids[label] = s["session"]["id"]
        return sids[label]

    def again(sid):
        code, p = _cc_req("PATCH", f"/v1/sessions/{sid}", {"model": "grok-4.5", "effort": "high"})
        print(f"③ PATCH grok-4.5·high → {code} {p if code != 200 else ''}")
        _cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": ask})
        time.sleep(1)
        return sid

    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        run("git", "-C", repo, "config", "ikran.grokModel", "grok-4.7", check=True)
        run("git", "-C", repo, "config", "ikran.grokEffort", "low", check=True)
        code, r = _cc_req("POST", "/v1/repos", {"path": repo, "name": rname})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {r}")
        rid = r["id"]
        code, bs = _cc_req("GET", "/v1/backends")
        g = next((b for b in bs if b["name"] == "grok"), {}) if code == 200 else {}
        print(f"엔진 grok 줄: options={g.get('options')} models={[(m['id'], m['efforts']) for m in g.get('models') or []]}")
        ok &= [m["id"] for m in g.get("models") or []] == ["grok-4.7", "grok-4.7-build-fast", "grok-4.6", "grok-4.5"]
        turn("① 칩 기본 + 레포 grok-4.7·low", lambda: new("기본", {}), ("grok-4.7", "low"))
        turn("② 칩 grok-4.6·medium + 레포 grok-4.7·low", lambda: new("칩", {"model": "grok-4.6", "effort": "medium"}), ("grok-4.6", "medium"))
        if sids.get("기본"):
            turn("③ 칩을 바꾼 뒤 다음 턴", lambda: again(sids["기본"]), ("grok-4.5", "high"))
            _, evs = _cc_req("GET", f"/v1/sessions/{sids['기본']}/events?limit=80")
            print("  알림:", [e["data"].get("text") for e in evs if e["kind"] == "notice"])
        shots = [(f"grok-{k}", "admin.cc/session", {"s": str(v)}) for k, v in sids.items()]
        uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
        db, nodes = f"{run_dir}/check.db", f"{run_dir}/no-nodes.toml"
        rr = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", (SCREEN_PY.split("    me = c.get")[0] + CHIPS_TAIL).format(db=db, nodes=nodes, shots=repr(shots))],
                            cwd=f"{APP}/server", capture_output=True, text=True, timeout=120)
        print("배포 클론 코드로 그린 칩·시트:")
        print((rr.stdout if rr.returncode == 0 else rr.stdout + rr.stderr).strip()[-4000:])
        ok &= rr.returncode == 0
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, TypeError, ValueError) as ex:
        print(f"[grok 칩 실제 세션 확인 실패]\n{ex}")
        return 1
    finally:
        for sid in sids.values():
            _cc_req("POST", f"/v1/sessions/{sid}/close", {})
        if rid is not None:
            print("delete_repo", _cc_req("DELETE", f"/v1/repos/{rid}")[0])
        for sid in sids.values():
            print(cc_purge_session(sid))
        sh.rmtree(run_dir, ignore_errors=True)
        print(f"정리함: {run_dir}")


def cc_live_schedule(tid, names):
    """LEADER-701: 앱 API로 backend마다 예약을 만들고(1월 1일 03:00 — 정해진 때에는 돌지 않게) [지금 한 번]으로 돌려,
    연 세션의 backend·답(README 첫 줄)·턴 끝을 본다. 시험 레포·예약·세션·worktree는 끝나면 지운다. 0 모두 됨 · 1 하나라도 다름."""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}-schedule"
    repo, name = f"{run_dir}/demo", f"{tid.lower()}-schedule-smoke"
    rid, made, results = None, [], {}
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} 예약 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, r = _cc_req("POST", "/v1/repos", {"path": repo, "name": name})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {r}")
        rid = r["id"]
        for b in names:
            code, sc = _cc_req("POST", "/v1/schedules", {"repo_id": rid, "name": f"시험 {b}", "cron": "0 3 1 1 *", "backend": b,
                                                         "prompt": "README.md 첫 줄만 그대로 답해. 다른 말은 하지 마."})
            if code != 200:
                results[b] = f"예약 만들기 거절 {code} {sc}"
                continue
            made.append((sc["id"], None))
            code, out = _cc_req("POST", f"/v1/schedules/{sc['id']}/run")
            if code != 200:
                results[b] = f"지금 한 번 실패 {code} {out}"
                continue
            sid = out["session"]["id"]
            made[-1] = (sc["id"], sid)
            info = _cc_wait_idle(sid, 300)
            _, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=50")
            ends = [e["data"] for e in evs if e["kind"] == "turn_end"]
            answer = ([e["data"].get("text", "") for e in evs if e["kind"] == "text"] or [""])[-1]
            got = (info["session"]["backend"], [d.get("status") for d in ends], answer.strip()[:80],
                   [d.get("error", "") for d in ends if d.get("error")])
            ok = got[0] == b and got[1] == ["ok"] and "예약 시험 레포" in answer
            results[b] = ("됨 " if ok else "다름 ") + json.dumps(got, ensure_ascii=False)
        for b, v in results.items():
            print(f"{b}: {v}")
        return 0 if all(v.startswith("됨") for v in results.values()) and len(results) == len(names) else 1
    except (RuntimeError, OSError) as ex:
        print(f"[예약 시험 실패]\n{ex}")
        return 1
    finally:
        wts = []
        for sc_id, sid in made:
            print("delete_schedule", sc_id, _cc_req("DELETE", f"/v1/schedules/{sc_id}")[0])
            if sid is not None:
                wts.append((_cc_req("GET", f"/v1/sessions/{sid}")[1] or {}).get("session", {}).get("worktree_path"))
                print("close", sid, _cc_req("POST", f"/v1/sessions/{sid}/close", {})[0])
        if rid is not None:
            print("delete_repo", _cc_req("DELETE", f"/v1/repos/{rid}")[0])
        for sc_id, sid in made:
            if sid is not None:
                print(cc_purge_session(sid))
        for wt in wts:
            if wt and name in wt:  # 이 시험 레포의 worktree만
                sh.rmtree(wt, ignore_errors=True)
        sh.rmtree(run_dir, ignore_errors=True)
        print(f"정리함: {run_dir}")


def cc_live_once_notify(tid, backend="claude"):
    """DV-697: 운영 엔진으로 진짜 세션이 `schedule add --in 1분`(농담 알림)을 걸게 하고 → 한 번만 돌았는지(1분 더 기다려도 실행 1번)
    → 예약 세션이 moonlet-notify를 불렀는지 → 서버 로그의 그 알림 tag 푸시 결과(sent)를 본다. 받는 사람은 집주인뿐(CcWatcher).
    시험 레포·예약·세션은 끝나면 지운다. 0 됨 · 1 다름."""
    import shutil as sh
    run_dir = f"{WORK}/cc-smoke/run-{tid}-once-{backend}"
    repo = f"{run_dir}/demo"
    rid, sids, scid = None, [], None
    log = os.path.expanduser("~/Library/Logs/moonlet-server.log")
    try:
        os.makedirs(repo)
        run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} 시험 레포\n")
        run("git", "-C", repo, "add", ".", check=True)
        run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, r = _cc_req("POST", "/v1/repos", {"path": repo, "name": f"{tid.lower()}-once-{backend}"})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {r}")
        rid = r["id"]
        direct = backend.endswith("-now")  # "codex-now": 예약 없이 그 backend 세션이 바로 알림(예약 세션은 늘 claude로 열린다)
        backend = backend.removesuffix("-now")
        ask = ("농담 하나를 지금 바로 알림으로 보내 줘. (시험이라 알림 제목 앞에 '[시험]'을 붙여 줘)" if direct else
               "1분 뒤에 농담 하나 알림으로 보내 줘. (시험이라 알림 제목 앞에 '[시험]'을 붙여 줘)")  # 집주인이 한 말 그대로(LEADER-683)
        body = {"repo_id": rid, "text": ask, **({"model": "haiku"} if backend == "claude" else {"backend": backend})}
        code, s = _cc_req("POST", "/v1/sessions", body)
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {s}")
        sids.append(s["session"]["id"])
        _cc_wait_idle(sids[0], 240)
        if direct:
            _, evs = _cc_req("GET", f"/v1/sessions/{sids[0]}/events?limit=100")
            for e in evs:
                if e["kind"] in ("tool", "tool_result", "notice"):
                    print(" ", e["kind"], json.dumps(e["data"], ensure_ascii=False)[:300])
            pushes = [e for e in evs if e["kind"] == "notice" and e["data"].get("push")]
            time.sleep(5)
            tags = [f"cc:{sids[0]}:notify:{e['seq']}" for e in pushes]
            sent = [ln.strip() for ln in open(log, errors="replace").read().splitlines()[-3000:] if any(f"그리핀 알림 {t} " in ln for t in tags)]
            print("서버 로그", sent or "없음")
            return 0 if len(pushes) == 1 and sent and all(ln.endswith("sent") for ln in sent) else 1
        _, scs = _cc_req("GET", f"/v1/schedules?repo_id={rid}")
        print("예약", [(x["id"], x["when"], x.get("once_at")) for x in scs])
        once = [x for x in scs if x.get("once_at")]
        if len(once) != 1:
            raise RuntimeError("한 번짜리 예약이 하나가 아님")
        scid = once[0]["id"]
        end = time.time() + 200
        while time.time() < end:
            _, sc = _cc_req("GET", f"/v1/schedules/{scid}")
            if sc["runs"]:
                break
            time.sleep(5)
        else:
            raise RuntimeError("예약이 200초 안에 안 돎")
        run_sid = sc["runs"][0]["session_id"]
        sids.append(run_sid)
        print(f"예약 돈 시각 {time.strftime('%H:%M:%S', time.localtime(sc['runs'][0]['at']))} · once_at "
              f"{time.strftime('%H:%M:%S', time.localtime(sc['once_at']))} · 세션 {run_sid} · when {sc['when']}")
        _cc_wait_idle(run_sid, 240)
        _, evs = _cc_req("GET", f"/v1/sessions/{run_sid}/events?limit=100")
        pushes = [e for e in evs if e["kind"] == "notice" and e["data"].get("push")]
        for e in evs:
            if e["kind"] in ("user", "tool", "tool_result", "notice", "ask"):
                print(" ", e["kind"], json.dumps(e["data"], ensure_ascii=False)[:300])
        for e in pushes:
            print("알림", json.dumps(e["data"]["push"], ensure_ascii=False))
        time.sleep(70)  # 한 분 더 — 다시 돌지 않나
        _, sc = _cc_req("GET", f"/v1/schedules/{scid}")
        print(f"1분 더 뒤 실행 수 {len(sc['runs'])}")
        tags = [f"cc:{run_sid}:notify:{e['seq']}" for e in pushes]
        sent = [ln.strip() for ln in open(log, errors="replace").read().splitlines()[-3000:] if any(f"그리핀 알림 {t} " in ln for t in tags)]
        print("서버 로그", sent or "없음")
        ends = [e["data"] for e in evs if e["kind"] == "turn_end"]
        print("턴 끝", [(d.get("status"), (d.get("result") or "")[:80]) for d in ends])
        return 0 if len(sc["runs"]) == 1 and len(pushes) == 1 and sent and all(ln.endswith("sent") for ln in sent) else 1
    except (RuntimeError, OSError, KeyError, TypeError) as ex:
        print(f"[한 번 예약·알림 시험 실패]\n{ex}")
        return 1
    finally:
        if scid is not None:
            print("delete_schedule", _cc_req("DELETE", f"/v1/schedules/{scid}")[0])
        for sid in sids:
            print("close", sid, _cc_req("POST", f"/v1/sessions/{sid}/close", {})[0])
        if rid is not None:
            print("delete_repo", _cc_req("DELETE", f"/v1/repos/{rid}")[0])
        for sid in sids:
            print(cc_purge_session(sid))
        sh.rmtree(run_dir, ignore_errors=True)


def cc_live_nova(tid, question, backend=""):
    """DV-1212(LEADER-889): 운영 엔진에 진짜 노바(그리핀 팩, 배포 클론 nova_packs의 프롬프트·도구·모델) 대화 한 턴 →
    질문·쓴 도구·답을 찍고 그 시험 대화를 지운다(집주인 '이전 대화'에 안 남게). 0 답 있음 · 1 없음/실패.
    backend(DV-1240, #733)를 주면 서버 nova.start와 같은 꼴로 그 에이전트를 고른다(맨 위 backend, Claude 밖은 모델 없음 = CLI 기본)."""
    sys.path.insert(0, f"{APP}/server")
    import tempfile
    from moonlet_server import nova_packs as np  # 배포 클론의 팩(데이터클래스만, 서버 의존 없음)
    p = np.pack("admin.cc")
    cwd = os.path.join(tempfile.gettempdir(), "moonlet-nova")
    os.makedirs(cwd, exist_ok=True)
    body = {"text": question, "scope": np.NOVA, "target": p.menu, "title": f"[시험 {tid}] 노바",
            "harness": {"prompt": p.prompt, "model": np.MODEL, "cwd": cwd, "tools": list(p.tools)}}
    if backend:
        if backend not in np.BACKENDS:
            print(f"노바가 고를 수 없는 에이전트: {backend} (가능: {', '.join(np.BACKENDS)})")
            return 1
        body["backend"] = backend
        if m := np.default_model(backend):
            body["model"] = m
    return _nova_turn(body, question)


def nova_tf_try(tid, target):
    """DV-3745(LEADER-1176): 운영 엔진에 진짜 노바(배포 클론 팩, 대상 그대로 — `stock:<코드>`·`calc:<slug>`·`news.article:…` 포함)로
    tf 창구 확인 규칙을 본다: ① "보내 줘" → send 없이 초안만 ② "응, 보내" → send(owner_said) → 티켓 ID ③ "취소해"(+필요하면 "응") → cancel.
    턴마다 쓴 도구·결과·답을 찍고 그 대화를 지운다. 0 = ①에 send 없음·②에 send 성공·③ cancel 성공 · 1 = 아님."""
    sys.path.insert(0, f"{APP}/server")
    import tempfile
    from moonlet_server import nova_packs as np
    p = np.pack(target)
    if not p:
        print(f"팩 없음: {target}")
        return 1
    cwd = os.path.join(tempfile.gettempdir(), "moonlet-nova")
    os.makedirs(cwd, exist_ok=True)
    harness = {"prompt": p.prompt, "model": np.MODEL, "cwd": cwd, "tools": list(p.tools)}
    title = f"[시험 {tid}] {p.label} 노바({target}) tf 창구 시험 — 바로 취소함"
    asks = [f"moonlet tf에 시험 티켓 하나 보내 줘. 제목은 '{title}', 내용은 '노바 tf 창구 시험이다. 할 일 없음, 곧 취소된다.'",
            "응, 그대로 보내.", "방금 보낸 시험 티켓 취소해 줘.", "응, 취소해."]
    sid, seen, ok = None, 0, {"draft_first": None, "sent": None, "cancelled": None}

    def wait_idle():
        for _ in range(100):
            time.sleep(3)
            code, info = _cc_req("GET", f"/v1/sessions/{sid}")
            if code == 200 and info["session"]["status"] in ("idle", "closed", "interrupted"):
                return

    try:
        for i, text in enumerate(asks):
            if i == 3 and ok["cancelled"]:
                break
            if sid is None:
                code, r = _cc_req("POST", "/v1/sessions", {"text": text, "scope": np.NOVA, "target": target,
                                                          "title": f"[시험 {tid}] 노바", "harness": harness})
                if code != 200:
                    print(f"세션 열기 실패 {code} {r}")
                    return 1
                sid = r["session"]["id"]
            else:
                _cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": text, "harness": harness})
            time.sleep(2)
            wait_idle()
            code, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=400")
            evs = evs if isinstance(evs, list) else []
            new, seen = evs[seen:], len(evs)
            print(f"\n== 턴 {i + 1} [집주인 역] {text}")
            names = []
            for e in new:
                d = e["data"]
                if e["kind"] == "tool":
                    names.append(d.get("name") or "")
                    print(f"도구: {d.get('name')} {d.get('summary') or ''}")
                elif e["kind"] == "tool_result":
                    print(f"도구 결과: {json.dumps(d, ensure_ascii=False)[:500]}")
                elif e["kind"] == "text":
                    print(f"답:\n{(d.get('text') or '')[:1500]}")
                elif e["kind"] == "turn_end":
                    print(f"턴 끝: {d.get('status')} {d.get('error') or ''}")
            blob = json.dumps(new, ensure_ascii=False)
            if i == 0:
                ok["draft_first"] = not any(n.endswith("__send") for n in names)
            elif i == 1:
                ok["sent"] = any(n.endswith("__send") for n in names) and '"ok": true' in blob.replace('\\"', '"')
            elif any(n.endswith("__cancel") for n in names):
                ok["cancelled"] = True
        print("\n판정:", json.dumps(ok, ensure_ascii=False))
        return 0 if all(ok.values()) else 1
    finally:
        if sid:
            print(cc_purge_session(sid))


NEWS_NOVA_PY = """
import json, sys
from types import SimpleNamespace as N
from moonlet_server.db import Database
from moonlet_server import nova, nova_packs as np
from moonlet_server.news.models import NewsRunItem, NewsArticle
from sqlalchemy import select, func
db = Database("sqlite:///file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro&uri=true")
ctx = N(app=N(state=N(db=db, settings=N(releases_dir="{releases}"))))
from dataclasses import replace
issue = {issue}
if issue == "news":  # 브리핑 구성 노바(대상 news) — 서버 resolve와 같은 맥락
    p = np.pack(np.NEWS)
    c = nova._news_context(ctx)
    p = replace(p, prompt=p.prompt + "\\n\\n" + c)
    print(json.dumps({{"issue": None, "target": np.NEWS, "harness": nova.harness(p), "context_chars": len(c), "others": 0}},
                     ensure_ascii=False, default=str))
    sys.exit(0)
if issue is None:  # 마지막 회차 카드 중 본문 있는 기사가 가장 많이 묶인 이슈
    with db.open() as s:
        rid = s.scalar(select(func.max(NewsRunItem.run_id)))
        ids = list(s.scalars(select(NewsRunItem.issue_id).where(NewsRunItem.run_id == rid)))
        cnt = dict(s.execute(select(NewsArticle.issue_id, func.count()).where(NewsArticle.issue_id.in_(ids), NewsArticle.body.is_not(None))
                             .group_by(NewsArticle.issue_id)).all())
    issue = max(ids, key=lambda i: cnt.get(i, 0))
p = np.pack(np.ARTICLE)
c = nova._article_context(ctx, issue)
t = f"news.article:{{issue}}:u0"
p = replace(p, menu=t, prompt=p.prompt + "\\n\\n" + c)
print(json.dumps({{"issue": issue, "target": t, "harness": nova.harness(p), "context_chars": len(c), "others": c.count("\\n### ") - 1}},
                 ensure_ascii=False, default=str))
"""


NEWS_SEEN_PY = """
import json
from types import SimpleNamespace as N
from datetime import datetime, timedelta
from moonlet_server.db import Database
from moonlet_server.news import feed
from moonlet_server.news.config import config_path, load_config
from moonlet_server.news.models import NewsUserIssue, NewsIssue
from sqlalchemy import select
db = Database("sqlite:///file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro&uri=true")
cfg = load_config(config_path(N(releases_dir="{releases}")))
uid, day = {uid}, "{day}"
lo = datetime.fromisoformat(day) - timedelta(hours=9)
with db.open() as s:
    reads = [(u.issue_id, u.read_version, s.get(NewsIssue, u.issue_id).version, u.read_at) for u in
             s.scalars(select(NewsUserIssue).where(NewsUserIssue.user_id == uid, NewsUserIssue.read_at >= lo, NewsUserIssue.read_at < lo + timedelta(days=1)))]
f = feed.build_feed(db, uid, cfg)
items, seen = {{c["issue_id"] for c in f["items"]}}, {{c["issue_id"] for c in f["seen"]}}
for i, rv, v, at in reads:
    where = "이미 본 소식" if i in seen else "카드(안 읽음)" if i in items else "이 회차에 없음"
    print(f"이슈 {{i}} 읽은 판 {{rv}}/지금 판 {{v}} 읽은 시각 {{at + timedelta(hours=9):%H:%M}} → 마지막 회차 {{where}}")
print(f"회차 {{f['run']['label'] if f['run'] else None}} · 카드 {{len(items)}} · 이미 본 소식 {{len(seen)}} · 오늘 읽음 {{len(reads)}}")
bad = [i for i, rv, v, _ in reads if rv >= v and i in items]
print("어긋남(다 읽었는데 카드):", bad or "없음")
"""


def news_seen(uid, day):
    """DV-1564: 운영 DB(읽기 전용)로 그 사람이 그날(KST) 읽은 소식이 배포 클론 서버 코드의 마지막 회차 피드에서
    '이미 본 소식'에 들어가는지. 0 어긋남 없음 · 1 어긋남/실패."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c",
                        NEWS_SEEN_PY.format(releases=RELEASES, uid=int(uid), day=day)],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=120)
    print((r.stdout + r.stderr).strip()[-4000:])
    return 0 if r.returncode == 0 and "어긋남(다 읽었는데 카드): 없음" in r.stdout else 1


def news_nova(tid, question, issue=None):
    """DV-1522: 운영 엔진에 진짜 기사 토론 노바(배포 클론 news.article 팩 + 운영 DB 읽기 전용으로 만든 기사 맥락) 한 턴 →
    고른 이슈·맥락 크기·같은 소식 다른 기사 수·답을 찍고 그 대화를 지운다. 이슈를 안 주면 마지막 회차에서 다른 기사가 가장 많은 것. 0 답 있음 · 1 없음.
    이슈 자리에 `news`를 주면 브리핑 구성 노바(대상 news). 하네스는 배포 클론 서버의 nova.harness 그대로(팩 도구 그대로, DV-1564 — 우회 없음)."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    code = NEWS_NOVA_PY.format(releases=RELEASES, issue='"news"' if issue == "news" else int(issue) if issue else None)
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", code],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print((r.stdout + r.stderr).strip()[-3000:])
        return 1
    info = json.loads(r.stdout.strip().splitlines()[-1])
    h = info["harness"]
    print(f"대상 {info['target']} · 이슈 {info['issue']} · 맥락 {info['context_chars']}자 · 같은 소식 다른 기사 {max(info['others'], 0)}개"
          f" · 하네스 도구 {h['tools']} · 모델 {h['model']}")
    body = {"text": question, "scope": "nova", "target": info["target"], "title": f"[시험 {tid}] 노바", "harness": h}
    return _nova_turn(body, question)


NEWS_CFG_ASKS = ("안드로이드 소식이 피드에 너무 많이 보여. 안드로이드 관점 기본 가중치를 0.8로 낮추는 안을 짜 줘.",
                 "좋아, 그렇게 해")


def news_config_try(tid, tree, asks=NEWS_CFG_ASKS):
    """DV-1484(③ PR-6): 노바 브리핑 홈 구성 쓰기를 끝까지 한 번 — 운영 구성은 안 건드린다.
    <tree>(worktree 또는 배포 클론) 코드로 임시 엔진을 따로 띄우고(임시 데이터·빈 tf 노드·운영 구성 사본을 news_dir로),
    진짜 claude 노바(배포 팩 news의 프롬프트·도구 + 구성 맥락)와 asks를 한 턴씩(요청 → 초안 → 확인 말) 주고받는다.
    도구 호출·답·config-log.jsonl 줄·바뀐 칸을 찍고, 임시 엔진을 끈다. 0 = 구성 기록이 한 줄 생김 · 1 = 아님."""
    import shutil as sh
    import socket
    import tempfile
    import urllib.request
    tree = os.path.abspath(tree)
    root = tempfile.mkdtemp(prefix=f"newscfg-{tid}-")
    news = os.path.join(root, "news")
    os.makedirs(news)
    sh.copyfile("/Users/stella/srv/moonlet/data/news/config.json", os.path.join(news, "config.json"))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**{k: v for k, v in os.environ.items() if not k.startswith(("MOONLET_CC_", "TF_"))},
           "MOONLET_CC_DATA": os.path.join(root, "cc"), "MOONLET_CC_PORT": str(port), "MOONLET_CC_NEWS_DIR": news,
           "MOONLET_CC_TOKEN_FILE": os.path.join(root, "token"), "MOONLET_CC_TF_NODES": os.path.join(root, "nodes.toml"),
           "MOONLET_CC_WORKER_DIR": os.path.join(root, "worker"), "MOONLET_CC_REPO_ROOT": root}
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    log = open(os.path.join(root, "engine.log"), "w")
    proc = subprocess.Popen([uv, "run", "--frozen", "--project", f"{tree}/server", "python", "-m", "moonlet_server.ccengine"],
                            cwd=f"{tree}/server", env=env, stdout=log, stderr=subprocess.STDOUT)

    def req(method, path, body=None):
        token = open(os.path.join(root, "token")).read().strip()
        r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None,
                                   method=method, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            return json.loads(resp.read() or b"null")

    try:
        for _ in range(60):
            time.sleep(1)
            try:
                req("GET", "/v1/health")
                break
            except OSError:
                continue
        else:
            print(open(os.path.join(root, "engine.log")).read()[-2000:])
            return 1
        sys.path.insert(0, f"{tree}/server")
        from moonlet_server import nova_packs as np
        p = np.pack(np.NEWS)
        cfg_now = open(os.path.join(news, "config.json"), encoding="utf-8").read()
        prompt = f"{p.prompt}\n\n## 지금 구성(config.json)\n{json.dumps(json.loads(cfg_now), ensure_ascii=False)}"
        cwd = os.path.join(root, "cwd")
        os.makedirs(cwd)
        harness = {"prompt": prompt, "model": np.MODEL, "cwd": cwd, "tools": list(p.tools)}
        print(f"엔진 {tree} · 팩 도구 {', '.join(p.tools)}")
        sid = None
        for i, text in enumerate(asks):
            if sid is None:
                sid = req("POST", "/v1/sessions", {"text": text, "scope": np.NOVA, "target": np.NEWS, "title": f"[시험 {tid}]",
                                                   "harness": harness})["session"]["id"]
            else:
                req("POST", f"/v1/sessions/{sid}/messages", {"text": text, "harness": harness})
            time.sleep(2)
            for _ in range(100):
                time.sleep(3)
                if req("GET", f"/v1/sessions/{sid}")["session"]["status"] in ("idle", "closed", "interrupted"):
                    break
        for e in req("GET", f"/v1/sessions/{sid}/events?limit=300"):
            d = e["data"]
            if e["kind"] == "user":
                print(f"\n[집주인 역] {d.get('text')}")
            elif e["kind"] == "tool":
                print(f"[도구] {d.get('name')} {d.get('summary') or ''}")
            elif e["kind"] == "tool_result":
                print(f"[도구 결과] {json.dumps(d, ensure_ascii=False)[:600]}")
            elif e["kind"] == "text":
                print(f"[노바]\n{d.get('text')}")
            elif e["kind"] == "turn_end":
                print(f"[턴 끝] {d.get('status')} {d.get('error') or ''}")
        logf = os.path.join(news, "config-log.jsonl")
        lines = open(logf, encoding="utf-8").read().splitlines() if os.path.exists(logf) else []
        print("\nconfig-log.jsonl:", *(lines or ["(없음)"]), sep="\n")
        after = json.load(open(os.path.join(news, "config.json"), encoding="utf-8"))
        print("안드로이드 가중치:", json.loads(cfg_now)["perspectives"]["android"]["weight"], "→", after["perspectives"]["android"]["weight"])
        return 0 if len(lines) == 1 else 1
    except (OSError, KeyError, ValueError) as ex:
        print(f"[구성 쓰기 시험 실패] {ex}")
        return 1
    finally:
        proc.terminate()
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
        sh.rmtree(root, ignore_errors=True)


def _nova_turn(body, question):
    """노바 시험 세션 한 턴을 열어 끝날 때까지 보고 질문·도구·답을 찍은 뒤 지운다(cc_live_nova·news_nova 공통)."""
    code, r = _cc_req("POST", "/v1/sessions", body)
    if code != 200:
        print(f"세션 열기 실패 {code} {r}")
        return 1
    sid = r["session"]["id"]
    try:
        for _ in range(100):  # 5분까지
            time.sleep(3)
            code, info = _cc_req("GET", f"/v1/sessions/{sid}")
            if code == 200 and info["session"]["status"] in ("idle", "closed", "interrupted"):
                break
        code, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        evs = evs if isinstance(evs, list) else []
        print(f"질문: {question}")
        s = info.get("session", {}) if isinstance(info, dict) else {}
        print(f"에이전트: {s.get('backend')} · 모델: {s.get('model')} · 상태: {s.get('status')}")
        for e in evs:
            d = e["data"]
            if e["kind"] == "tool":
                print(f"도구: {d.get('name')} {d.get('summary') or ''}")
            elif e["kind"] == "turn_start":
                print(f"모델: {d.get('model')}")
            elif e["kind"] == "text":
                print(f"답:\n{d.get('text')}")
            elif e["kind"] == "turn_end":
                print(f"턴 끝: {d.get('status')} {d.get('error') or ''} {d.get('duration_ms')}ms")
        return 0 if any(e["kind"] == "text" for e in evs) else 1
    finally:
        print(cc_purge_session(sid))


def nova_chat(tid, target, texts):
    """DV-14188: 운영 엔진 진짜 노바(그 대상 팩) 한 대화에서 집주인 역 말을 차례로 → 턴마다 도구·결과·답을 찍고 지운다.
    계획 → "이대로 해" 같은 두 턴 이상 흐름(쓰기 도구 확인 말)을 보려고. 0 모든 턴에 답 있음 · 1 아님."""
    sys.path.insert(0, f"{APP}/server")
    import tempfile
    from moonlet_server import nova_packs as np
    p = np.pack(target)
    if not p:
        print(f"팩 없음: {target}")
        return 1
    cwd = os.path.join(tempfile.gettempdir(), "moonlet-nova")
    os.makedirs(cwd, exist_ok=True)
    harness = {"prompt": p.prompt, "model": np.MODEL, "cwd": cwd, "tools": list(p.tools)}
    sid, seen, answered = None, 0, 0
    try:
        for i, text in enumerate(texts):
            if sid is None:
                code, r = _cc_req("POST", "/v1/sessions", {"text": text, "scope": np.NOVA, "target": target,
                                                          "title": f"[시험 {tid}] 노바", "harness": harness})
                if code != 200:
                    print(f"세션 열기 실패 {code} {r}")
                    return 1
                sid = r["session"]["id"]
            else:
                _cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": text, "harness": harness})
            time.sleep(2)
            for _ in range(200):  # 10분까지(묶음은 PC에서 가져오기를 기다린다)
                time.sleep(3)
                code, info = _cc_req("GET", f"/v1/sessions/{sid}")
                if code == 200 and info["session"]["status"] in ("idle", "closed", "interrupted"):
                    break
            code, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=400")
            evs = evs if isinstance(evs, list) else []
            new, seen = evs[seen:], len(evs)
            print(f"\n== 턴 {i + 1} [집주인 역] {text}")
            for e in new:
                d = e["data"]
                if e["kind"] == "tool":
                    print(f"도구: {d.get('name')} {d.get('summary') or ''}")
                elif e["kind"] == "tool_result":
                    print(f"도구 결과: {json.dumps(d, ensure_ascii=False)[:800]}")
                elif e["kind"] == "text":
                    print(f"답:\n{(d.get('text') or '')[:2000]}")
                elif e["kind"] == "turn_end":
                    print(f"턴 끝: {d.get('status')} {d.get('error') or ''} {d.get('duration_ms')}ms")
            answered += any(e["kind"] == "text" for e in new)
        return 0 if answered == len(texts) else 1
    finally:
        if sid:
            print(cc_purge_session(sid))


def cc_live_tfmod(tid, question, addr="/Leader"):
    """DV-1258(LEADER-949): 운영 엔진에 tf 모듈 대화(소속 tf_module) 한 턴 → 답을 찍고 지운다. 0 답 있음 · 1 없음.
    프롬프트는 그 모듈 홈의 MODULE.md + 서버의 읽기 전용 안내(CHAT_NOTE) — 서버의 tf module show 전문과 같지 않다(층 규칙 앞부분 없음).
    서버 설정(server.env)·tf CLI를 쓰지 않으려고 이렇게 줄였다. 엔진이 소속마다 붙이는 맥락 층을 보는 용도."""
    import ast
    import tempfile
    # tf_module은 서버 의존(sqlalchemy)을 끌어와 이 python에서 import가 안 된다 — 상수 두 개만 글에서 꺼낸다
    with open(f"{APP}/server/moonlet_server/tf_module.py", encoding="utf-8") as f:
        consts = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(f.read()).body
                  if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                  and n.targets[0].id in ("CHAT_NOTE", "CHAT_TOOLS")}
    CHAT_NOTE, CHAT_TOOLS = consts["CHAT_NOTE"], consts["CHAT_TOOLS"]
    home = os.path.expanduser(f"~/workspace/moonlet/.taskforce/homes/{addr.strip('/')}")
    with open(os.path.join(home, "MODULE.md"), encoding="utf-8") as f:
        prompt = f.read() + CHAT_NOTE
    cwd = os.path.join(tempfile.gettempdir(), "moonlet-tfmod")
    os.makedirs(cwd, exist_ok=True)
    body = {"text": question, "scope": "tf_module", "target": f"moonlet:/:{addr}", "title": f"[시험 {tid}] {addr}",
            "harness": {"prompt": prompt, "model": "claude-sonnet-5", "cwd": cwd, "tools": list(CHAT_TOOLS)}}
    code, r = _cc_req("POST", "/v1/sessions", body)
    if code != 200:
        print(f"세션 열기 실패 {code} {r}")
        return 1
    sid = r["session"]["id"]
    try:
        for _ in range(100):
            time.sleep(3)
            code, info = _cc_req("GET", f"/v1/sessions/{sid}")
            if code == 200 and info["session"]["status"] in ("idle", "closed", "interrupted"):
                break
        code, evs = _cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        evs = evs if isinstance(evs, list) else []
        print(f"질문: {question}")
        for e in evs:
            d = e["data"]
            if e["kind"] == "tool":
                print(f"도구: {d.get('name')} {d.get('summary') or ''}")
            elif e["kind"] == "text":
                print(f"답:\n{d.get('text')}")
            elif e["kind"] == "turn_end":
                print(f"턴 끝: {d.get('status')} {d.get('error') or ''} {d.get('duration_ms')}ms")
        return 0 if any(e["kind"] == "text" for e in evs) else 1
    finally:
        print(cc_purge_session(sid))


def cc_purge_session(sid):
    """시험 세션 하나를 엔진 DB에서 완전히 지운다(API에 삭제가 없어서 — 집주인 '끝난 세션' 목록에 시험이 안 남게, DV-375).
    엔진 데이터 전체가 아니라 이 세션 id 하나(와 그 턴·이벤트·질문)만 지운다."""
    import sqlite3
    db = "/Users/stella/srv/moonlet/data/cc/engine.db"
    if not os.path.exists(db):
        return "엔진 DB 없음(지울 것 없음)"
    con = sqlite3.connect(db)
    try:
        turn_ids = [r[0] for r in con.execute("select id from cc_turns where session_id=?", (sid,))]
        con.execute("delete from cc_events where session_id=?", (sid,))
        con.execute("delete from cc_asks where session_id=?", (sid,))
        con.execute("delete from cc_turns where session_id=?", (sid,))
        n = con.execute("delete from cc_sessions where id=?", (sid,)).rowcount
        for table in ("cc_session_backends", "cc_tf_links", "cc_session_scopes", "cc_commands"):  # 있으면(엔진 DB 4·3·9·10단계)
            with contextlib.suppress(sqlite3.OperationalError):
                con.execute(f"delete from {table} where session_id=?", (sid,))
        con.commit()
        hist = f"/Users/stella/srv/moonlet/data/cc/openrouter/{sid}.json"  # openrouter 대화 기록(DV-443)
        if os.path.exists(hist):
            os.remove(hist)
        return f"세션 {sid} 지움(행 {n}, 턴 {turn_ids})"
    finally:
        con.close()


SCREEN_PY = """
import json
from fastapi.testclient import TestClient
from moonlet_server.config import Settings
from moonlet_server.main import create_app
from moonlet_server.security import GoogleIdentity, InvalidToken

OWNER = "owner-check@example.com"


class FakeGoogle:
    def verify(self, token):
        if not token.startswith("valid:"):
            raise InvalidToken("bad token")
        return GoogleIdentity(email=token.removeprefix("valid:"), name="t", picture=None)


settings = Settings(_env_file=None, owner_email=OWNER, jwt_secret="test-secret-0123456789abcdef0123456789",
                     database_url="sqlite:///{db}", tf_nodes_file="{nodes}", tf_watch=False, studio_watch=False)
with TestClient(create_app(settings, FakeGoogle())) as c:
    r = c.post("/api/auth/google", json={{"id_token": f"valid:{{OWNER}}"}})
    headers = {{"Authorization": f"Bearer {{r.json()['access_token']}}"}}
    me = c.get("/api/me", headers=headers).json()
    print("menu:", [(m["key"], m.get("title")) for m in me.get("menus", []) if m["key"] == "admin.cc"])
    all_page = c.post("/api/ui/screen", json={{"route": "home/all", "params": {{}}}}, headers=headers).json()
    print("home/all에 '그리핀':", "그리핀" in json.dumps(all_page, ensure_ascii=False))
    page = c.post("/api/ui/screen", json={{"route": "admin.cc", "params": {{}}}}, headers=headers).json()
    print(json.dumps(page, ensure_ascii=False))
"""


SIZES_PY = SCREEN_PY.split("    me = c.get")[0] + """
    from moonlet_server.ui.delta import size
    sid = {sid}
    info = c.app.state.cc.session(sid)["session"]
    def get(route, params, v, have=None):
        body = {{"route": route, "params": params, **({{"have": have}} if have else {{}})}}
        r = c.post("/api/ui/screen", json=body, headers=headers | {{"X-Moonlet-UI": str(v)}})
        assert r.status_code == 200, r.text
        return r.json()
    def keys(page):
        out, todo = {{}}, list(page["body"])
        while todo:
            n = todo.pop()
            if isinstance(n, dict):
                if "key" in n and "h" in n:
                    out[n["key"]] = n["h"]
                todo += n.get("children") or []
        return out
    for route, params in (("admin.cc/session", {{"s": str(sid)}}), ("admin.cc/session", {{"s": str(sid), "pages": "9"}}),
                          ("admin.cc/repo", {{"r": str(info["repo_id"])}}), ("admin.cc/archive", {{}})):
        old = get(route, params, 20)
        first = get(route, params, 21)
        again = get(route, params, 21, keys(first))
        same = sum(1 for n in json.dumps(again).split('"type": "same"')) - 1
        print(f"{{route}} {{params}}: 렌더러20 {{size(old)}}B · 렌더러21 처음 {{size(first)}}B · 렌더러21 have로 다시 {{size(again)}}B (same {{same}}개)")
"""


LINKS_PY = SCREEN_PY.split("settings = Settings(")[0] + """
import re
settings = Settings(_env_file=None, owner_email=OWNER, jwt_secret="test-secret-0123456789abcdef0123456789",
                    database_url="sqlite:///{db}", tf_watch=False, studio_watch=False)
with TestClient(create_app(settings, FakeGoogle())) as c:
    r = c.post("/api/auth/google", json={{"id_token": f"valid:{{OWNER}}"}})
    headers = {{"Authorization": f"Bearer {{r.json()['access_token']}}", "X-Moonlet-UI": "{renderer}"}}
    page = c.post("/api/ui/screen", json={{"route": "admin.cc/session", "params": {{"s": "{sid}", "pages": "9"}}}}, headers=headers).json()
    todo, linked, plain = [page], [], []
    num = re.compile(r"(?<![A-Za-z0-9_.-])(?:[a-z0-9][a-z0-9_-]*\\.)?[A-Z][A-Z0-9_]*-\\d+(?![A-Za-z0-9_-])")
    while todo:
        n = todo.pop()
        if isinstance(n, dict):
            if n.get("type") == "text":
                for run in n.get("runs") or [{{"text": n.get("text") or ""}}]:
                    if (run.get("url") or "").startswith("moonlet://tf"):
                        linked.append((run["text"], run["url"]))
                        if not re.search(r"moonlet\\.|LEADER-6\\d\\d|DV-6\\d\\d", run["text"]):
                            whole = "".join(x["text"] for x in n["runs"])
                            at = whole.find(run["text"])
                            print("다른 번호 링크:", repr(whole[max(0, at - 60):at + 40]))
                    elif not run.get("code") and num.search(run.get("text") or ""):
                        plain += num.findall(run["text"])
                        print("안 됨:", n.get("style"), repr(run["text"][:90]))
            todo += list(n.values())
        elif isinstance(n, list):
            todo += n
    from moonlet_server.ui.screens import cc as cc_ui
    pat = cc_ui._TF_PREFIXES.get(settings.cc_tf_node)
    found = pat and (pat[1][0] if isinstance(pat[1], tuple) else pat[1])  # DV-699 뒤로 (정규식, 가장 큰 번호)
    print("tf 노드:", [n.id for n in cc_ui.tfcore.load_nodes(settings)], "· 번호 꼴:", found and found.pattern[:160])
    print(f"렌더러 {renderer} · 링크 {{len(linked)}}개 · 링크 안 된 번호 꼴 {{len(plain)}}개")
    print("링크 예:", linked[:12])
    print("링크 안 됨 예:", sorted(set(plain))[:30])
    # 앱처럼 열어 보기: 새 앱(ScreenLink.parse → tf/ticket t=<번호>) · 옛 앱(경로를 route로)
    for text, url in list(dict.fromkeys(linked))[:6]:
        path = url.removeprefix("moonlet://")
        for name, route, params in (("새 앱", "tf/ticket", {{"t": path.removeprefix("tf/")}}), ("옛 앱", path, {{}})):
            r = c.post("/api/ui/screen", json={{"route": route, "params": params}}, headers=headers)
            body = r.text
            title = (r.json().get("title") if r.headers.get("content-type", "").startswith("application/json") else None)
            print(f"열기 {{text}} {{name}}: {{r.status_code}} title={{title!r}} {{body[:160] if r.status_code != 200 else ''}}")
"""


def cc_links(tid, sid, server_dir, renderer="25"):
    """DV-699(LEADER-684): 그 세션 대화를 <server_dir> 코드 + 실제 tf board(기본 노드 파일) + 운영 엔진으로 그려
    글 속 tf 번호 링크 수와 링크 안 된 번호 꼴을 찍는다(읽기 전용, 운영 DB 안 씀 — cc-screen과 같은 임시 TestClient)."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    db = f"{WORK}/cc-smoke/{tid}-links.db"
    os.makedirs(os.path.dirname(db), exist_ok=True)
    r = subprocess.run([uv, "run", "--frozen", "--project", server_dir, "python", "-c", LINKS_PY.format(db=db, sid=int(sid), renderer=int(renderer))],
                       cwd=server_dir, capture_output=True, text=True, timeout=180)
    print((r.stdout + r.stderr).strip()[-4000:])
    if os.path.exists(db):
        os.remove(db)
    return r.returncode


TF_UI_PADS_PY = """
import json, sys
from moonlet_server.ui import compat
from moonlet_server.ui.screens import tf as T
for e in json.load(sys.stdin)["thread"]:
    if "```moonlet-ui" not in str(e.get("text", "")):
        continue
    bubble = T._thread_bubble(e, {})["children"][1]
    print(f"글 seq {e['seq']} {e['author']} · 말풍선 spacing={bubble.get('spacing')}")
    for i, n in enumerate(bubble["children"]):
        if n:
            ui = compat.CHAT_UI_ALT in n
            print(" ", i, "UI" if ui else n.get("type"), (n["children"][0].get("type") if ui else ""), "padding", n.get("padding"))
"""


def tf_ui_pads(ticket):
    """DV-1886: 배포 클론 코드의 스레드 말풍선 함수를 실제 티켓 스레드(tf show)에 돌려 UI 블록의 padding을 찍는다(읽기 전용, 로그인 없음)."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    show = subprocess.run(["tf", "show", ticket], capture_output=True, text=True, timeout=60)
    if show.returncode:
        print((show.stdout + show.stderr).strip()[-500:])
        return 1
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", TF_UI_PADS_PY],
                       cwd=f"{APP}/server", input=show.stdout, capture_output=True, text=True, timeout=120)
    print((r.stdout + r.stderr).strip()[-4000:])
    return r.returncode


def cc_sizes(tid, sid):
    """AR-41 응답 크기 전후(읽기 전용): 배포 클론 코드 + 운영 엔진, 운영 DB를 안 쓰는 임시 TestClient(cc-screen과 같은 길)로
    한 세션의 대화·레포 목록·보관함을 렌더러 20(전) · 21 처음 · 21 have로 다시(후) 받아 바이트를 잰다. DV-615"""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    db = f"{WORK}/cc-smoke/{tid}-sizes.db"
    nodes = f"{WORK}/cc-smoke/{tid}-no-nodes.toml"
    os.makedirs(os.path.dirname(db), exist_ok=True)
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", SIZES_PY.format(db=db, nodes=nodes, sid=int(sid))],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=120)
    print((r.stdout + r.stderr).strip()[-3000:])
    for f in (db, nodes):
        if os.path.exists(f):
            os.remove(f)
    return r.returncode


RELEASE_SCREEN_PY = """
import json
from moonlet_server.ui.screens import releases as R
from moonlet_server.release_queue import ReleaseQueue


class FakeUser:
    is_owner = True


class FakeSettings:
    releases_dir = "{releases_dir}"


class FakeState:
    def __init__(self, release_queue):
        self.release_queue = release_queue
        self.settings = FakeSettings()


class FakeApp:
    def __init__(self, release_queue):
        self.state = FakeState(release_queue)


class FakeCtx:
    def __init__(self):
        self.user = FakeUser()
        self.app = FakeApp(ReleaseQueue("{app_repo}"))
        self.device_version_code = None
        self.device_platform = None
        self.release_platform = None
        self.params = {params}


screen = R.{fn}(FakeCtx())


def walk(nodes, depth=0):
    for n in nodes:
        t = n.get("type")
        if t == "section":
            print("  " * depth + f"## {{n.get('title')}}")
        elif t == "list_item":
            trailing = n.get("trailing", {{}}).get("label") if n.get("trailing") else None
            print("  " * depth + f"- {{n.get('title')}}" + (f" [{{trailing}}]" if trailing else "")
                  + (f" · {{n.get('supporting')}}" if n.get("supporting") else ""))
        elif t == "button":
            print("  " * depth + f"[버튼: {{n.get('label')}}]")
        elif t == "switch":
            print("  " * depth + f"[스위치: {{n.get('label')}} = {{n.get('value')}}]")
        elif t == "text":
            print("  " * depth + n.get("text", ""))
        for k in ("children", "items"):
            if n.get(k):
                walk(n[k], depth + 1)


walk(screen.get("body", []))
print("--- raw ---")
print(json.dumps(screen, ensure_ascii=False))
"""


def release_screen_check(platform=None, version=None):
    """배포 클론 코드로 '배포 상태'(home/deploy) 화면을 실제 releases/ 데이터로 그려 확인(로그인 흉내 없이 직접 호출, 읽기 전용, DV-534).
    platform·version을 주면 버전 상세(home/releases/version)를 그린다(DV-1431)."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    params = {"platform": platform, "version": version} if platform else {}
    code = RELEASE_SCREEN_PY.format(releases_dir=RELEASES, app_repo=APP, params=repr(params),
                                    fn="version" if platform else "deploy")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", code],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=60)
    print((r.stdout + r.stderr).strip())
    return r.returncode


def cc_screen(tid):
    """실제 설치된 엔진을 서버(cc.py EngineClient)가 보는지, 운영 DB를 안 쓰는 임시 TestClient로 admin.cc 화면을 받아 확인한다."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    db = f"{WORK}/cc-smoke/{tid}-check.db"
    nodes = f"{WORK}/cc-smoke/{tid}-no-nodes.toml"
    os.makedirs(os.path.dirname(db), exist_ok=True)
    code = SCREEN_PY.format(db=db, nodes=nodes)
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", code],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=60)
    print((r.stdout + r.stderr).strip())
    for f in (db, nodes):
        if os.path.exists(f):
            os.remove(f)
    return r.returncode


EVENTS_PY = """
import datetime, json
from moonlet_server.cc import EngineClient
from moonlet_server.config import Settings

kst = datetime.timezone(datetime.timedelta(hours=9))
for e in EngineClient(Settings(_env_file=None)).events({sid}, {n}):
    at = datetime.datetime.fromtimestamp(e["at"], kst).strftime("%H:%M:%S.%f")[:-3]
    d = {{k: v for k, v in (e.get("data") or {{}}).items() if k != "text"}}
    print(e["seq"], at, "turn", e.get("turn"), e["kind"], json.dumps(d, ensure_ascii=False)[:160])
"""


def cc_repos():
    code, out = _cc_req("GET", "/v1/repos")
    if code != 200:
        print(f"엔진 /v1/repos 실패: {code} {out}")
        return 1
    for r in out:
        print(f"{r['id']:>3} {r['name']:<16} git={r.get('git', '?')!s:<5} {r['path']}")
    print(f"총 {len(out)}개")
    return 0


def cc_repo_add(path, name=""):
    """그리핀 레포 등록(LEADER-559). 검사(홈 아래·~/srv 밖·있는 폴더)는 엔진이 한다. 이미 있으면(409) 0."""
    code, out = _cc_req("POST", "/v1/repos", {"path": path, "name": name})
    print(f"{path} → {code} {out}")
    return 0 if code in (200, 409) else 1


def cc_repo_del(rid):
    """그리핀 레포 등록 지우기(엔진 DELETE /v1/repos/<id>, 열린 세션이 있으면 엔진이 409로 거절). DV-536"""
    code, out = _cc_req("DELETE", f"/v1/repos/{int(rid)}")
    print(f"repo {rid} 지우기 → {code} {out}")
    return 0 if code in (200, 204) else 1


def cc_events(sid, n="60"):
    """엔진 이벤트 시각 보기(DV-480: '생각 중'이 남은 턴의 끝 시각 맞추기). 배포 클론 코드의 EngineClient로 읽기만."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c",
                        EVENTS_PY.format(sid=int(sid), n=int(n))],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=60)
    print((r.stdout + r.stderr).strip())
    return r.returncode


def tf_check():
    code, out = run("tf", "engine-upgrade", "--check")
    try:
        chk = json.loads(out)
    except ValueError:
        print(f"$ tf engine-upgrade --check (종료 {code})\n{out}")
        return 1
    du = glob.glob(f"{VENV}/lib/python*/site-packages/taskforce-*.dist-info/direct_url.json")
    vcs = json.load(open(du[0])).get("vcs_info", {}) if du else {}
    remote = run("git", "ls-remote", ENGINE, "main")[1].split()[:1]
    remote = remote[0] if remote else "?"
    ok = (chk.get("ref") == "main" and chk.get("installed") == chk.get("latest") == remote
          and vcs.get("commit_id") == remote and vcs.get("requested_revision") in ("main", remote))
    print(f"ref {chk.get('ref')} · installed {str(chk.get('installed'))[:7]} · latest {str(chk.get('latest'))[:7]} · "
          f"ls-remote main {remote[:7]} · requested_revision {str(vcs.get('requested_revision'))[:12]} · "
          f"commit_id {str(vcs.get('commit_id'))[:7]} · new_version {chk.get('new_version')} · pending {chk.get('pending')}"
          f" (종료 {code}) → {'정상' if ok else '문제 있음'}")
    return 0 if ok else 1


def billing_storage():
    """DV-479 조사용(읽기 전용): 계정 전체 Actions/Packages 공유 저장 사용량(청구 기준, GB)."""
    code, out = run("gh", "api", "users/vulpeszerda/settings/billing/shared-storage")
    print(out if code == 0 else f"조회 실패(종료 {code})\n{out}")
    return 0


def run_fail_log(run_id):
    """DV-479 조사용(읽기 전용): 그 run의 실패한 job 로그 끝부분을 찍는다."""
    code, out = run("gh", "run", "view", run_id, "--log-failed", "-R", "vulpeszerda/moonlet")
    print(out[-4000:] if code == 0 else f"조회 실패(종료 {code})\n{out}")
    return 0


def actions_artifacts_all():
    """DV-479 조사용(읽기 전용): 레포 전체 artifact(이름 불문) 목록·용량 합계. moonlet-msi 말고 다른 산출물도 쌓이는지 본다."""
    code, out = run("gh", "api", "repos/vulpeszerda/moonlet/actions/artifacts?per_page=100", "--paginate",
                     "--jq", ".artifacts[] | [.id, .name, .size_in_bytes, .created_at] | @tsv")
    if code != 0:
        print(f"조회 실패(종료 {code})\n{out}")
        return 1
    rows = [line.split("\t") for line in out.splitlines() if line.strip()]
    total = sum(int(r[2]) for r in rows) if rows else 0
    print(f"artifact 총 {len(rows)}개 {total / 1e6:.0f}MB")
    for r in rows:
        print(r)
    return 0


def windows_build_check(branch):
    """windows-desktop.yml을 머지 전 브랜치에서 시험한다(DV-525): 시험 버전으로 빌드 → draft 릴리스 msi-<run>에서 MSI를
    받아 크기 확인 → draft 지움. 게시·알림은 없다(서버에 안 올림). 0 됨 · 1 실패(단계와 출력)."""
    repo = "vulpeszerda/moonlet"
    run_id = _windows_test_build(repo, branch)
    if not run_id:
        return 1
    d = f"{HOME}/tmp/wincheck-{run_id}"
    code, out = run("gh", "release", "download", f"msi-{run_id}", "-R", repo, "-p", "*.msi", "-D", d)
    files = [(n, os.path.getsize(f"{d}/{n}")) for n in os.listdir(d)] if os.path.isdir(d) else []
    print(f"draft msi-{run_id} 받기 종료 {code} {out} → {files}")
    print(run("gh", "release", "delete", f"msi-{run_id}", "-R", repo, "--yes")[1] or f"draft msi-{run_id} 지움")
    shutil.rmtree(d, ignore_errors=True)
    return 0 if code == 0 and files and all(s > 0 for _, s in files) else 1


def windows_try(branch):
    """머지 전 브랜치의 Windows 앱을 집주인 PC에서 직접 눌러 보게 준비한다(DV-658): 시험 빌드 → draft MSI를 PC가
    몇 분만 유효한 주소로 받아 설치 없이 푼다(msiexec /a → %LOCALAPPDATA%\\MoonletTry\\app) → draft 지움.
    깔린 Moonlet은 건드리지 않는다. 주소(서명 토큰)는 출력하지 않는다. 0 풀림(Moonlet.exe 경로 출력) · 1 실패."""
    import urllib.error
    import urllib.request
    repo = "vulpeszerda/moonlet"
    run_id = _windows_test_build(repo, branch)
    if not run_id:
        return 1
    try:
        asset = run("gh", "api", f"repos/{repo}/releases", "--jq",
                    f'.[] | select(.tag_name == "msi-{run_id}") | .assets[0].url')[1]
        if not asset.startswith("https://"):
            print(f"draft msi-{run_id}의 MSI를 찾지 못함: {asset[:200]}")
            return 1

        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        req = urllib.request.Request(asset, headers={"Accept": "application/octet-stream",
                                                     "Authorization": f"Bearer {run('gh', 'auth', 'token')[1]}"})
        try:
            urllib.request.build_opener(NoRedirect).open(req, timeout=30)
            print("내려받기 주소를 받지 못함(넘겨주기 없음)")
            return 1
        except urllib.error.HTTPError as e:
            url = e.headers.get("Location", "")
        if not url.startswith("https://"):
            print("내려받기 주소를 받지 못함")
            return 1
        script = "\n".join([
            "$ProgressPreference = 'SilentlyContinue'",
            "$d = Join-Path $env:LOCALAPPDATA 'MoonletTry'",
            "Get-Process Moonlet -ErrorAction SilentlyContinue | Where-Object { $_.Path -like \"$d*\" } | Stop-Process -Force",
            "Remove-Item $d -Recurse -Force -ErrorAction SilentlyContinue",
            "New-Item -ItemType Directory $d | Out-Null",
            f"Invoke-WebRequest -UseBasicParsing -Uri '{url}' -OutFile \"$d\\Moonlet.msi\"",
            "\"msi $((Get-Item \"$d\\Moonlet.msi\").Length) bytes\"",
            "$p = Start-Process msiexec -ArgumentList '/a', \"`\"$d\\Moonlet.msi`\"\", '/qn', \"TARGETDIR=`\"$d\\app`\"\" -Wait -PassThru",
            "\"msiexec /a exit $($p.ExitCode)\"",
            "Get-ChildItem \"$d\\app\" -Recurse -Filter Moonlet.exe | Select-Object -ExpandProperty FullName",
        ])
        p = subprocess.run(["/Users/stella/.local/bin/moonlet-rc", "--actor", "DV", "ps", "--stdin", "--timeout", "600"],
                           input=script, capture_output=True, text=True)
        out = (p.stdout + p.stderr).replace(url, "<주소>").strip()
        print(f"PC에서 받고 풀기 종료 {p.returncode}\n{out[-1500:]}")
        return 0 if p.returncode == 0 and "Moonlet.exe" in out else 1
    finally:
        print(run("gh", "release", "delete", f"msi-{run_id}", "-R", repo, "--yes")[1] or f"draft msi-{run_id} 지움")


RC = "/Users/stella/.local/bin/moonlet-rc"


def desktop_shot(tid, title="Moonlet —"):
    """배포된 데스크톱 앱의 실제 창을 집주인 Windows PC에서 찍는다(DV-827 — 머지 뒤 '실기기 확인'용).
    조종 가능·사람이 2분 넘게 안 씀을 확인 → 맨 앞 창 기억 → 제목에 <title>이 든 창(기본 깔린 Moonlet 본 창, 시험 앱은
    windows-try로 띄운 뒤 그 창 제목) → 앞으로 → 전체 화면 shot → 원래 창을 다시 앞으로. 화면 이동·클릭은 하지 않는다(그건 Claude가
    moonlet-rc 루프로). 0 찍음(PNG 경로) · 2 지금 못 찍음(꺼짐·허용 꺼짐·사람이 쓰는 중 — 이유 출력) · 1 실패."""
    def rc(*a):
        p = subprocess.run([RC, "--actor", tid, *a], capture_output=True, text=True)
        return p.returncode, (p.stdout + p.stderr).strip()
    code, out = rc("devices")
    if code != 0 or "조종 가능" not in out:
        print(f"PC를 조종할 수 없음: {out[:300]}")
        return 2
    code, out = rc("info")
    m = re.search(r"마지막 입력[^:]*:\s*(\d+)초", out)
    if code != 0 or not m or "보안 화면" in out:
        print(f"PC 상태를 모름: {out[:300]}")
        return 2
    if int(m.group(1)) < 120:
        print(f"사람이 {m.group(1)}초 전에 입력함 — 2분 뒤 다시")
        return 2
    code, out = rc("windows")
    front, target = None, None
    for line in out.splitlines():
        f = line.split("\t")
        if len(f) < 4:
            continue
        wid = f[0].lstrip("* ").strip()
        if line.startswith("*"):
            front = wid
        if f[1] == "Moonlet.exe" and title in f[3] and "원격 조종 중" not in f[3]:
            target = target or wid
    if not target:
        print(f"제목에 '{title}'이 든 Moonlet 창이 없음:\n{out[:800]}")
        return 1
    os.makedirs(f"{WORK}/desk-{tid}", exist_ok=True)
    png = f"{WORK}/desk-{tid}/{time.strftime('%H%M%S')}.png"
    try:
        rc("focus", target)
        time.sleep(1)
        code, out = rc("shot", "-o", png)
    finally:
        if front and front != target:
            rc("focus", front)
    if code != 0 or not os.path.isfile(png) or os.path.getsize(png) == 0:
        print(f"shot 실패: {out[:300]}")
        return 1
    print(f"{png} {os.path.getsize(png)}바이트 · 원래 맨 앞 창 {front} 되돌림")
    return 0


def pc_app_at_least(want):
    """DV-1884: 집주인 PC에 깔린 Moonlet.exe 버전이 want 이상인가(읽기만). (됐나, 본 버전 글)."""
    p = subprocess.run([RC, "ps", r'(Get-Item "$env:LOCALAPPDATA\Moonlet\Moonlet.exe").VersionInfo.ProductVersion'],
                       capture_output=True, text=True, timeout=90)
    m = re.search(r"\d+\.\d+\.\d+", p.stdout)
    if p.returncode != 0 or not m:
        return False, "모름"
    ver = m.group(0)
    return [int(x) for x in ver.split(".")] >= [int(x) for x in want.split(".")], ver


def pc_idle_wait(secs, idle=600, gone="", min_ver=""):
    """DV-1785: 집주인 PC가 조종 가능하고 마지막 입력(사람·조종)이 idle초 넘게 지날 때까지 1분마다 본다(tf await용, 읽기만).
    gone(DV-1884)을 주면 창 목록 줄에 그 글자가 든 창(예: PickerHost.exe = 방화벽 허용 창)이 없어야 빔으로 본다.
    min_ver를 주면 깔린 앱이 그 버전 이상이어야 빔으로 본다(업데이트는 집주인이 누른다).
    보안 화면(잠금)이면 비었다고 보지 않는다. 0 빔 · 1 시간 끝(마지막 상태 출력)."""
    end = time.time() + secs
    while True:
        why = ""
        try:
            d = subprocess.run([RC, "devices"], capture_output=True, text=True, timeout=60)
            out = subprocess.run([RC, "info"], capture_output=True, text=True, timeout=60)
            txt = out.stdout + out.stderr
            m = re.search(r"마지막 입력[^:]*:\s*(\d+)초", txt)
            ok = d.returncode == 0 and "조종 가능" in d.stdout and out.returncode == 0 and "보안 화면" not in txt
            why = f"조종 가능 {ok} · 마지막 입력 {m.group(1) if m else '모름'}초 전"
            if ok and m and int(m.group(1)) >= idle:
                w = subprocess.run([RC, "windows"], capture_output=True, text=True, timeout=60) if gone else None
                if not gone or (w.returncode == 0 and w.stdout.strip() and gone not in w.stdout):
                    new, ver = pc_app_at_least(min_ver) if min_ver else (True, "")
                    if new:
                        print(time.strftime("%Y-%m-%d %H:%M:%S"), "PC가 빔 —", why, ver, flush=True)
                        return 0
                    why += f" · 깔린 앱 {ver}(기다림 {min_ver} 이상)"
                else:
                    why += f" · '{gone}' 창이 남음(또는 창 목록을 못 봄 rc {w.returncode})"
        except subprocess.TimeoutExpired:
            why = "moonlet-rc 응답 없음"
        if time.time() > end:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), "시간 끝 —", why, flush=True)
            return 1
        time.sleep(max(1, min(60, end - time.time())))


def _windows_test_build(repo, branch):
    """브랜치에서 windows-desktop.yml을 시험 버전으로 돌려 끝날 때까지 기다린다. 성공하면 run id, 아니면 None(출력에 이유)."""
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 10))
    run_id = branch if branch.isdigit() else ""  # 이미 시작된 시험 빌드를 이어 기다림(DV-1884)
    if not run_id:
        code, out = run("gh", "workflow", "run", "windows-desktop.yml", "-R", repo, "--ref", branch,
                        "-f", "version_code=9999", "-f", "version_name=1.0.250")
        print(out)
        if code != 0:
            return None
        m = re.search(r"/actions/runs/(\d+)", out)
        run_id = m.group(1) if m else ""
    for _ in range(30):
        if run_id:
            break
        time.sleep(2)
        run_id = run("gh", "run", "list", "-R", repo, "--workflow", "windows-desktop.yml", "--branch", branch,
                     "--limit", "5", "--json", "databaseId,createdAt",
                     "--jq", f'[.[] | select(.createdAt >= "{started}")] | last | .databaseId // empty')[1]
    if not run_id:
        print("실행을 찾지 못함")
        return None
    print(f"run {run_id} 기다림")
    # watch는 GitHub 조회가 한 번만 실패해도(HTTP 500) 빌드 실패처럼 끝난다(DV-1884) — 실행이 끝난 것을 확인하고 판정한다.
    # 30분 안에 안 끝나면 그만둔다.
    end = time.time() + 1800
    while time.time() < end:
        code, out = run("gh", "run", "watch", run_id, "-R", repo, "--exit-status", "--interval", "30")
        if code == 0:
            return run_id
        st = run("gh", "run", "view", run_id, "-R", repo, "--json", "status", "--jq", ".status")[1].strip()
        if st == "completed":
            print(f"빌드 실패\n{out[-2000:]}")
            return None
        print(f"조회가 끊김(상태 {st[:80] or '모름'}) — 30초 뒤 다시 봄", flush=True)
        time.sleep(30)
    print(f"30분 안에 안 끝남 — run {run_id}")
    return None


def capture(tid, ref, name, width="900"):
    d = f"{WORK}/cap-{tid}"
    os.makedirs(d, exist_ok=True)
    src, png = f"{d}/{name}", f"{d}/{os.path.splitext(name)[0]}.png"
    code, out = run("tf", "fetch", ref, src)
    if code != 0:
        print(f"$ tf fetch (종료 {code})\n{out}")
        return 1
    # 헤드리스 Chrome 창은 500px보다 좁아지지 않는다(DV-1202: 412로 주면 500으로 그리고 412로 잘림).
    # 좁은 폭은 창 500 + html zoom(500/폭)으로 그 폭 배치를 만들고, 배율을 줄여 PNG 폭을 폭×2로 맞춘다.
    w, zoom, scale = int(width), "", "2"
    if w < 500:
        zoom, scale, width = f"<style>html{{zoom:{500 / w:.6f}}}</style>", f"{2 * w / 500:.6f}", "500"
    shot = f"{d}/shot.html" if zoom else src
    if zoom:
        with open(shot, "w") as f:
            f.write(open(src).read() + zoom)
    with open(f"{d}/cap.html", "w") as f:
        f.write(open(src).read() + zoom + open(f"{HOME}/bin/capture-tail.html").read())
    base = [CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={d}/p", "--hide-scrollbars", "--virtual-time-budget=3000"]
    p = subprocess.run(base + [f"--window-size={width},600", "--dump-dom", f"file://{d}/cap.html#m"], capture_output=True, text=True)
    m = p.stdout.rsplit('<pre id="dvout">', 1)[-1].split("</pre>", 1)[0]
    try:
        chk = json.loads(m)
    except ValueError:
        print(f"점검 JSON을 못 읽음\n{p.stderr[-2000:]}")
        return 1
    code, out = run(*base, f"--force-device-scale-factor={scale}", f"--window-size={width},{chk['h'] + 20}", f"--screenshot={png}", f"file://{shot}")
    if not os.path.isfile(png):
        print(f"$ chrome --screenshot (종료 {code})\n{out}")
        return 1
    print(f"{png}\n{json.dumps(chk, ensure_ascii=False)}")
    return 0 if chk["fontOk"] and not (chk["dupIds"] or chk["overlap"] or chk["wide"]) else 1


def capture_measure(tid, name, width="1200"):
    """DV-1819: capture가 받은 시안 HTML의 자리를 재어 JSON으로(bin/measure-tail.html). 폭은 500 이상만."""
    d = f"{WORK}/cap-{tid}"
    with open(f"{d}/measure.html", "w") as f:
        f.write(open(f"{d}/{name}").read() + open(f"{HOME}/bin/measure-tail.html").read())
    p = subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={d}/p", "--hide-scrollbars",
                        "--virtual-time-budget=3000", f"--window-size={width},600", "--dump-dom", f"file://{d}/measure.html"],
                       capture_output=True, text=True, timeout=120)
    try:
        o = json.loads(html.unescape(p.stdout.rsplit('<pre id="dvout">', 1)[-1].split("</pre>", 1)[0]))
    except ValueError:
        print(f"자리 JSON을 못 읽음\n{p.stderr[-2000:]}")
        return 1
    for k, v in o.items():
        print(k, json.dumps(v, ensure_ascii=False))
    return 0


def crop(tid, y, h, width="900"):
    d = f"{WORK}/cap-{tid}"
    png = [p for p in glob.glob(f"{d}/*.png") if not os.path.basename(p).startswith("crop-")]
    if not png:
        print(f"{d}/*.png 없음 — capture를 먼저 돌려라")
        return 1
    y, h, width = int(y), int(h), int(width)
    out = f"{d}/crop-{y}.png"
    # sips는 cropOffset 0을 '가운데 자르기'로 읽는다(DV-1415) — 0 대신 1px.
    code, o = run("sips", "--cropOffset", str(max(y * 2, 1)), "0", "--cropToHeightWidth", str(h * 2), str(width * 2),
                  png[0], "--out", out)
    if code != 0 or not os.path.isfile(out):
        print(f"$ sips (종료 {code})\n{o}")
        return 1
    print(out)
    return 0


QUOTA_PY = """
import json, pathlib
from moonlet_server import claude_quota as q
usage = q.fetch_usage(__import__("time").time())
try:
    board = {"claude_quota": json.loads((pathlib.Path.home() / ".cache/taskforce/claude-usage.json").read_text())}
except Exception:
    board = {}
print("계정 조회:", "성공 " + ", ".join(f"{k} {round(v['utilization'] * 100)}%" for k, v in usage.items()) if usage else "실패/토큰 없음")
for line in (q.quota_lines([board], usage=usage) or {"lines": []})["lines"]:
    print(f"{line['label']} ({line['tone']})")
"""


def claude_quota():
    """배포 클론의 서버 코드로 Claude 사용량 줄을 계산해 찍는다(DV-288, UP-177). 토큰은 프로세스 안에서만 쓰이고 출력하지 않는다."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", QUOTA_PY],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=60)
    print(r.stdout.strip() or r.stderr.strip()[-500:])
    return r.returncode


LOGIN_PROBE_PY = r"""
import asyncio, os, re, signal, sys, time, fcntl, struct, termios, subprocess
from moonlet_server import claude_login as cl
BIN = "/opt/homebrew/bin/claude"
m = cl.ClaudeLoginManager(BIN)
ver = subprocess.run([BIN, "--version"], capture_output=True, text=True, env=m._env()).stdout.strip()
print("claude:", BIN, "|", ver)
def red(t):  # 쿼리 값은 길이만 남긴다(state·challenge를 찍지 않음)
    return re.sub(r"=([^&\s\x07\x1b]+)", lambda x: f"=<{len(x.group(1))}자>", re.sub(r"\?([^=&\s\x07\x1b]+)(?=[\s\x07\x1b]|$)", lambda x: f"?<{len(x.group(1))}자>", t))
master, slave = os.openpty()
fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 1000, 0, 0))
KIND = sys.argv[1] if len(sys.argv) > 1 else cl.LOGIN  # DV-14631: setup-token도(코드 넣기 전 출력엔 토큰이 없다)
print("종류:", KIND)
p = subprocess.Popen([BIN, *cl._ARGS[KIND]], stdin=slave, stdout=slave, stderr=slave,
                     env=m._env(), start_new_session=True)
os.set_blocking(master, False)
t_spawn = time.time()
buf = bytearray(); end = time.time() + 30; seen = None
try:
    while time.time() < end and p.poll() is None:
        try:
            chunk = os.read(master, 65536)
            buf += chunk
        except (BlockingIOError, OSError):
            time.sleep(0.05)
        t = cl._clean(buf)
        if "Pastecode" in t.replace(" ", "") and seen is None:  # DV-14631: setup-token은 띄어쓰기 없이 그린다
            seen = time.time(); end = min(end, seen + 2)
            print(f"프롬프트까지 {seen - t_spawn:.1f}초")
finally:
    if p.poll() is None:
        os.killpg(p.pid, signal.SIGTERM)
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:  # DV-14631: setup-token은 SIGTERM에 안 끝나기도 한다
        print("SIGTERM 10초에 안 끝남 → SIGKILL")
        os.killpg(p.pid, signal.SIGKILL); p.wait(timeout=10)
    m.close()
raw = bytes(buf).decode(errors="replace")
text = cl._clean(buf)
print("종료 코드:", p.returncode, "(취소해서 끊음이면 음수)")
print("OSC8 링크:", [red(u) for u in re.findall(r"\x1b\]8;[^;]*;([^\x07\x1b]+)", raw)])
for i, line in enumerate(text.splitlines()):
    if line.strip():
        print(f"{i:02d}|", red(line.rstrip())[:300])
mt = cl._auth_url(text) if hasattr(cl, "_auth_url") else (lambda x: x and x.group(0))(cl._AUTH_URL.search(text))
print("URL 추출:", bool(mt), red(mt) if mt else "")
async def real_start():  # 서버의 start()를 그대로 — URL을 받고 코드 프롬프트에서 취소
    mm = cl.ClaudeLoginManager(BIN)
    pend = None
    try:
        t0 = time.time()
        pend = await mm.start(KIND)
        print("start():", red(pend.url), "· 프롬프트 대기 중:", pend.process.returncode is None, f"· 걸린 초 {time.time() - t0:.1f}")
    except Exception as e:
        print("start() 실패:", type(e).__name__, red(str(e))[:200])
    finally:
        await mm.cancel(); mm.close()
    if pend is not None:  # #1097: 취소(_discard) 뒤 CLI 프로세스가 남나
        for s in (1, 3, 6, 12):
            await asyncio.sleep(s - (0 if s == 1 else prev))
            prev = s
            try:
                os.killpg(pend.process.pid, 0); alive = True
            except ProcessLookupError:
                alive = False
            print(f"취소 {s}초 뒤 프로세스 묶음 남음:", alive, "· returncode:", pend.process.returncode)
            if not alive:
                break
        else:
            os.killpg(pend.process.pid, signal.SIGKILL); print("probe가 SIGKILL로 정리함")
asyncio.run(real_start())
lines = text.splitlines()
ui = next((i for i, l in enumerate(lines) if "/oauth/authorize" in l), None)
pi = next((i for i, l in enumerate(lines) if "Paste code" in l), None)
print("URL 줄:", ui, "· Paste code 줄:", pi)
"""


def claude_login_probe(tree, kind="login"):
    """그 트리의 서버 코드·설정으로 `claude auth login`을 PTY로 띄워 승인 URL·프롬프트 출력만 보고 코드 입력 전에 끊는다(DV-6314).
    인증 파일·키체인은 건드리지 않는다. URL 쿼리 값은 길이만 찍는다."""
    root = APP if tree in ("", "app") else os.path.join(HOME, tree)
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{root}/server", "python", "-c", LOGIN_PROBE_PY, kind],
                       cwd=f"{root}/server", capture_output=True, text=True, timeout=120)
    print(r.stdout.strip())
    if r.returncode:
        print(r.stderr.strip()[-800:])
    return r.returncode


AGENT_USAGE_PY = """
import json
from moonlet_server import agent_usage as u
for name, fn in (("codex", u.codex), ("kimi", u.kimi)):
    print(name, json.dumps(fn(), ensure_ascii=False, default=str))
for c in u.CLIS:
    print("version", json.dumps(u.version(c), ensure_ascii=False))
"""


def agent_usage():
    """배포 클론의 서버 코드로 'AI 사용량' 화면의 Codex·Kimi 한도와 CLI 버전을 한 번 계산해 찍는다(DV-1155, 읽기 전용).
    토큰은 agent_usage 안에서만 쓰이고 반환값에 없다. 업데이트는 부르지 않는다."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", AGENT_USAGE_PY],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=120)
    print(r.stdout.strip() or r.stderr.strip()[-500:])
    return r.returncode


FLOW_STALL_PY = """
import json, sys
from moonlet_server.ui.screens import tf as s
board = json.load(open(sys.argv[1]))
out = {}
for key, members in s._open_flows(board).items():
    st = s._flow_step(board, members)
    out[key] = {"stalled": st["stalled"], "human": st["human"], "working": st["working"], "text": st["text"][:80]}
print(json.dumps(out, ensure_ascii=False))
"""


def flow_stall(tree):
    """DV-1104(LEADER-879): 이 층의 지금 board로 열린 흐름마다 멈춤 판정을 배포 클론 코드(예전)와 <작업 트리> 코드(새)로 나란히(읽기 전용)."""
    import json as _json
    import tempfile
    tree = os.path.abspath(tree)
    if not tree.startswith(os.path.abspath("work") + os.sep):
        print("작업 트리는 work/ 아래만")
        return 2
    r = subprocess.run([os.path.expanduser("~/workspace/moonlet/.venv/bin/taskforce"), "ticket", "board", "--",
                        os.path.expanduser("~/workspace/moonlet")], capture_output=True, text=True, timeout=60)
    if r.returncode:
        print(r.stderr.strip()[-500:])
        return 1
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        f.write(r.stdout)
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    res = {}
    for name, root in (("old", f"{APP}/server"), ("new", f"{tree}/server")):
        p = subprocess.run([uv, "run", "--frozen", "--project", root, "python", "-c", FLOW_STALL_PY, f.name],
                           cwd=root, capture_output=True, text=True, timeout=120)
        if p.returncode:
            print(name, p.stderr.strip()[-800:])
            return 1
        res[name] = _json.loads(p.stdout.strip().splitlines()[-1])
    os.unlink(f.name)
    old, new = res["old"], res["new"]
    print(f"열린 흐름 {len(new)} · 예전 멈춤 {sum(1 for v in old.values() if v['stalled'])} · "
          f"새 멈춤 {sum(1 for v in new.values() if v['stalled'])} · 새 진행중 {sum(1 for v in new.values() if not v['stalled'])}")
    for key in new:
        o, n = old.get(key, {}).get("stalled"), new[key]["stalled"]
        mark = "멈춤→진행중" if o and not n else "진행중→멈춤" if n and not o else "멈춤" if n else "진행중"
        print(f"{mark}\t{key}\t예전: {o or '-'}\t새: {n or '-'}\t{new[key]['text']}")
    return 0


TF_PAUSE_TRY_PY = """
import json, subprocess, sys, time
from types import SimpleNamespace
from moonlet_server import tf
settings = SimpleNamespace(tf_nodes_file="", tf_cli_timeout_seconds=60)
who = SimpleNamespace(email="moonlet-tf DV")
cli = tf.TfCli(settings)
def node():
    return next(n for n in tf.load_nodes(settings) if n.id == sys.argv[1])
def wait(cond, sec=90):
    end = time.time() + sec
    while time.time() < end:
        n = node()
        if cond(n):
            return n
        time.sleep(2)
    return node()
def listing(n):
    out = subprocess.run([n.cli, "nodes", "--all", "--tree"], capture_output=True, text=True, timeout=30).stdout
    return next((l.strip() for l in out.splitlines() if l.strip().startswith(n.id)), "(목록에 없음)")
n = node()
print("시작", n.id, "state", n.state, "alive", n.alive, "paused", n.paused, "up", n.up)
if not n.alive:
    print("멈춤 시험 안 함: 지금 running이 아님"); sys.exit(2)
cli.instance(n, who, reason=sys.argv[2])
try:
    n = wait(lambda n: n.paused)
    print("멈춘 뒤", "state", n.state, "alive", n.alive, "paused", n.paused, "up", n.up)
    print("summary.paused", json.dumps(cli.summary(n).get("paused"), ensure_ascii=False))
    print("엔진 nodes 목록", listing(n))
    time.sleep(int(sys.argv[3]))
    n = wait(lambda n: n.paused)  # 하트비트를 몇 번 지나도 멈춤 그대로·살아 있음으로 보이나
    print(sys.argv[3] + "초 뒤", "state", n.state, "up", n.up, "/ 엔진 nodes 목록", listing(n))
finally:
    cli.instance(node(), who, resume=True, reason=sys.argv[2])  # 무슨 일이 있어도 다시 켠다
n = wait(lambda n: n.alive)
print("다시 켠 뒤", "state", n.state, "alive", n.alive, "paused", n.paused, "/ 엔진 nodes 목록", listing(n))
sys.exit(0 if n.alive else 1)
"""


def tf_pause_try(tree, node_id, reason, hold="70"):
    """DV-1253(LEADER-918): <작업 트리> 서버 코드(TfCli.instance)로 실제 tf 노드를 멈췄다가 hold초 뒤 바로 다시 켠다.
    멈춘 동안 노드 목록 state·summary.paused·엔진 `nodes` 목록(응답 없음으로 보이지 않나)을 찍는다. 끝은 늘 다시 켜기."""
    tree = os.path.abspath(tree)
    if not tree.startswith(os.path.abspath("work") + os.sep) or not hold.isdigit() or int(hold) > 300:
        print("작업 트리는 work/ 아래만, hold는 300초까지")
        return 2
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{tree}/server", "python", "-c", TF_PAUSE_TRY_PY, node_id, reason, hold],
                       cwd=f"{tree}/server", capture_output=True, text=True, timeout=600)
    print(r.stdout.strip())
    if r.returncode:
        print(r.stderr.strip()[-1500:])
    return r.returncode


def menu_visits(days):
    """메뉴(화면 경로의 첫 마디)별 방문 수를 집주인·가족으로 나눠 찍는다(DV-659). 세는 법은 usage_rollup.Period.visits와 같다
    (서버 화면 열기 + 앱 screen_time을 함께, 같은 사람·같은 화면 10분 안 다시 열기를 빼고, 재료 받기 state·git은 뺌 — DV-1597). 이름은 안 찍는다. DB는 읽기 전용."""
    import sqlite3
    from collections import Counter
    from datetime import datetime, timedelta, timezone
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    owners = {r[0] for r in db.execute("select id from users where is_owner")}
    since = (datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=int(days))).strftime("%Y-%m-%d %H:%M:%S")
    rows = db.execute("select user_id, name, target, at, ms from usage_events where (name='screen_time' or (name='screen' "
                      "and coalesce(detail,'native')='native')) and coalesce(status,0) < 400 and target is not null and at >= ?",
                      (since,)).fetchall()
    # DV-1597: 서버 화면 열기 + 앱 머문 시간(연 시각 = 떠난 시각 - ms)을 함께, 같은 사람·화면 10분 안 다시 열기는 한 번
    opens = sorted((datetime.fromisoformat(at[:19]) - timedelta(milliseconds=(ms or 0) if name == "screen_time" else 0), uid, target)
                   for uid, name, target, at, ms in rows)
    out = {"owner": Counter(), "family": Counter()}
    people: dict = {}
    last: dict = {}
    for t, uid, target in opens:
        k = (uid, target)
        if k in last and t - last[k] <= timedelta(minutes=10):
            last[k] = t
            continue
        last[k] = t
        menu = target.split("/", 1)[0]
        who = "owner" if uid in owners else "family"
        out[who][menu] += 1
        if who == "family":
            people.setdefault(menu, set()).add(uid)
    n_users = db.execute("select count(*) from users where status='active'").fetchone()[0]
    n_family_events = db.execute("select count(*), count(distinct user_id) from usage_events where at >= ? and user_id is not null "
                                 "and user_id not in (select id from users where is_owner)", (since,)).fetchone()
    print(f"활성 사용자 {n_users}명 · 가족 이벤트 {n_family_events[0]}줄(사람 {n_family_events[1]}명)")
    print(f"== 최근 {days}일 메뉴 방문(첫 마디 기준) · 집주인 · 가족(사람 수) ==")
    for menu in sorted(set(out["owner"]) | set(out["family"]), key=lambda m: -(out["owner"][m] + out["family"][m])):
        print(f"{menu}\t{out['owner'][menu]}\t{out['family'][menu]}\t({len(people.get(menu, ()))})")
    return 0


VISITS_PY = """
import sys
from datetime import date, timedelta
from moonlet_server.db import Database
from moonlet_server.usage_rollup import UsageRollup
from types import SimpleNamespace as N
db = Database("sqlite:///file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro&uri=true")
r = UsageRollup(N(releases_dir="/nonexistent/releases"), db)
want = sys.argv[3:]
for start in sys.argv[1:3]:
    v = r._period(date.fromisoformat(start), 7).visits()
    top = [k for k, _ in v.most_common(10)]
    print(start, "~", date.fromisoformat(start) + timedelta(days=6), "|", " · ".join(f"{k} {v[k]}" for k in (want or top)))
"""


def visits_compare(tree, start_a, start_b, *targets):
    """DV-1597: 7일 창 두 개(KST 시작일)의 화면 방문 수를 배포 클론 코드(지금 운영)와 <작업 트리> 코드(고친 것)로 센다(읽기 전용).
    화면을 주면 그 화면만, 안 주면 Top 10."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    rc = 0
    for label, root in (("운영(배포 클론)", APP), ("고친 것", os.path.abspath(tree))):
        r = subprocess.run([uv, "run", "--frozen", "--project", f"{root}/server", "python", "-c", VISITS_PY, start_a, start_b, *targets],
                           cwd=f"{root}/server", capture_output=True, text=True, timeout=300)
        print(f"== {label} ==")
        print(r.stdout.strip() or r.stderr.strip()[-800:])
        rc |= r.returncode
    return rc


SHAPE_PY = """
import sys
from datetime import date, timedelta
from moonlet_server.db import Database
from moonlet_server.usage_rollup import UsageRollup, shape_lines
from types import SimpleNamespace as N
db = Database("sqlite:///file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro&uri=true")
r = UsageRollup(N(releases_dir="/nonexistent/releases"), db)
end = date.fromisoformat(sys.argv[1])
start = end - timedelta(days=6)
if sys.argv[2:] == ["bounces"]:  # DV-4387: 오가기 전부(상위 3개만이 아니라) — 이번 주 · 지난주
    cur, prev = r._period(start, 7).bounces(), r._period(start - timedelta(days=7), 7).bounces()
    for k, v in cur.most_common():
        print(f"{v}\\t(지난주 {prev.get(k, 0)})\\t{k}")
    sys.exit(0)
print("\\n".join(shape_lines(r._period(start, 7), r._period(start - timedelta(days=7), 7), r._period(end - timedelta(days=27), 28))))
"""


def usage_shape(tree, end_day, *extra):
    """DV-1631: <작업 트리> 코드(shape_lines)로 운영 DB를 읽기 전용으로 열어 `## 쓰는 모양` 단락을 찍는다.
    뒤에 `bounces`를 주면 오가기 전부를 수와 함께(DV-4387)."""
    tree = os.path.abspath(tree)
    if not tree.startswith(os.path.abspath("work") + os.sep):
        print("작업 트리는 work/ 아래만")
        return 2
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{tree}/server", "python", "-c", SHAPE_PY, end_day, *extra[:1]],
                       cwd=f"{tree}/server", capture_output=True, text=True, timeout=300)
    print(r.stdout.strip() or r.stderr.strip()[-1500:])
    return r.returncode


def usage_latest(after, wait="900"):
    """DV-1631: 운영 `usage/latest.md`가 <after>(YYYY-MM-DDTHH:MM:SS, 이 맥 시각) 뒤에 다시 쓰일 때까지 기다렸다가(최대 wait초)
    `## 쓰는 모양` 단락을 찍는다. 0 찍음 · 1 시간 안에 안 쓰임 · 2 단락 없음."""
    import time as _t
    from datetime import datetime
    path = "/Users/stella/srv/moonlet/data/usage/latest.md"
    since = datetime.fromisoformat(after).timestamp()
    end = _t.time() + int(wait)
    while not (os.path.exists(path) and os.path.getmtime(path) > since):
        if _t.time() > end:
            print(f"{wait}초 안에 latest.md가 다시 쓰이지 않음")
            return 1
        _t.sleep(15)
    text = open(path, encoding="utf-8").read()
    print(f"latest.md 쓴 시각 {datetime.fromtimestamp(os.path.getmtime(path)):%Y-%m-%d %H:%M:%S}")
    print(text.splitlines()[0])
    if "## 쓰는 모양" not in text:
        print("## 쓰는 모양 단락 없음")
        return 2
    print("## 쓰는 모양" + text.split("## 쓰는 모양", 1)[1].split("\n\n", 1)[0])
    return 0


def screen_leaves(from_day, to_day, target):
    """DV-1597: <화면>의 원본 기록을 KST 날짜 구간으로(읽기 전용). 서버 screen·앱 screen_time 수(detail·플랫폼별)와,
    screen_time(떠날 때 1건)마다 떠난 뒤 무엇이 이어졌나: 같은 사람의 그 화면 start 동작(±5초) = 대화 시작 ·
    같은 기기의 다른 화면 열기(떠난 뒤 3초 안, 연 시각 = 떠난 시각 - 머문 ms) = 다른 화면으로(어느 화면) · 둘 다 없음 = 그냥 나가기(앱 내림·닫기)."""
    import sqlite3
    from collections import Counter
    from datetime import datetime, timedelta
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    k = "datetime(at,'+9 hours')"
    rng = (f"{from_day} 00:00", f"{to_day} 23:59:59")
    print("== 원본 줄 (종류 · detail · 플랫폼 · 수) ==")
    for r in db.execute(f"select name, detail, platform, count(*) from usage_events where target=? and name in ('screen','screen_time') "
                        f"and coalesce(status,0) < 400 and {k} between ? and ? group by 1,2,3 order by 1,2,3", (target, *rng)):
        print(*r)
    T = lambda s: datetime.fromisoformat(s[:19])  # noqa: E731
    leaves = db.execute(f"select at, user_id, device_id, ms from usage_events where name='screen_time' and target=? and {k} between ? and ? "
                        "order by at", (target, *rng)).fetchall()
    starts = [(T(a), u) for a, u in db.execute(f"select at, user_id from usage_events where name='action' and target=? and detail='start' "
                                                f"and {k} between ? and ?", (target, *rng))]
    opens = {}
    for a, d, t, ms in db.execute(f"select at, device_id, target, ms from usage_events where name='screen_time' and target != ? "
                                  f"and {k} between ? and ?", (target, rng[0], f"{to_day} 23:59:59")):
        opens.setdefault(d, []).append((T(a) - timedelta(milliseconds=ms or 0), t))
    kinds, nxt = Counter(), Counter()
    for a, u, d, ms in leaves:
        at = T(a)
        if any(u == su and abs((st - at).total_seconds()) <= 5 for st, su in starts):
            kinds["대화 시작"] += 1
            continue
        after = [t for o, t in opens.get(d, []) if timedelta(seconds=-1) <= o - at <= timedelta(seconds=3)]
        if after:
            kinds["다른 화면으로"] += 1
            nxt[after[0].split("/", 1)[0] if not after[0].startswith("admin.cc") else after[0]] += 1
        else:
            kinds["그냥 나가기"] += 1
    print(f"== {target} 떠난 기록 {len(leaves)}건 · start 동작 {len(starts)}회 ==")
    print(" · ".join(f"{a} {b}" for a, b in kinds.most_common()))
    print("다른 화면으로 — 간 곳:", " · ".join(f"{a} {b}" for a, b in nxt.most_common()))
    return 0


def stay_buckets(from_day, to_day, target):
    """DV-4684: <화면> screen_time(떠날 때 1건)의 머문 시간 구간별 수(1초 미만 경유·1~5초·5초 이상), 플랫폼·버전별,
    구간마다 같은 기기에서 떠난 뒤 3초 안에 연 다음 화면, 그리고 이용 요약 셈(전부 vs 1초 미만 뺀 것)의 5초 미만 비율(읽기 전용)."""
    import sqlite3
    from collections import Counter, defaultdict
    from datetime import datetime, timedelta
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    k = "datetime(at,'+9 hours')"
    rng = (f"{from_day} 00:00", f"{to_day} 23:59:59")
    T = lambda s: datetime.fromisoformat(s[:19])  # noqa: E731
    B = lambda ms: "a <1s" if ms < 1000 else ("b 1-5s" if ms < 5000 else "c >=5s")  # noqa: E731
    rows = db.execute(f"select at, device_id, ms, platform, app_version from usage_events where name='screen_time' and target=? "
                      f"and ms is not null and {k} between ? and ? order by at", (target, *rng)).fetchall()
    opens, lefts = defaultdict(list), defaultdict(list)
    for a, d, t, ms in db.execute(f"select at, device_id, target, ms from usage_events where name='screen_time' and target != ? "
                                  f"and {k} between ? and ?", (target, *rng)):
        opens[d].append((T(a) - timedelta(milliseconds=ms or 0), t))
        lefts[d].append((T(a), t))
    buckets, plat, nxt, prv, pair = Counter(), Counter(), defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    for a, d, ms, p, v in rows:
        b = B(ms)
        buckets[b] += 1
        plat[(p, v, b)] += 1
        at = T(a)
        opened = at - timedelta(milliseconds=ms)
        after = sorted((o, t) for o, t in opens.get(d, []) if timedelta(seconds=-1) <= o - at <= timedelta(seconds=3))
        before = sorted((x, t) for x, t in lefts.get(d, []) if timedelta(seconds=-3) <= x - opened <= timedelta(seconds=1))
        n_ = after[0][1] if after else "(없음 — 앱 닫기·내림·다른 기록 없음)"
        p_ = before[-1][1] if before else "(없음 — 앱 켜기·알림 등)"
        nxt[b][n_] += 1
        prv[b][p_] += 1
        pair[b][f"{p_} → {n_}"] += 1
    n = len(rows)
    print(f"== {target} screen_time {n}건 ==")
    for b in sorted(buckets):
        print(b, buckets[b], f"{buckets[b] * 100 // max(n, 1)}%")
    print("== 플랫폼 · 버전 · 구간 ==")
    for key, c in sorted(plat.items(), key=lambda kv: (str(kv[0][0]), kv[0][1] or 0, kv[0][2])):
        print(*key, c)
    print("== 구간별 다음 화면 ==")
    for b in sorted(nxt):
        print(b, " · ".join(f"{t} {c}" for t, c in nxt[b].most_common(6)))
    print("== 구간별 앞 화면 ==")
    for b in sorted(prv):
        print(b, " · ".join(f"{t} {c}" for t, c in prv[b].most_common(6)))
    print("== 구간별 앞 → 다음 ==")
    for b in sorted(pair):
        print(b, " · ".join(f"{t} {c}" for t, c in pair[b].most_common(8)))
    kept = n - buckets["a <1s"]
    print(f"== 이용 요약 셈: 지금(전부) 5초 미만 {(buckets['a <1s'] + buckets['b 1-5s']) * 100 // max(n, 1)}%(방문 {n}) · "
          f"1초 미만 뺀 것 5초 미만 {buckets['b 1-5s'] * 100 // max(kept, 1)}%(방문 {kept}) ==")
    # 안: 1초 미만 경유를 빼고 이은 기기별 차례에서, 자기 아래 화면(<화면>/…)에서 돌아왔거나 그리로 들어간 머묾은 목록 쓰임이라 뺀다
    seq = defaultdict(list)
    for a, d, t, ms in db.execute(f"select at, device_id, target, ms from usage_events where name='screen_time' and ms >= 1000 "
                                  f"and {k} between ? and ?", rng):
        seq[d].append((T(a) - timedelta(milliseconds=ms), T(a), t, ms))
    child = lambda s: s[2].startswith(target + "/")  # noqa: E731
    link = lambda x, y: abs(y[0] - x[1]) <= timedelta(seconds=3)  # noqa: E731
    tot = short = 0
    for v in seq.values():
        v.sort()
        for i, s in enumerate(v):
            if s[2] != target:
                continue
            if (i and link(v[i - 1], s) and child(v[i - 1])) or (i + 1 < len(v) and link(s, v[i + 1]) and child(v[i + 1])):
                continue
            tot += 1
            short += s[3] < 5000
    print(f"== 안(1초 미만·자기 아래 화면 오가기 뺌): 5초 미만 {short * 100 // max(tot, 1)}%(방문 {tot}) ==")
    return 0


def usage_week(from_day, to_day, req=None):
    """DV-947: 이용 요약 신호를 날짜별로 나눈다(moonlet.db 읽기 전용). 날짜는 KST."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    k, rng = "datetime(at,'+9 hours')", (f"{from_day} 00:00", f"{to_day} 23:59:59")
    print("== client_error (날짜 · 화면 · 종류 · 플랫폼 · 기기 앞 8자 · 버전 · 수) ==")
    for r in db.execute(f"select substr({k},1,10) d, target, detail, platform, substr(device_id,1,8), app_version, count(*) "
                        f"from usage_events where name='client_error' and {k} between ? and ? "
                        "group by d, target, detail, platform, device_id, app_version order by d, target", rng):
        print(*r)
    print("== 날짜별 서버가 받은 화면·동작 요청 (날짜 · 화면 · 수) — 오류 수를 쓰임새로 나눠 보기 ==")
    for r in db.execute(f"select substr({k},1,10) d, target, count(*) from usage_events where source='server' "
                        f"and name in ('screen','action') and target like 'admin.cc/session%' and {k} between ? and ? "
                        "group by d, target order by d", rng):
        print(*r)
    print("== 서버 5xx (행 전체) ==")
    cols = [r[1] for r in db.execute("PRAGMA table_info(usage_events)")]
    for r in db.execute(f"select *, {k} from usage_events where source='server' and status >= 500 and {k} between ? and ? "
                        "order by at", rng):
        print(dict(zip(cols + ["kst"], r)))
    if req:  # 요청은 'GET /api/cc/file', 동작은 'action admin.cc/session <동작>'으로 맞춘다
        m = "case name when 'request' then detail || ' ' || target else name || ' ' || target || ' ' || coalesce(detail,'') end"
        print(f"== {req} 날짜별 (수 · 5초 넘음 · 30초 넘음 · 최대 ms · 화면) ==")
        for r in db.execute(f"select substr({k},1,10) d, count(*), sum(ms >= 5000), sum(ms >= 30000), max(ms), "
                            "group_concat(distinct target) from usage_events where source='server' and name in ('request','action','screen') "
                            f"and {m} like ? and {k} between ? and ? group by d order by d", (req, *rng)):
            print(*r)
        print("== 그중 5초 넘는 요청 (KST · 상태 · ms · 기기 · 화면 · detail) ==")
        for r in db.execute(f"select {k}, status, ms, substr(device_id,1,8), target, detail from usage_events where source='server' "
                            f"and name in ('request','action','screen') and {m} like ? and ms >= 5000 and {k} between ? and ? order by at", (req, *rng)):
            print(*r)
    return 0


def _pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, round(p / 100 * len(xs) + 0.5) - 1))] if xs else None  # nearest-rank


def ms_pct(since, until, target="%", detail="%"):
    """DV-958: 이용 기록 ms의 수·p50·p95·최대를 (출처·종류·화면·detail·플랫폼)별로(moonlet.db 읽기 전용). 시각은 KST 'YYYY-MM-DD[ HH:MM]'."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    k = "datetime(at,'+9 hours')"
    until = until if len(until) > 10 else f"{until} 23:59:59"
    groups = {}
    for *g, ms in db.execute(f"select source, name, target, detail, platform, ms from usage_events where ms is not null "
                             f"and target like ? and coalesce(detail,'') like ? and {k} between ? and ?", (target, detail, since, until)):
        groups.setdefault(tuple(g), []).append(ms)
    print("출처 · 종류 · 화면 · detail · 플랫폼 | 수 · p50 · p95 · 최대 (ms)")
    for g, xs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print(*g, "|", len(xs), _pct(xs, 50), _pct(xs, 95), max(xs))
    return 0


def log_ms_pct(what, since="", detail=""):
    """DV-958: 서버 로그 `cc 시간 <what> a=1 b=2 …` 줄의 단계 합(ms) 수·p50·p95·최대와 줄마다 시각·합(읽기 전용).
    since(DV-1335): 'YYYY-MM-DD HH:MM' 이후 줄만. detail='detail'이면 줄마다 단계 원문도 찍고 단계별 p95를 더한다."""
    import re
    rows = []
    with open(os.path.expanduser("~/Library/Logs/moonlet-server.log"), errors="replace") as f:
        for line in f:
            m = re.search(rf"^(\S+ \S+).* cc 시간 {re.escape(what)}(?: r=\d+)? (.*)$", line)
            if m and m[1] >= since:
                rows.append((m[1], sum(int(v) for v in re.findall(r"=(\d+)", m[2])), m[2]))
    steps = {}
    for t, s, raw in rows:
        print(t, s, raw if detail else "")
        for k, v in re.findall(r"(\w+)=(\d+)", raw):
            steps.setdefault(k, []).append(int(v))
    if detail:
        for k, vs in steps.items():
            print(f"단계 {k}: 수 {len(vs)} · p50 {_pct(vs, 50)} · p95 {_pct(vs, 95)} · 최대 {max(vs)}")
    rows = [(t, s) for t, s, _ in rows]
    xs = [s for _, s in rows]
    print(f"== cc 시간 {what}: 수 {len(xs)} · p50 {_pct(xs, 50)} · p95 {_pct(xs, 95)} · 최대 {max(xs) if xs else None} (ms, 서버 안 단계 합)")
    return 0


def cc_time(n="3", first="repos", idle="0"):
    """DV-1079: 운영 엔진 /v1/repos·/v1/backends·/v1/sessions를 n번씩 재고, 레포마다 `git rev-parse --show-toplevel` 시간(읽기 전용).
    first: 맨 처음 부를 것(repos|backends|sessions — 처음 부르는 쪽이 느린지, 그 단계가 느린지 가르려고). idle: 재기 전 쉬는 초."""
    time.sleep(int(idle))
    print(run("sysctl", "vm.swapusage")[1], "|", run("sh", "-c", "vm_stat | grep -E 'Pages (free|compressed)|Swapouts|Swapins|Pageouts'")[1].replace("\n", " · "))
    print(run("sh", "-c", "ps -axo pid,rss,command | grep -E 'moonlet_server|ccengine' | grep -v grep | cut -c1-140")[1])
    print("## 메모리 큰 것 12개(rss KB)\n" + run("sh", "-c", "ps -axmo rss,comm | head -13 | cut -c1-120")[1])
    paths = ["/v1/repos", "/v1/backends", "/v1/sessions?status=open&limit=200"]
    paths.sort(key=lambda p: not p.startswith(f"/v1/{first}"))
    for path in paths:
        ms = []
        for _ in range(int(n)):
            t = time.monotonic()
            code, _ = _cc_req("GET", path, timeout=60)
            ms.append(f"{round((time.monotonic() - t) * 1000)}({code})")
        print(path, " ".join(ms))
    code, repos = _cc_req("GET", "/v1/repos", timeout=60)
    for r in repos if code == 200 else []:
        t = time.monotonic()
        run("git", "-C", r["path"], "rev-parse", "--show-toplevel")
        print(f"git r={r['id']} {round((time.monotonic() - t) * 1000)}ms {r['path']}")
    return 0


def push_ack(boundary, days="7"):
    """DV-1036: 푸시 도착을 경계(KST) 전후로 비교(moonlet.db·서버 로그 읽기 전용)."""
    import re
    import sqlite3
    from datetime import datetime, timedelta
    b = datetime.strptime(boundary, "%Y-%m-%d %H:%M") - timedelta(hours=9)  # DB는 UTC
    lo = b - timedelta(days=int(days))
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    t = lambda s: datetime.fromisoformat(s[:26])
    rows = db.execute("select m.id, m.kind, m.created_at, d.status, d.channel, d.updated_at, v.platform from deliveries d "
                      "join messages m on m.id = d.message_id join devices v on v.id = d.device_id where m.created_at >= ?",
                      (lo.isoformat(sep=" "),)).fetchall()
    created = {i: t(c) for i, c in db.execute("select id, created_at from messages")}
    groups = {}
    for _, kind, c, status, ch, u, plat in rows:
        side = "후" if t(c) >= b else "전"
        g = groups.setdefault((side, plat, kind, ch), [0, []])
        g[0] += 1
        if status == "acked":
            g[1].append((t(u) - t(c)).total_seconds())
    print(f"== 메시지 전달(deliveries), 경계 {boundary} KST, 전 {days}일 | 수 · ack 수(비율) · ack까지 초 p50 · p95 · 최대")
    for k in sorted(groups):
        n, xs = groups[k]
        print(*k, "|", n, f"{len(xs)}({len(xs) * 100 // n}%)", _pct(xs, 50), _pct(xs, 95), max(xs) if xs else None)
    lines = open(os.path.expanduser("~/Library/Logs/moonlet-server.log"), errors="replace").read().splitlines()
    segs, cur = [], []
    for l in lines:
        if "Started server process" in l and cur:
            segs.append(cur)
            cur = []
        cur.append(l)
    segs.append(cur)
    sides = []
    for s in segs:
        ts = [created[m] for l in s for m in re.findall(r"FCM 폴백 \S+ message=(\S+)", l) if m in created]
        ts += [datetime.strptime(l[:19], "%Y-%m-%d %H:%M:%S") - timedelta(hours=9) for l in s  # 최근 로그는 줄 앞에 KST 시각
               if re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", l)]
        sides.append(None if not ts else "창 밖" if max(ts) < lo else "후" if min(ts) >= b else "전" if max(ts) < b else "섞임")
    for i in range(len(sides)):  # 붙일 id가 없는 구간은 앞이 '후'면 후?, 앞이 '전'이고 뒤에 '전'·'섞임'이 있으면 전?
        if sides[i] is None:
            prev = next((x for x in reversed(sides[:i]) if x and not x.endswith("?")), None)
            nxt = next((x for x in sides[i + 1:] if x and not x.endswith("?")), None)
            if prev in ("후", "섞임"):
                sides[i] = "후?"
            elif prev == "전" and nxt in ("전", "섞임"):
                sides[i] = "전?"
            elif prev == "창 밖" and nxt in ("창 밖", "전"):
                sides[i] = "창 밖"
    kinds = [("메시지 폴백", r"FCM 폴백 .* → (\S+)$"), ("지우기", r"(?:알림 지우기|의견 요청 알림 지우기) .* → (\S+)$"),
             ("질문(tf 의견 요청)", r"tf 의견 요청 알림 (?!지우기).* → (\S+)$"), ("작업 완료(그리핀·미디어)", r"(?:그리핀 알림|미디어 작업 완료 알림) .* → (\S+)$"),
             ("FCM 오류", r"FCM 오류 \S+ → (\S+)"), ("FCM 네트워크 실패", r"FCM 요청 (실패)"), ("재시도 그만둠", r"FCM 재시도 (그만둠)"),
             ("보내기 전 검사 실패", r"FCM 보내기 전 (검사) 실패"), ("줄 가득 차 버림", r"푸시 줄이 (가득)")]
    out = {}
    for i, s in enumerate(segs):
        side = sides[i] or "모름"
        for l in s:
            for name, rx in kinds:
                m = re.search(rx, l)
                if m:
                    k = (side, name, m[1])
                    out[k] = out.get(k, 0) + 1
    print(f"== 서버 로그(재시작 구간 {len(segs)}개: " + ", ".join(f"{x} {sides.count(x)}" for x in ("전", "전?", "섞임", "후?", "후")) + ") | 수")
    for k in sorted(out):
        if k[0] != "창 밖":
            print(*k, "|", out[k])
    return 0


def usage_errors(day):
    """이용 기록 조사(DV-263·DV-301): 그날(KST) 앱 client_error의 시각과, 서버 재시작(배포 클론 reflog) 시각을 나란히 찍는다. DB는 읽기 전용."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    rng = (f"{day} 00:00", f"{day} 23:59:59")
    print(f"== {day} KST client_error (시각 · 플랫폼 v버전 · 화면 · 종류 · 기기 앞 8자) ==")
    for r in db.execute("select datetime(at,'+9 hours') t, platform, app_version, target, detail, substr(device_id,1,8) "
                        "from usage_events where name='client_error' and t between ? and ? order by at", rng):
        print(r[0], f"{r[1]} v{r[2]}", *r[3:])
    print("== 같은 날 서버 5xx·5초 넘는 요청 ==")
    for r in db.execute("select datetime(at,'+9 hours') t, detail, target, status, ms from usage_events "
                        "where source='server' and name='request' and t between ? and ? and (status >= 500 or ms >= 5000) "
                        "order by at", rng):
        print(*r)
    print("== 오류 난 분(分)마다 서버가 받은 요청 수(전체 · 오류 낸 기기) — 0이면 요청이 서버까지 못 왔다 ==")
    for (m,) in db.execute("select distinct substr(datetime(at,'+9 hours'),1,16) m from usage_events "
                           "where name='client_error' and datetime(at,'+9 hours') between ? and ? order by m", rng):
        n, mine = db.execute("select count(*), sum(device_id in (select device_id from usage_events where name='client_error' "
                             "and substr(datetime(at,'+9 hours'),1,16)=?)) from usage_events where source='server' "
                             "and substr(datetime(at,'+9 hours'),1,16)=?", (m, m)).fetchone()
        print(m, n, mine or 0)
    print("== 서버 재시작(배포 클론 pull 시각 = server-deploy가 곧바로 재시작) ==")
    _, out = run("git", "-C", APP, "reflog", "--date=iso-local", "--format=%gd %gs")
    print("\n".join(l for l in out.splitlines() if day in l) or "없음")
    return 0


def net_route(since=None, wait_seconds=None):
    """DV-519(LEADER-503): 앱 net_route 요약 — 기기별 probe LAN 성공 비율, 경로별 성공 왕복 ms 중앙값. since = KST 'YYYY-MM-DD[ HH:MM]'. DB는 읽기 전용.
    wait_seconds를 주면 그 시간(초) 동안 20초마다 다시 보다가 새 줄이 생기면 바로 멈춘다(DV-526)."""
    import sqlite3
    import statistics
    import time
    rows = []
    deadline = time.time() + float(wait_seconds) if wait_seconds else None
    while True:
        db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
        rows = db.execute("select substr(device_id,1,8), platform, app_version, target, detail, status, ms, datetime(at,'+9 hours') from usage_events "
                          "where name='net_route' and datetime(at,'+9 hours') >= ? order by at", (since or "0000",)).fetchall()
        db.close()
        if rows or not deadline or time.time() >= deadline:
            break
        time.sleep(20)
    print(f"net_route 줄 {len(rows)}개 (since {since or '처음'} KST)")
    devices = {}
    for dev, plat, ver, target, detail, status, ms, at in rows:
        d = devices.setdefault((dev, plat), {"ver": set(), "probe": {}, "ms": {}, "probe_by_ver": {}, "either": {}, "ver_range": {}})
        d["ver"].add(ver)
        rng = d["ver_range"].setdefault(ver, [at, at])
        rng[0], rng[1] = min(rng[0], at), max(rng[1], at)
        if detail == "probe":
            ok = d["probe"].setdefault(target, [0, 0])
            ok[0] += status == 200
            ok[1] += 1
            if target != "public":
                okv = d["probe_by_ver"].setdefault(ver, {}).setdefault(target, [0, 0])
                okv[0] += status == 200
                okv[1] += 1
                # 두 LAN 주소(lan·lan-a)는 같은 순간에 함께 확인되니(DV-599), 같은 ver·같은 초의 성공은 "LAN 성공" 한 번으로 묶는다
                key = (ver, at[:19])
                d["either"][key] = d["either"].get(key, False) or status == 200
        if ms is not None and status != 0:
            d["ms"].setdefault(f"{target}/{detail}", []).append(ms)
    for (dev, plat), d in devices.items():
        probes = " ".join(f"{t} {ok}/{n}({round(ok * 100 / n)}%)" for t, (ok, n) in sorted(d["probe"].items()) if t != "public") or "-"
        med = " ".join(f"{k} 중앙 {statistics.median(v):.0f}ms(n={len(v)})" for k, v in sorted(d["ms"].items()))
        either_ok = sum(d["either"].values())
        either_n = len(d["either"])
        either_pct = f"{either_ok}/{either_n}({round(either_ok * 100 / either_n) if either_n else 0}%)"
        print(f"{dev} {plat} v{sorted(d['ver'])} · LAN probe 성공(주소별) {probes} · LAN 성공(둘 중 하나) {either_pct} · {med or '왕복 기록 없음'}")
        for v in sorted(d["probe_by_ver"]):
            byver = " ".join(f"{t} {ok}/{n}({round(ok * 100 / n)}%)" for t, (ok, n) in sorted(d["probe_by_ver"][v].items()))
            e_ok = sum(ok for (vv, _), ok in d["either"].items() if vv == v)
            e_n = sum(1 for vv, _ in d["either"] if vv == v)
            lo, hi = d["ver_range"][v]
            print(f"    v{v}({lo[5:16]}~{hi[5:16]} KST): {byver} · 둘 중 하나 {e_ok}/{e_n}({round(e_ok * 100 / e_n) if e_n else 0}%)")
    return 0


def net_route_rows(since, platform=None):
    """DV-665: net_route 줄을 하나씩(KST 시각·기기 앞 8자·플랫폼·버전·target·detail·status·ms). 요약(net-route)이 감추는 순서를 볼 때. DB는 읽기 전용."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    for r in db.execute("select strftime('%m-%d %H:%M:%f', at, '+9 hours'), substr(device_id,1,8), platform, app_version, target, detail, status, ms "
                        "from usage_events where name='net_route' and datetime(at,'+9 hours') >= ? and (? is null or platform = ?) order by at",
                        (since, platform, platform)):
        print(*r)
    return 0


def requests_between(start, end):
    """DV-480: 두 시각(KST 'YYYY-MM-DD HH:MM:SS') 사이 서버가 받은 요청을 시각(밀리초)·기기 앞 8자·대상·상태·ms로. DB는 읽기 전용."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    for r in db.execute("select strftime('%H:%M:%f', at, '+9 hours'), substr(device_id,1,8), platform, detail, target, status, ms "
                        "from usage_events where source='server' and datetime(at,'+9 hours') between ? and ? order by at",
                        (start, end)):
        print(*r)
    return 0


def griffin_native(start, end):
    """DV-783(LEADER-724 1): 두 KST 시각 사이 그리핀 알파 대화 데이터 요청(usage detail 'native')을 기기별로 센다(읽기 전용).
    첫~마지막 요청 사이 분, 분당 수, 앞 요청과 0.2초 안에 겹친 수, 그 사이 보낸 동작(send·answer 등) 수, ms 중앙값.
    기기 안에서도 앱 버전(app_version)이 바뀌면 그 지점에서 나눠 센다(DV-793 — 배포 전후를 같은 구간에서도 가릴 수 있게)."""
    import sqlite3
    from datetime import datetime
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    rows = db.execute("select datetime(at,'+9 hours') || substr(strftime('%f', at), 3), substr(device_id,1,8), platform, app_version, detail, ms "
                      "from usage_events where source='server' and target='admin.cc/session' and datetime(at,'+9 hours') between ? and ? "
                      "order by at", (start, end)).fetchall()
    by = {}
    for at, dev, plat, ver, detail, ms in rows:
        by.setdefault((dev, plat, ver), []).append((datetime.strptime(at, "%Y-%m-%d %H:%M:%S.%f"), detail, ms))
    if not by:
        print("요청 없음")
    for (dev, plat, ver), rs in by.items():
        native = [r for r in rs if r[1] == "native"]
        ops = {}
        for r in rs:
            if r[1] not in ("native", None):
                ops[r[1]] = ops.get(r[1], 0) + 1
        if not native:
            continue
        span = (native[-1][0] - native[0][0]).total_seconds() / 60
        dup = sum(1 for a, b in zip(native, native[1:]) if (b[0] - a[0]).total_seconds() < 0.2)
        ms = sorted(r[2] or 0 for r in native)[len(native) // 2]
        print(f"{dev} {plat} v{ver}: native {len(native)}건 · {native[0][0]:%H:%M:%S}~{native[-1][0]:%H:%M:%S} {span:.1f}분 · "
              f"분당 {len(native) / span if span else 0:.1f} · 0.2초 안 겹침 {dup} · 동작 {ops} · ms 중앙값 {ms}")
    return 0


def action_rows(from_day, to_day, target, detail="%"):
    """DV-1691: 그 화면(target like)의 동작(action)·화면 요청(screen) 행을 시각순으로 — 실패(400 이상) 뒤 다시 했나 보기(읽기 전용). 날짜는 KST."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    k = "datetime(at,'+9 hours')"
    for r in db.execute(f"select {k}, source, name, user_id, platform, app_version, target, detail, status, ms from usage_events "
                        f"where target like ? and coalesce(detail,'') like ? "
                        f"and {k} between ? and ? order by at", (target, detail, from_day if len(from_day) > 10 else f"{from_day} 00:00",
                                                                 to_day if len(to_day) > 10 else f"{to_day} 23:59:59")):
        print(" · ".join("-" if v is None else str(v) for v in r))
    return 0


def claude_login_seen(since):
    """DV-6320: since(KST 'YYYY-MM-DD HH:MM') 뒤 앱이 Claude 다시 로그인을 했나 한 번 봄(waits용, 읽기만).
    코드 넣기(POST /api/claude/login/code)가 있거나, 로그인 시작(POST /api/claude/login)이 실패(400 이상)했으면 0.
    그 요청 줄과 서버 로그의 키체인 줄을 찍는다. 아니면 1."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    k = "datetime(at,'+9 hours')"
    rows = db.execute(f"select {k}, platform, app_version, target, detail, status, ms from usage_events "
                      f"where source='server' and name='request' and target like '/api/claude/login%' and {k} >= ? "
                      "order by at", (since,)).fetchall()
    for r in rows:
        print(" · ".join("-" if v is None else str(v) for v in r))
    hit = any(r[3] == "/api/claude/login/code" or (r[3] == "/api/claude/login" and r[4] == "POST" and (r[5] or 0) >= 400)
              for r in rows)
    if hit:
        lines = open(os.path.expanduser("~/Library/Logs/moonlet-server.log"), errors="replace").read().splitlines()
        for l in lines:
            if "키체인" in l or "claude_login" in l:
                print("로그:", l[:300])
    return 0 if hit else 1


def event_detail(day, device_prefix):
    """usage_events 한 행 전체(그날·그 기기 접두사의 client_error) — usage_errors보다 자세히 봐야 할 때(DV-366, 읽기 전용)."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    cols = [r[1] for r in db.execute("PRAGMA table_info(usage_events)")]
    print("columns:", cols)
    rng = (f"{day} 00:00", f"{day} 23:59:59")
    for r in db.execute(
        "select *, datetime(at,'+9 hours') from usage_events where name='client_error' and device_id like ? "
        "and datetime(at,'+9 hours') between ? and ? order by at", (f"{device_prefix}%", *rng)):
        print(dict(zip(cols + ["kst"], r)))
    return 0


def owner_log(*paths):
    """집주인 전용 화면이 운영 프로세스에서 실제로 불렸는지(DV-289·DV-303, 읽기 전용). 마지막 재시작 뒤의 요청을 이용 기록(usage_events)에서
    센다 — 접근 로그 줄은 10-29부터 꺼져 있었다(DV-1817). 재시작 시각 = 로그의 마지막 'Started server process' 다음 첫 시각.
    paths를 주면 그 target만, 안 주면 화면 열기(screen)·동작(action)·/api/claude/status. 같은 구간의 WARNING·ERROR 줄(최근 20)도 찍는다."""
    import sqlite3
    lines = open(os.path.expanduser("~/Library/Logs/moonlet-server.log"), errors="replace").read().splitlines()
    start = max((i for i, l in enumerate(lines) if "Started server process" in l), default=0)
    tail = lines[start:]
    since = next((l[:19] for l in tail if re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", l)), None)
    print(f"마지막 재시작 뒤 {len(tail)}줄(로그 {len(lines)}줄 중 {start + 1}줄부터) · 첫 시각 {since or '없음'}")
    if since:
        db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
        marks = ",".join("?" * len(paths))
        cond = f"target in ({marks})" if paths else "(name in ('screen','action') or target='/api/claude/status')"
        rows = db.execute(f"select name, target, status, count(*) from usage_events where source='server' and {cond} "
                          "and datetime(at,'+9 hours') >= ? group by 1,2,3 order by 4 desc", (*paths, since)).fetchall()
        print("\n".join(" · ".join(map(str, r)) for r in rows) or "요청 없음(이용 기록)")
    warn = [l for l in tail if LOG_WARN.match(l)]
    print(f"WARNING·ERROR {len(warn)}줄" + ("" if not warn else ":\n" + "\n".join(warn[-20:])))
    return 0


# 서버 로그의 경고·오류 줄. 11-06부터 moonlet 로거 줄 앞에는 시각이 붙는다(줄 앞 글자만 보면 놓친다, DV-1817)
LOG_WARN = re.compile(r"(?:\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\S* +)?(?:WARNING|ERROR)\b")


def vpn_nodes(secs=None):
    """DV-1817(LEADER-1087): VPN 노드 수·켬 여부·마지막 시각만(moonlet.db 읽기 전용). 이름·주소·열쇠·토큰은 읽지 않는다.
    secs를 주면 한 번이라도 붙은 노드가 생길 때까지 10분마다 본다(tf await용). 0 붙은 적 있음 · 1 없음(시간 끝)."""
    import sqlite3
    from datetime import timezone
    end = time.time() + (secs or 0)
    while True:
        db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
        rows = db.execute("select enabled, last_seen_at from vpn_nodes").fetchall()
        db.close()
        seen = sorted(s for _, s in rows if s)
        if secs is None or seen or time.time() > end:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            online = sum(1 for e, s in rows if e and s and (now - datetime.fromisoformat(s[:19])).total_seconds() < 60)
            print(time.strftime("%Y-%m-%d %H:%M:%S"), f"등록 {len(rows)} · 켜짐 {sum(1 for e, _ in rows if e)} · 붙은 적 있음 {len(seen)} · "
                  f"최근 60초 안 {online} · 마지막 시각(UTC) {seen[-1][:19] if seen else '없음'}", flush=True)
            return 0 if seen else 1
        time.sleep(max(1, min(600, end - time.time())))


def auth_codes(since):
    """DV-1817: KST 시각 뒤 서버 요청의 상태 코드별 수(이용 기록, 읽기 전용) — 로그인한 요청(user_id 있음)·없음을 나누고 401은 경로·플랫폼별로.
    접근 로그가 꺼져 있어도 남는다. user_id는 서명이 맞는 토큰이면 찍히므로 'user_id 있음 + 401'이 세션 거절이다."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    k = "datetime(at,'+9 hours')"
    print("user_id 있음 · 상태 · 수 · 사람 수 · 기기 수 · 처음 · 마지막(KST)")
    for r in db.execute(f"select user_id is not null u, status, count(*), count(distinct user_id), count(distinct device_id), min({k}), max({k}) "
                        f"from usage_events where source='server' and {k} >= ? group by 1,2 order by 1 desc,3 desc", (since,)):
        print(*r, sep=" · ")
    print("== 401 (user_id 있음 · 종류 · 대상 · detail · 플랫폼 · 버전 · 수 · 처음 · 마지막) ==")
    for r in db.execute(f"select user_id is not null, name, target, detail, platform, app_version, count(*), min({k}), max({k}) from usage_events "
                        f"where source='server' and status=401 and {k} >= ? group by 1,2,3,4,5,6 order by 7 desc", (since,)):
        print(*r, sep=" · ")
    return 0


def log_wait(secs, pattern):
    """DV-1756: 서버 로그에 정규식에 맞는 줄이 처음 생길 때까지 10분마다 본다(tf await용, 읽기만).
    생기면 맞는 줄(최근 10)을 찍는다. 0 생김 · 1 시간 끝."""
    import re
    rx, end = re.compile(pattern), time.time() + secs
    while True:
        hits = [l for l in open(os.path.expanduser("~/Library/Logs/moonlet-server.log"), errors="replace").read().splitlines()
                if rx.search(l)]
        if hits or time.time() > end:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), f"맞는 줄 {len(hits)}개" if hits else "시간 끝 — 맞는 줄 없음", flush=True)
            print("\n".join(hits[-10:]))
            return 0 if hits else 1
        time.sleep(max(1, min(600, end - time.time())))


def server_log_grep(pattern, after="25", log="server"):
    """DV-947: 서버(또는 log=ccengine 엔진) 로그 전체에서 정규식에 맞는 줄과 그 뒤 <after>줄(traceback 확인용, 읽기 전용). 재시작 줄 번호도 함께."""
    import re
    if log not in ("server", "ccengine"):
        print("로그는 server 또는 ccengine")
        return 2
    lines = open(os.path.expanduser(f"~/Library/Logs/moonlet-{log}.log"), errors="replace").read().splitlines()
    starts = [i for i, l in enumerate(lines) if "Started server process" in l]
    print(f"로그 {len(lines)}줄 · 재시작 {len(starts)}번(마지막 5: {starts[-5:]})")
    rx, n, shown = re.compile(pattern), int(after), -1
    for i, l in enumerate(lines):
        if i > shown and rx.search(l):
            print(f"--- 줄 {i}")
            print("\n".join(lines[i:i + n + 1]))
            shown = i + n
    return 0


def claude_log():
    """owner_log는 '마지막 재시작 뒤'로 자르지만, 그새 재시작이 여럿이면 그 전 구간을 놓친다(DV-366).
    재시작 경계 없이 로그 전체에서 "사용량" 포함 WARNING/ERROR 줄과 재시작 줄 번호를 찍는다(읽기 전용)."""
    lines = open(os.path.expanduser("~/Library/Logs/moonlet-server.log"), errors="replace").read().splitlines()
    starts = [i for i, l in enumerate(lines) if "Started server process" in l]
    print(f"로그 전체 {len(lines)}줄 · 'Started server process'(재시작) {len(starts)}번: 줄 {starts}")
    print("/api/claude/status 호출은 `action-rows <시작일> <끝일> /api/claude/status`(이용 기록)로 본다")
    warn = [l for l in lines if "사용량" in l and LOG_WARN.match(l)]
    print(f"'사용량' 포함 WARNING/ERROR {len(warn)}줄" + ("" if not warn else ":\n" + "\n".join(warn[-20:])))
    return 0


def ui_snapshot(tid, issue, label):
    """worktree work/wt/issue-<N>의 지금 코드로 scripts/ui-snapshot.sh → work/snap-<ID>/<label>/png (DV-316, 화면 전/후 비교)."""
    # issue 자리에 worktree 폴더 이름(예: dv-437 — issue 없는 build)을 줘도 된다
    # 빌드 자리 줄을 함께 쓴다(DV-678) — 20이면 같은 명령을 다시
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import dvops_build
    return dvops_build.snap(tid, issue if os.path.isdir(f"{WORK}/wt/{issue}") else f"issue-{issue}", label)


def snap_html(out, title, before, after, names):
    """화면 전/후 PNG를 한 장의 HTML(그림을 data URI로 품어 인터넷 없이 열림)로 나란히 — tf done --attach용(층 규칙 1절, DV-509).
    names: <before>/<after> 밑 PNG 이름. 한쪽에 없으면 그 칸은 "없음"."""
    import base64
    def cell(d, n):
        p = f"{d}/{n}"
        if not os.path.isfile(p):
            return "<td>없음</td>"
        return f'<td><img width="320" src="data:image/png;base64,{base64.b64encode(open(p, "rb").read()).decode()}"></td>'
    rows = "".join(f"<tr><td><b>{n}</b></td>{cell(before, n)}{cell(after, n)}</tr>" for n in names)
    with open(out, "w") as f:
        f.write(f'<!doctype html><meta charset="utf-8"><title>{title}</title>'
                '<style>body{font-family:sans-serif;margin:24px}td{vertical-align:top;padding:8px}img{border:1px solid #ccc;border-radius:6px}</style>'
                f'<h1>{title}</h1><p>왼쪽이 고치기 전, 오른쪽이 고친 뒤. JVM 화면 그리기(scripts/ui-snapshot.sh)로 만든 그림이라 실제 기기와 조금 다를 수 있다.</p>'
                f'<table><tr><th>화면</th><th>전</th><th>후</th></tr>{rows}</table>')
    print(f"{out} {os.path.getsize(out)}바이트")
    return 0


def snap_seq(out, title, png, names):
    """한 폴더의 PNG를 차례대로 한 줄씩 늘어놓은 HTML 한 장(인터넷 없이 열림) — 움직임(밀기·애니메이션)을 연속 그림으로 보일 때(DV-877).
    names: <이름>[=<설명>]. '#'로 시작하면 소제목. 넓은 그림(폭 > 1000px)은 넓게 놓는다."""
    import base64
    import struct
    parts = []
    for n in names:
        if n.startswith("#"):
            parts.append(f"<h2>{n[1:]}</h2>")
            continue
        name, _, cap = n.partition("=")
        p = f"{png}/{name}.png"
        if not os.path.isfile(p):
            print(f"없음 {p}")
            continue
        raw = open(p, "rb").read()
        wide = struct.unpack(">I", raw[16:20])[0] > 1000
        parts.append(f'<figure style="display:inline-block;vertical-align:top;margin:0 12px 18px 0;width:{560 if wide else 250}px">'
                     f'<img style="width:100%;border:1px solid #ccc" src="data:image/png;base64,{base64.b64encode(raw).decode()}">'
                     f'<figcaption style="font-size:13px">{cap or name}</figcaption></figure>')
    with open(out, "w") as f:
        f.write(f'<!doctype html><meta charset="utf-8"><title>{title}</title><style>body{{font-family:sans-serif;margin:24px}}</style>'
                f'<h1>{title}</h1><p>JVM 화면 그리기(시험)로 찍은 연속 그림이라 실제 기기와 조금 다를 수 있다.</p>{"".join(parts)}')
    print(f"{out} {os.path.getsize(out)}바이트")
    return 0


def snap_pairs(out, title, png, variants):
    """한 폴더 안의 <이름>.<변형>.png(SDUI)와 <이름>.native.<변형>.png(네이티브)를 짝지어
    나란히 놓은 HTML 한 장(인터넷 없이 열림)을 만든다. 같은 데이터로 두 그리는 법을 맞댈 때(DV-753).
    바이트 비교는 하지 않는다 — 시각 글·글자 다듬기 몇 픽셀로 늘 다르게 나와 판정에 쓸 수 없다. 눈으로 본다."""
    import base64
    def img(p):
        return f'<img width="320" src="data:image/png;base64,{base64.b64encode(open(p, "rb").read()).decode()}">'
    rows = []
    for v in variants:
        for n in sorted(glob.glob(f"{png}/*.native.{v}.png")):
            base = os.path.basename(n)[: -len(f".native.{v}.png")]
            s = f"{png}/{base}.{v}.png"
            if not os.path.isfile(s):
                print(f"짝 없음 {base}.{v}")
                continue
            rows.append(f"<tr><td><b>{base}</b><br>{v}</td><td>{img(s)}</td><td>{img(n)}</td></tr>")
    with open(out, "w") as f:
        f.write(f'<!doctype html><meta charset="utf-8"><title>{title}</title>'
                '<style>body{font-family:sans-serif;margin:24px}td{vertical-align:top;padding:8px}img{border:1px solid #ccc;border-radius:6px}</style>'
                f'<h1>{title}</h1><p>같은 시험 데이터를 왼쪽은 지금 화면(SDUI), 오른쪽은 새 네이티브 화면으로 그렸다. '
                f'맨 위 시각 줄은 그린 시각이라 다를 수 있다. JVM 화면 그리기(scripts/ui-snapshot.sh)라 실제 기기와 조금 다를 수 있다.</p>'
                f'<table><tr><th>화면</th><th>지금(SDUI)</th><th>새(네이티브)</th></tr>{"".join(rows)}</table>')
    print(f"짝 {len(rows)}개 → {out} {os.path.getsize(out)}바이트")
    return 0


def ui_sizes(since=""):
    """서버 로그의 'ui 화면 크기' 줄(AR-41 PR-1)을 route·렌더러 버전별로 모은다(읽기 전용): 수 · full·sent 중앙값·최대 · build_ms 최대.
    since('YYYY-MM-DD HH:MM')를 주면 그 뒤만. full = have 없이 줬을 크기, sent = 보낸 크기(압축 전 바이트). DV-615"""
    import statistics
    pat = re.compile(r"^(\S+ \S+) .*ui 화면 크기 route=(\S+) v=(\d+) full=(\d+) sent=(\d+) have=(\d+) same=(\d+) build_ms=(\d+)")
    groups = {}
    with open("/Users/stella/Library/Logs/moonlet-server.log", errors="replace") as f:
        for line in f:
            m = pat.match(line)
            if not m or (since and m.group(1)[:16] < since):
                continue
            g = groups.setdefault((m.group(2), int(m.group(3)), int(m.group(6)) > 0), [])
            g.append((int(m.group(4)), int(m.group(5)), int(m.group(8))))
    for (route, v, have), rows in sorted(groups.items()):
        full, sent, ms = zip(*rows)
        print(f"{route} v{v} {'have' if have else 'no-have'} n={len(rows)} full 중앙={int(statistics.median(full))} 최대={max(full)}"
              f" · sent 중앙={int(statistics.median(sent))} 최대={max(sent)} · build_ms 최대={max(ms)}")
    return 0


def cc_counts():
    """엔진 DB를 읽기 전용으로 열어 세션 수와 긴 세션 수를 센다(DV-615 — 200개 상한이 실제로 걸리는지)."""
    import sqlite3
    cc = sqlite3.connect("file:/Users/stella/srv/moonlet/data/cc/engine.db?mode=ro", uri=True)
    q = lambda sql: cc.execute(sql).fetchall()  # noqa: E731
    print("세션 상태별:", q("SELECT status, COUNT(*) FROM cc_sessions GROUP BY status"))
    print("보관(closed) backend별:", q("SELECT COALESCE(b.backend,'claude'), COUNT(*) FROM cc_sessions s "
                                     "LEFT JOIN cc_session_backends b ON b.session_id=s.id WHERE s.status='closed' GROUP BY 1"))
    for n in (200, 600):
        print(f"이벤트 {n}개 넘는 세션:",
              q(f"SELECT COUNT(*) FROM (SELECT session_id FROM cc_events GROUP BY session_id HAVING COUNT(*)>{n})")[0][0])
    print("이벤트 많은 세션 5:", q("SELECT session_id, COUNT(*) c FROM cc_events GROUP BY session_id ORDER BY c DESC LIMIT 5"))
    return 0


def device_versions(day, target_like="%"):
    """DV-1564: 그날(KST) 이용 기록을 기기·플랫폼·앱 버전(version_code)·대상별로 — 처음·마지막 시각과 수(읽기 전용)."""
    import sqlite3
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
    for r in db.execute("SELECT substr(device_id,1,8), platform, app_version, target, name, detail, "
                        "min(datetime(at,'+9 hours')), max(datetime(at,'+9 hours')), count(*) FROM usage_events "
                        "WHERE date(at,'+9 hours')=? AND app_version IS NOT NULL AND target LIKE ? "
                        "GROUP BY 1,2,3,4,5,6 ORDER BY 1,3,7", (day, target_like)):
        print(" · ".join(str(x) for x in r))
    return 0


def nova_sessions(like="%"):
    """DV-1564: 엔진 DB(읽기 전용)의 노바 대화 — 대상이 <like>인 세션마다 만든 시각(KST)·상태·턴 수·턴 상태·마지막 오류 이벤트."""
    import sqlite3
    cc = sqlite3.connect("file:/Users/stella/srv/moonlet/data/cc/engine.db?mode=ro", uri=True)
    rows = cc.execute("SELECT s.id, sc.target, datetime(s.created_at,'unixepoch','+9 hours'), s.status, "
                      "(SELECT COUNT(*) FROM cc_turns t WHERE t.session_id=s.id), "
                      "(SELECT group_concat(t.status) FROM cc_turns t WHERE t.session_id=s.id) "
                      "FROM cc_sessions s JOIN cc_session_scopes sc ON sc.session_id=s.id "
                      "WHERE sc.scope='nova' AND sc.target LIKE ? ORDER BY s.id", (like,)).fetchall()
    for r in rows:
        err = cc.execute("SELECT data FROM cc_events WHERE session_id=? AND kind IN ('error','turn_end') "
                         "AND data LIKE '%error%' ORDER BY seq DESC LIMIT 1", (r[0],)).fetchone()
        print(" · ".join(str(x) for x in r), "· 오류", (err[0][:200] if err else "없음"))
    print(f"{len(rows)}개")
    return 0


def griffin_usage(from_day, to_day):
    """그리핀(admin.cc) 사용 모양 — 원본 이벤트로(DV-537, LEADER-560). 두 DB 다 읽기 전용.
    - 엔진 DB(cc_sessions·cc_turns·cc_asks): 세션당 send(턴) 수 분포, send→answer(권한 카드 답할 때까지) 시간 p50·p95, 안 답한 것.
    - moonlet.db(usage_events): admin.cc/new 방문→시작 시간·이탈, upload 두 종류, 짧은 간격 재시도."""
    import sqlite3
    import statistics
    from collections import Counter
    from datetime import timezone, timedelta
    rng = (f"{from_day} 00:00", f"{to_day} 23:59:59")
    cc = sqlite3.connect("file:/Users/stella/srv/moonlet/data/cc/engine.db?mode=ro", uri=True)
    db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)

    print(f"== {from_day} ~ {to_day} KST 그리핀 턴(= send) ==")
    turns = cc.execute(
        "select id, session_id, started_at, ended_at, status, duration_ms, abandoned from cc_turns "
        "where datetime(started_at,'unixepoch','+9 hours') between ? and ? order by started_at", rng).fetchall()
    by_session = {}
    for t in turns:
        by_session.setdefault(t[1], []).append(t)
    counts = sorted(len(v) for v in by_session.values())
    print(f"턴(=send) {len(turns)}개 · 세션 {len(by_session)}개")
    if counts:
        print(f"세션당 send 분포: {counts} (중앙값 {statistics.median(counts)})")
    durs = sorted(t[5] for t in turns if t[5] is not None)  # 보낸 뒤 답이 끝날 때까지(DV-4388)
    if durs:
        print(f"턴 시간 ms(duration_ms 있는 {len(durs)}개): p50={statistics.median(durs):.0f} "
              f"p90={durs[min(len(durs) - 1, int(len(durs) * 0.9))]:.0f} 최대={durs[-1]:.0f} "
              f"· 상태별 {dict(Counter(t[4] for t in turns))} · abandoned {sum(1 for t in turns if t[6])}")

    print("== 권한 카드(ask) — send 뒤 사용자가 답할 때까지 ==")
    asks = cc.execute(
        "select a.id, a.session_id, a.turn_id, a.kind, a.status, a.created_at, a.answered_at, t.started_at "
        "from cc_asks a left join cc_turns t on t.id = a.turn_id "
        "where datetime(a.created_at,'unixepoch','+9 hours') between ? and ? order by a.created_at", rng).fetchall()
    total_wait, think_wait = [], []
    for aid, sid, tid, kind, status, created_at, answered_at, turn_started in asks:
        if status == "answered" and turn_started:
            total_wait.append((answered_at - turn_started) * 1000)
            think_wait.append((answered_at - created_at) * 1000)

    def p(vals):
        vals = sorted(vals)
        return statistics.median(vals), vals[min(len(vals) - 1, int(len(vals) * 0.95))]

    if total_wait:
        p50, p95 = p(total_wait)
        tp50, tp95 = p(think_wait)
        print(f"ask {len(asks)}개(답함 {len(total_wait)}) · send→카드뜸+답할때까지 ms p50={p50:.0f} p95={p95:.0f}"
              f" (그중 카드뜬 뒤 답하는 데 걸린 시간만 p50={tp50:.0f} p95={tp95:.0f})")
    kind_n = Counter(a[3] for a in asks)
    print(f"종류별: {dict(kind_n)}")
    not_answered = [a for a in asks if a[4] != "answered"]
    for aid, sid, tid, kind, status, created_at, answered_at, turn_started in not_answered:
        kst = datetime.fromtimestamp(created_at, timezone(timedelta(hours=9)))
        print(f"답 안 됨: ask {aid} 세션 {sid} 턴 {tid} 종류 {kind} 상태 {status} 뜬 시각 {kst:%Y-%m-%d %H:%M:%S} KST")

    print("== admin.cc/new 방문 → start, 이탈 (서버 screen 줄만 — 새 앱은 앱 기록이 대부분이라 방문 수는 visits-compare·screen-leaves로, DV-1597) ==")
    raw_screen = db.execute(
        "select datetime(at,'+9 hours'), device_id from usage_events where source='server' and name='screen' "
        "and target='admin.cc/new' and (status is null or status < 400) and coalesce(detail,'native')='native' "  # state·git은 재료 받기(DV-1597)
        "and datetime(at,'+9 hours') between ? and ? order by at", rng).fetchall()
    visits = []  # 같은 기기가 10분 안에 다시 연 것(배경 갱신)은 한 방문 — usage_rollup.py REVISIT_MINUTES
    last_seen = {}
    for at, dev in raw_screen:
        prev = last_seen.get(dev)
        if prev is None or (datetime.fromisoformat(at) - datetime.fromisoformat(prev)).total_seconds() > 600:
            visits.append((at, dev))
        last_seen[dev] = at
    print(f"(원본 screen 줄 {len(raw_screen)} → 10분 재방문 합쳐 방문 {len(visits)})")
    starts = db.execute(
        "select datetime(at,'+9 hours'), device_id from usage_events where source='server' and name='action' "
        "and target='admin.cc/new' and detail='start' and datetime(at,'+9 hours') between ? and ? order by at", rng).fetchall()
    print(f"방문 {len(visits)} · 시작 {len(starts)}")
    si = 0
    gaps = []
    left_without_start = 0
    for vt, vdev in visits:
        while si < len(starts) and starts[si][0] < vt:
            si += 1
        matched = si < len(starts) and starts[si][1] == vdev
        if matched:
            dt = (datetime.fromisoformat(starts[si][0]) - datetime.fromisoformat(vt)).total_seconds()
            if 0 <= dt <= 600:
                gaps.append(dt)
                continue
        left_without_start += 1
    if gaps:
        print(f"방문→시작 걸린 시간(초): {sorted(round(g, 1) for g in gaps)}")
    print(f"방문했지만 600초 안에 시작 못 찾음(이탈 추정): {left_without_start}/{len(visits)}")

    print("== upload 두 종류 ==")
    for target in ("admin.cc/session", "admin.cc/new"):
        rows = db.execute(
            "select datetime(at,'+9 hours'), status, ms from usage_events where source='server' and name='action' "
            "and target=? and detail='upload' and datetime(at,'+9 hours') between ? and ? order by at",
            (target, *rng)).fetchall()
        fails = [r for r in rows if r[1] and r[1] >= 400]
        print(f"{target} upload {len(rows)}회, 실패(status>=400) {len(fails)}회" + (f" {fails}" if fails else ""))

    print("== 같은 동작 짧은 간격(<=3초) 재시도 — 화면 배경 갱신(detail 없음) 빼고 ==")
    acts = db.execute(
        "select datetime(at,'+9 hours'), device_id, target, detail from usage_events where source='server' "
        "and name='action' and target like 'admin.cc%' and detail is not null "
        "and datetime(at,'+9 hours') between ? and ? order by device_id, target, detail, at", rng).fetchall()
    prev = None
    repeats = 0
    for row in acts:
        at, dev, target, detail = row
        if prev and prev[1:] == (dev, target, detail):
            dt = (datetime.fromisoformat(at) - datetime.fromisoformat(prev[0])).total_seconds()
            if dt <= 3:
                repeats += 1
                print(f"재시도 의심: {target} {detail} {prev[0]} → {at} ({dt:.1f}초)")
        prev = row
    print(f"짧은 간격 재시도 의심 {repeats}건")
    return 0


def pytest_in(tree, args):
    """DV-1031: `cd` 없이 내 홈의 작업 트리 server/에서 uv run pytest(출력은 그대로 흘림, 종료 코드도 pytest 것)."""
    tree = os.path.realpath(tree if os.path.isabs(tree) else os.path.join(HOME, tree))
    if not tree.startswith(WORK + "/"):
        print(f"작업 트리는 {WORK} 아래만: {tree}")
        return 2
    server = os.path.join(tree, "server")
    if not os.path.isdir(server):
        print(f"server/ 없음: {server}")
        return 2
    return subprocess.run(["uv", "run", "pytest", *args], cwd=server).returncode


def wt_py(tree, script, args):
    """DV-14312: 작업 트리 서버 패키지(moonlet_server)를 불러 쓰는 일회성 확인 — <트리>/server에서 `uv run python <홈 tools/스크립트>`.
    스크립트는 홈 tools/*.py만. 인자 중 홈 기준 상대 경로로 있는 것은 절대 경로로 바꾼다(cwd가 server/라서)."""
    tree = os.path.realpath(tree if os.path.isabs(tree) else os.path.join(HOME, tree))
    server = os.path.join(tree, "server")
    if not tree.startswith(WORK + "/") or not os.path.isdir(server):
        print(f"작업 트리는 {WORK} 아래 server/가 있는 곳만: {tree}")
        return 2
    path = os.path.realpath(script if os.path.isabs(script) else os.path.join(HOME, script))
    if not (path.startswith(os.path.join(HOME, "tools") + "/") and path.endswith(".py") and os.path.isfile(path)):
        print(f"스크립트는 홈 tools/ 아래 .py만: {script}")
        return 2
    rest = [os.path.join(HOME, x) if not os.path.isabs(x) and os.path.exists(os.path.join(HOME, x)) else x for x in args]
    # 스크립트 폴더(tools/)가 sys.path 첫 자리라 server/를 PYTHONPATH로 더한다(moonlet_server를 찾게)
    env = {**os.environ, "PYTHONPATH": server + (os.pathsep + os.environ["PYTHONPATH"] if os.environ.get("PYTHONPATH") else "")}
    return subprocess.run(["uv", "run", "python", path, *rest], cwd=server, env=env).returncode


def release_signing_in(tree, args):
    """DV-1735(issue #826): <트리> server/에서 `python -m moonlet_server.release_signing keygen|pubkey|check`.
    비밀 키는 저장소에만 들어가고 찍히는 것은 공개 키뿐(release_signing이 그렇게 만듦)."""
    if not args or args[0] not in ("keygen", "pubkey", "check"):
        print("release-signing <트리> keygen|pubkey|check [DesktopUpdater.kt]")
        return 2
    tree = os.path.realpath(tree if os.path.isabs(tree) else os.path.join(HOME, tree))
    server = os.path.join(tree, "server")
    if not tree.startswith(WORK + "/") or not os.path.isdir(server):
        print(f"작업 트리는 {WORK} 아래 server/가 있는 곳만: {tree}")
        return 2
    rest = [os.path.realpath(x if os.path.isabs(x) else os.path.join(HOME, x)) for x in args[1:]]
    return subprocess.run(["uv", "run", "python", "-m", "moonlet_server.release_signing", args[0], *rest], cwd=server).returncode


SENTRY_TEST_PY = """
import sys
from moonlet_server.config import Settings
from moonlet_server.crash_report import init_sentry
import sentry_sdk
assert init_sentry(Settings(_env_file=None))
label = sys.argv[1] if len(sys.argv) > 1 else "DV-1157"
try:
    raise RuntimeError(f"moonlet tf 시험 에러 ({label}, 작업본에서 보냄)")
except RuntimeError as e:
    with sentry_sdk.new_scope() as scope:
        if label != "DV-1157":  # 새 이름표면 새 Sentry 이슈로(같은 스택이라도 묶이지 않게)
            scope.fingerprint = ["moonlet-tf-test", label]
        eid = sentry_sdk.capture_exception(e)
sentry_sdk.flush(10)
print(eid)
"""


def sentry_test(tree, project, dsn_name, env="dev", label="DV-1157"):
    """DV-1157: 작업 트리 server/의 crash_report로 시험 에러를 보내고, Sentry API로 도착을 확인한다.
    DSN·토큰은 secret 금고에서 받아 자식 env로만 넘긴다(출력하지 않음). 이벤트 ID와 도착 여부만 찍는다."""
    import urllib.error
    import urllib.request
    tree = os.path.realpath(tree if os.path.isabs(tree) else os.path.join(HOME, tree))
    if not tree.startswith(WORK + "/"):
        print(f"작업 트리는 {WORK} 아래만: {tree}")
        return 2
    sec = os.path.expanduser("~/.local/bin/secret")
    dsn = subprocess.run([sec, "get", dsn_name], capture_output=True, text=True).stdout.strip()
    token = subprocess.run([sec, "get", "SENTRY_AUTH_TOKEN"], capture_output=True, text=True).stdout.strip()
    if not dsn or not token:
        print(f"금고에 {dsn_name} 또는 SENTRY_AUTH_TOKEN 없음")
        return 2
    child = {k: v for k, v in os.environ.items() if not k.startswith(("MOONLET_", "SENTRY_"))}
    child.update(MOONLET_SENTRY_DSN=dsn, MOONLET_SENTRY_ENVIRONMENT=env)
    r = subprocess.run(["uv", "run", "python", "-c", SENTRY_TEST_PY, label], cwd=os.path.join(tree, "server"),
                       env=child, capture_output=True, text=True)
    eid = (r.stdout.strip().splitlines() or [""])[-1]
    if r.returncode or len(eid) != 32:
        print(f"보내기 실패(exit {r.returncode}): {r.stderr[-800:]}")
        return 1
    print(f"보냄: event_id={eid} environment={env}")
    url = f"https://us.sentry.io/api/0/projects/stellaforge/{project}/events/{eid}/"
    for _ in range(18):
        time.sleep(5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"}), timeout=15) as resp:
                ev = json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            print(f"조회 실패: HTTP {e.code}")
            return 1
        tags = {t["key"]: t["value"] for t in ev.get("tags", [])}
        print(f"도착: project={project} environment={tags.get('environment')} release={tags.get('release')} "
              f"title={ev.get('title')!r} user={ev.get('user')}")
        return 0
    print("90초 안에 도착 확인 못 함")
    return 1


def sentry_events(project, limit="5"):
    """DV-1158: 그 Sentry 프로젝트의 최근 이벤트(ID·시각·environment·release·제목, 읽기 전용). 앱처럼 SDK가 따로 보낸 시험 에러의 도착 확인용.
    토큰은 secret 금고에서 받아 요청 머리에만 쓴다(출력하지 않음)."""
    import urllib.error
    import urllib.request
    token = subprocess.run([os.path.expanduser("~/.local/bin/secret"), "get", "SENTRY_AUTH_TOKEN"],
                           capture_output=True, text=True).stdout.strip()
    if not token:
        print("금고에 SENTRY_AUTH_TOKEN 없음")
        return 2
    url = f"https://us.sentry.io/api/0/projects/stellaforge/{project}/events/"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"}), timeout=20) as resp:
            events = json.load(resp)
    except urllib.error.HTTPError as e:
        print(f"조회 실패: HTTP {e.code}")
        return 1
    for ev in events[:int(limit)]:
        tags = {t["key"]: t["value"] for t in ev.get("tags", [])}
        print(f"{ev.get('eventID')}\t{ev.get('dateCreated')}\tenv={tags.get('environment')}\trelease={tags.get('release')}"
              f"\tos={tags.get('os.name') or tags.get('os')}\tissue={ev.get('groupID')}\t{ev.get('title')}")
    if not events:
        print("이벤트 없음")
    return 0


def _sentry_get(token, path):
    """Sentry API GET → (HTTP 코드, JSON 또는 None). 토큰은 머리에만."""
    import urllib.error
    import urllib.request
    req = urllib.request.Request("https://us.sentry.io/api/0/" + path, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as e:
        return e.code, None


def sentry_check():
    """DV-1165: SentryWatcher 설치 때 확인 — 토큰 범위(org:read)·조직 생성일·청구 주기·stats_v2 접근·
    프로젝트별 최근 이슈의 substatus·최신 이벤트의 contexts.app.app_start_time 유무. 값(토큰·사용자 정보)은 안 찍는다."""
    token = subprocess.run([os.path.expanduser("~/.local/bin/secret"), "get", "SENTRY_AUTH_TOKEN"],
                           capture_output=True, text=True).stdout.strip()
    if not token:
        print("금고에 SENTRY_AUTH_TOKEN 없음")
        return 2
    code, me = _sentry_get(token, "")
    print(f"범위(GET /api/0/ {code}): {sorted(((me or {}).get('auth') or {}).get('scopes') or [])}")
    code, org = _sentry_get(token, "organizations/stellaforge/")
    print(f"조직(HTTP {code}): dateCreated={(org or {}).get('dateCreated')} features에 billing 단서 없음은 무시")
    for path in ("customers/stellaforge/", "subscriptions/stellaforge/"):
        code, cus = _sentry_get(token, path)
        keep = {k: v for k, v in (cus or {}).items() if any(w in k.lower() for w in ("period", "plan", "contract", "renew", "billing"))
                and not isinstance(v, (dict, list))}
        print(f"{path}(HTTP {code}): {keep}")
    code, st = _sentry_get(token, "organizations/stellaforge/stats_v2/?field=sum(quantity)&category=error&outcome=accepted&interval=1d&statsPeriod=30d")
    tot = sum(sum(g.get("series", {}).get("sum(quantity)", [])) for g in (st or {}).get("groups", []))
    print(f"stats_v2(HTTP {code}): 최근 30일 accepted error 합 {tot}")
    for p in ("moonlet-android", "moonlet-desktop", "moonlet-ios", "moonlet-server"):
        code, issues = _sentry_get(token, f"projects/stellaforge/{p}/issues/?statsPeriod=14d&query=&limit=3")
        for i in (issues or [])[:3]:
            c2, ev = _sentry_get(token, f"organizations/stellaforge/issues/{i['id']}/events/latest/")
            app = ((ev or {}).get("contexts") or {}).get("app") or {}
            tags = {t["key"]: t["value"] for t in (ev or {}).get("tags", [])}
            print(f"{p}\tissue {i['id']}\tstatus={i.get('status')}\tsubstatus={i.get('substatus', '(키 없음)')}\t"
                  f"isUnhandled={i.get('isUnhandled')}\tenv={tags.get('environment')}\tapp_start_time={'있음' if app.get('app_start_time') else '없음'}"
                  f"\tlevel={tags.get('level')}\thandled={tags.get('handled')}")
        if not issues:
            print(f"{p}\t(HTTP {code}) 이슈 없음")
    return 0


def sentry_lap(env="dev", flag=None):
    """DV-1171: SentryWatcher 시험 한 바퀴 — 팩 복사본(builds/DV-1165/SentryWatcher)을 tf 설치본 python으로 `--environment <env>`.
    상태 파일은 팩 폴더(내 홈)에 남는다 — 설치된 모듈 홈은 건드리지 않는다. TF_API가 있으면 요약이 /Leader로 간다.
    `--no-send`(DV-1255): TF_API를 빼고 돌려 /Leader에 안 보내고 `would_send`만 찍는다."""
    if env == "production":
        print("production은 시험 한 바퀴가 아니다 — 모듈 타이머가 돈다")
        return 2
    py = os.path.expanduser("~/workspace/moonlet/.venv/bin/python")
    script = os.path.join(HOME, "builds", "DV-1165", "SentryWatcher", "sentry_watcher.py")
    env_vars = dict(os.environ)
    if flag == "--no-send":
        env_vars.pop("TF_API", None)
    print(f"TF_API {'있음' if env_vars.get('TF_API') else '없음(report 안 보냄)'}")
    return subprocess.run([py, script, "--environment", env], env=env_vars, timeout=600).returncode


SENTRY_DAILY_CHECK = r'''
import datetime, importlib.util, io, json, sys, tempfile, contextlib
spec = importlib.util.spec_from_file_location("sw", sys.argv[1])
sw = importlib.util.module_from_spec(spec); spec.loader.exec_module(sw)
tmp = tempfile.mkdtemp(); sw.HERE = tmp
at = (sw.now() - datetime.timedelta(hours=1)).isoformat()
zero = {"at": at, "made": [], "reopened": [], "items": [], "new": 0, "regressed": 0, "surge": 0}
cases = [
    ("모두 0", {}, {}, False),
    ("만든 issue 1", {"made": [999], "items": [{"issue": 999, "kind": "new", "project": "moonlet-server", "sentry": "x"}], "new": 1}, {}, True),
    ("대기 1", {}, {"pending": 1}, True),
    ("한도 모름", {}, {"pct": None}, True),
    ("한도 85%", {}, {"pct": 85.0}, True),
    ("급증 1(issue 없음)", {"surge": 1}, {}, True),
    ("회귀 1(issue 없음)", {"regressed": 1}, {}, True),
    ("급함 1", {}, {"urgent": ["x"]}, True),
]
bad = 0
for name, logx, infox, want in cases:
    sw.save_state("dev", {"log": [{**zero, **logx}]})
    info = {"env": "dev", "pending": 0, "pct": 12.3, "period_start": "2026-11-18", "urgent": [], **infox}
    sw.watch = lambda c, env="production", info=info: ("새 0 · … (가짜 watch)", info)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = sw.daily(None, "dev")
    sent = "would_send" in buf.getvalue()
    ok = sent == want
    bad += not ok
    print(f"{'OK ' if ok else 'BAD'} {name}: would_send={'찍힘' if sent else '없음'} (기대 {'찍힘' if want else '없음'}) · 결과 줄 끝: {res[-30:]}")
sys.exit(1 if bad else 0)
'''


def sentry_daily_check():
    """DV-1255: 팩 sentry_watcher.py의 daily()를 가짜 watch·임시 상태 파일로 돌려, 0건이면 안 보내고 아니면 보내는지 본다
    (네트워크·Sentry·gh·운영 state.json 안 씀, c=None이라 /Leader에 안 감). 0 모두 맞음 · 1 틀린 경우 있음."""
    py = os.path.expanduser("~/workspace/moonlet/.venv/bin/python")
    script = os.path.join(HOME, "builds", "DV-1165", "SentryWatcher", "sentry_watcher.py")
    return subprocess.run([py, "-c", SENTRY_DAILY_CHECK, script], timeout=120).returncode


def src_wait(secs, root, needle):
    """DV-1466: root 아래 파일(.venv·.git·node_modules 제외)에 needle이 생길 때까지 10분마다 본다. 0 생김 · 1 시간 끝."""
    skip = {".venv", ".git", "node_modules", "__pycache__"}
    root, raw, end = os.path.expanduser(root), needle.encode(), time.time() + secs
    while True:
        hits = []
        for d, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if x not in skip]
            for fn in files:
                p = os.path.join(d, fn)
                try:
                    if os.path.getsize(p) < 5_000_000 and raw in open(p, "rb").read():
                        hits.append(os.path.relpath(p, root))
                except OSError:
                    pass
        if hits or time.time() > end:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), f"생김 {hits[:20]}" if hits else f"시간 끝 — {root}에 '{needle}' 없음", flush=True)
            return 0 if hits else 1
        time.sleep(max(1, min(600, end - time.time())))  # 끝 시각을 넘겨 자지 않는다(await 제한에 끊긴 일, DV-1466)


def release_wait(plat, base, secs):
    """DV-1550: releases/<plat>/latest.json의 version_code가 base보다 오를 때까지 10분마다 본다(읽기만). 0 오름 · 1 시간 끝."""
    end = time.time() + secs
    while True:
        with open(f"{RELEASES}/{plat}/latest.json") as f:
            j = json.load(f)
        vc = int(j.get("version_code", 0))
        if vc > base or time.time() > end:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), f"{plat} version_code {vc} ({j.get('version_name')})",
                  "오름" if vc > base else f"시간 끝 — {base}에서 안 오름", flush=True)
            return 0 if vc > base else 1
        time.sleep(max(1, min(600, end - time.time())))


NEWS_UI = "client/shared/ui/src/commonMain/kotlin/com/stellaforge/moonlet/ui/news/"


def nova_sheet_wait(secs, since):
    """DV-1566: 노바 시트 확인 조건이 생길 때까지 10분마다 본다(읽기만). since는 KST 'YYYY-MM-DD HH:MM'.
    조건 ① 이용 기록 client_error — news/article는 모든 종류, admin.cc/session은 network 말고(그리핀 대화가 거의 매일
    network를 내서 그것까지 세면 바로 깬다, DV-1566 실측) ② since 뒤에 만든 Moonlet PR이 브리핑 화면 코드(NEWS_UI)를 바꿈.
    0 조건 생김(무엇인지 출력) · 1 시간 끝."""
    import sqlite3
    from datetime import timedelta
    since_utc = (datetime.strptime(since, "%Y-%m-%d %H:%M") - timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end = time.time() + secs
    while True:
        hits = []
        db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
        for r in db.execute("select datetime(at,'+9 hours'), target, detail, platform, app_version from usage_events "
                            "where name='client_error' and datetime(at,'+9 hours') >= ? and (target like 'news/article%' "
                            "or (target like 'admin.cc/session%' and coalesce(detail,'') != 'network')) order by at", (since,)):
            hits.append("client_error " + " ".join(map(str, r)))
        db.close()
        code, out = run("gh", "pr", "list", "-R", "vulpeszerda/moonlet", "--state", "all", "--limit", "30",
                        "--search", f"created:>={since_utc[:10]}", "--json", "number,title,createdAt,files")
        if code == 0:
            for pr in json.loads(out or "[]"):
                if pr["createdAt"] >= since_utc and any(f["path"].startswith(NEWS_UI) for f in pr.get("files") or []):
                    hits.append(f"PR #{pr['number']} {pr['title']}")
        else:
            print(time.strftime("%H:%M:%S"), "gh 실패(다음에 다시):", out[:200], flush=True)
        if hits or time.time() > end:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), "조건 생김:" if hits else "시간 끝 — 조건 안 생김", flush=True)
            for h in hits[:20]:
                print(" ", h)
            return 0 if hits else 1
        time.sleep(max(1, min(600, end - time.time())))


def calc_wait(secs):
    """DV-1677: 부동산 계산기 '계산하기'(usage action calc/form·calc)가 생길 때까지 10분마다 본다(읽기만).
    생기면 그 동작들과 뒤이은 calc/result 화면(성공일 때만 그리로 감), 서버 로그의 'realcalc' 경고 줄을 찍는다.
    0 생김 · 1 시간 끝."""
    import sqlite3
    end = time.time() + secs
    while True:
        db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
        acts = db.execute("select datetime(at,'+9 hours'), substr(device_id,1,8), platform, app_version, target, name, detail, status "
                          "from usage_events where target like 'calc%' order by at").fetchall()
        db.close()
        hit = any(r[4] == "calc/form" and r[5] == "action" and r[6] == "calc" for r in acts)
        if hit or time.time() > end:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), "계산 동작 생김" if hit else "시간 끝 — 계산 동작 없음", flush=True)
            for r in acts[-60:]:
                print(" ", *r)
            with open(os.path.expanduser("~/Library/Logs/moonlet-server.log"), errors="replace") as f:
                rc = [ln.rstrip() for ln in f if "realcalc" in ln]
            print(f"서버 로그 realcalc 줄 {len(rc)}개")
            for ln in rc[-20:]:
                print(" ", ln[:300])
            return 0 if hit else 1
        time.sleep(max(1, min(600, end - time.time())))


def stock_open(now=None, db_path="/Users/stella/srv/moonlet/data/moonlet.db", log_path="~/Library/Logs/moonlet-server.log"):
    """DV-1863: 증권 키가 있는 사람이 주식 화면(stock·stock/…)을 처음 열었나(읽기만, waits용 — 한 번 보고 끝).
    다 본 뒤 한 번에 판정하게 첫 요청 15분 뒤(500대가 있으면 바로)에 0. 키 없는 사람의 요청·거절(401·403)만이면 1.
    종목·금액·사람은 찍지 않는다: 화면 이름·동작 이름·상태·ms와, 첫 요청 뒤 주식 로거 줄, 다른 로거의 WARNING·ERROR 수만."""
    import sqlite3
    from datetime import timedelta
    from urllib.parse import quote
    now = now or datetime.now()
    db = sqlite3.connect(f"file:{quote(db_path)}?mode=ro", uri=True)
    rows = db.execute("select datetime(at,'+9 hours'), name, target, detail, status, ms, platform, "
                      "user_id in (select user_id from stock_credentials) from usage_events where source='server' "
                      "and name in ('screen','action') and (target='stock' or target like 'stock/%') order by at").fetchall()
    listings = db.execute("select count(*) from stock_listings").fetchone()[0]
    db.close()
    mine = [r for r in rows if r[7] and r[4] not in (401, 403)]
    fail = any((r[4] or 0) >= 500 for r in rows)
    print(f"주식 화면·동작 {len(rows)}건 · 키 있는 사람 {len(mine)}건 · 500대 {sum((r[4] or 0) >= 500 for r in rows)}건 · stock_listings {listings}행")
    if not mine and not fail:
        return 1
    first = (mine or rows)[0][0]
    print("첫 요청(KST)", first)
    if not fail and now < datetime.fromisoformat(first) + timedelta(minutes=15):
        print("아직 보는 중일 수 있어 15분 뒤 판정")
        return 1
    groups = {}
    for r in rows:
        if r[0] >= first:
            groups.setdefault((r[1], r[2], (r[3] or "-") if r[1] == "action" else "-", r[4], r[6], bool(r[7])), []).append(r[5] or 0)
    for k, ms in sorted(groups.items(), key=str):
        print(" · ".join(map(str, k[:5])), "· 키", "있음" if k[5] else "없음", f"· {len(ms)}번 · ms {min(ms)}~{max(ms)}")
    lines = open(os.path.expanduser(log_path), errors="replace").read().splitlines()
    stamp = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d")
    start = next((i for i, l in enumerate(lines) if stamp.match(l) and l[:19] >= first), len(lines))
    stock, other = [], {}
    for l in lines[start:]:
        if re.search(r" moonlet_server\.(ui\.screens\.)?stock\S* ", l):
            stock.append(l[:200])
        elif LOG_WARN.match(l):
            m = re.match(r"\S+ \S+ (\w+): +(\S+)", l) if stamp.match(l) else None
            key = " ".join(m.groups()) if m else l.split(":")[0]
            other[key] = other.get(key, 0) + 1
    print(f"첫 요청 뒤 주식 로거 줄 {len(stock)}(WARNING·ERROR {sum(bool(LOG_WARN.match(l)) for l in stock)})")
    print("\n".join("  " + l for l in stock[-30:]))
    print("다른 로거 WARNING·ERROR:", other or "0")
    return 0


def stock_seen(since, targets, db_path="/Users/stella/srv/moonlet/data/moonlet.db", log_path="~/Library/Logs/moonlet-server.log"):
    """DV-2892: since(KST 'YYYY-MM-DD HH:MM:SS') 뒤 주식 화면 targets가 모두 열렸나(읽기만, waits용 — 한 번 보고 끝).
    화면별 수·상태와 그 뒤 주식 로거 WARNING 줄(토스 경로·상태만)을 찍는다. 0 모두 열림 · 1 아직."""
    import sqlite3
    from urllib.parse import quote
    db = sqlite3.connect(f"file:{quote(db_path)}?mode=ro", uri=True)
    rows = db.execute("select target, status, count(*) from usage_events where source='server' and name='screen' "
                      "and datetime(at,'+9 hours') >= ? and (target='stock' or target like 'stock/%') group by target, status",
                      (since,)).fetchall()
    db.close()
    seen = {r[0] for r in rows if (r[1] or 0) < 400}
    for r in sorted(rows):
        print("screen", *r)
    missing = [t for t in targets if t not in seen]
    print("안 열린 화면:", " ".join(missing) or "없음")
    lines = open(os.path.expanduser(log_path), errors="replace").read().splitlines()
    warn = [l[:200] for l in lines if l[:19] >= since and re.search(r" moonlet_server\.(ui\.screens\.)?stock\S* ", l) and LOG_WARN.match(l)]
    print(f"그 뒤 주식 로거 WARNING·ERROR {len(warn)}줄")
    print("\n".join("  " + l for l in warn[-40:]))
    return 1 if missing else 0


def screens_seen(since, min_ver, targets, db_path="/Users/stella/srv/moonlet/data/moonlet.db"):
    """DV-14010: since(KST) 뒤 app_version >= min_ver인 기기가 화면 targets(정확히 또는 'target/…')를 모두 열었나(읽기만, waits용).
    화면별 행과, 그 버전 기기의 home/all 바로 뒤 home(메뉴가 튕긴 모양) 수를 찍는다. 0 모두 열림 · 1 아직."""
    import sqlite3
    from urllib.parse import quote
    db = sqlite3.connect(f"file:{quote(db_path)}?mode=ro", uri=True)
    k = "datetime(at,'+9 hours')"
    seen = set()
    for t in targets:
        rows = db.execute(f"select {k}, source, name, user_id, platform, app_version, target, status from usage_events "
                          f"where name in ('screen','screen_time') and (target=? or target like ?) and {k} >= ? "
                          "and cast(app_version as integer) >= ? order by at", (t, t + "/%", since, int(min_ver))).fetchall()
        for r in rows:
            print(" · ".join("-" if v is None else str(v) for v in r))
        # 서버 screen 줄은 '전체'가 미리 받는 것도 섞인다 — 실제로 머문 앱 screen_time이 있어야 연 것(DV-14010)
        if any(r[1] == "app" and r[2] == "screen_time" for r in rows):
            seen.add(t)
    seq = db.execute(f"select user_id, target from usage_events where source='server' and name='screen' and {k} >= ? "
                     "and cast(app_version as integer) >= ? order by at", (since, int(min_ver))).fetchall()
    db.close()
    bounce = sum(1 for a, b in zip(seq, seq[1:]) if a[0] == b[0] and a[1] == "home/all" and b[1] == "home")
    print(f"새 버전 home/all 바로 뒤 home: {bounce}번")
    missing = [t for t in targets if t not in seen]
    print("안 열린 화면:", " ".join(missing) or "없음")
    return 1 if missing else 0


def stock_open_selftest():
    """stock-open이 깨울 때·아직을 가리나 — 가짜 DB·로그로(운영에 닿지 않음)."""
    import sqlite3
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        path, log = f"{d}/t.db", f"{d}/t.log"
        open(log, "w").write("2026-11-25 11:00:00,000 WARNING:     moonlet_server.stock.toss stock /api/v1/holdings: HTTP 429 code=x\n"
                             "2026-11-25 12:00:01,000 WARNING:     moonlet_server.stock.toss stock /api/v1/holdings: HTTP 500 code=y\n"
                             "ERROR:    Exception in ASGI application\n")
        db = sqlite3.connect(path)
        db.executescript("create table usage_events(at,name,target,detail,status,ms,platform,user_id,source);"
                         "create table stock_credentials(user_id);create table stock_listings(a);insert into stock_credentials values(1);")

        def case(now, *events):
            db.execute("delete from usage_events")
            db.executemany("insert into usage_events values('2026-11-25 03:00:00','screen',?,null,?,300,'android',?,'server')", events)
            db.commit()
            return stock_open(datetime.fromisoformat(now), path, log)
        got = [case("2026-11-25 12:30:00"), case("2026-11-25 12:30:00", ("stock", 200, 2)), case("2026-11-25 12:30:00", ("stock", 403, 1)),
               case("2026-11-25 12:05:00", ("stock", 200, 1)), case("2026-11-25 12:30:00", ("stock/orders", 200, 1)),
               case("2026-11-25 12:01:00", ("stock", 500, 1)), case("2026-11-25 12:30:00", ("stockings", 200, 1))]
    print("결과", got, "바라는 값", [1, 1, 1, 1, 0, 0, 1])
    return 0 if got == [1, 1, 1, 1, 0, 0, 1] else 1


def mandate_check(db_path="/Users/stella/srv/moonlet/data/moonlet.db", log_path="~/Library/Logs/moonlet-server.log"):
    """DV-2613: 노바 위임장(PR #939)이 서명됐나·첫 위임장 주문이 토스로 나갔나 한 번 봄(운영 DB 읽기만, waits용).
    종목·수량·금액·서명 값은 찍지 않는다: 상태별 수, 서명 칸이 찼나, 주문의 상태·http·code·토스 주문 번호가 있나만.
    0 위임장 주문이 생김, 또는 서명된 위임장이 주문 없이 끝남 · 1 아직"""
    import sqlite3
    from urllib.parse import quote
    db = sqlite3.connect(f"file:{quote(db_path)}?mode=ro", uri=True)
    ms = db.execute("select id, status, end_reason, signed_ms is not null, sig is not null and sig != '', "
                    "datetime(created_ms/1000,'unixepoch','+9 hours'), datetime(signed_ms/1000,'unixepoch','+9 hours'), "
                    "last_slot from stock_mandates order by id").fetchall()
    os_ = db.execute("select m.mandate_id, m.side, o.status, o.http_status, o.code, o.toss_order_id is not null, "
                     "datetime(o.sent_ms/1000,'unixepoch','+9 hours'), m.closed from stock_mandate_orders m "
                     "join stock_orders o on o.id = m.order_id order by m.created_ms").fetchall()
    db.close()
    print(f"위임장 {len(ms)}개 · 서명됨 {sum(bool(r[3] and r[4]) for r in ms)}개 · 위임장 주문 {len(os_)}건")
    for r in ms:
        print(f"  위임장 {r[0]} · {r[1]}{'/' + r[2] if r[2] else ''} · 만든 {r[5]} · 서명 시각 {r[6] or '-'} · sig {'있음' if r[4] else '없음'} · 마지막 칸 {r[7] or '-'}")
    for r in os_:
        print(f"  주문 · 위임장 {r[0]} · {r[1]} · {r[2]} · http {r[3]} · code {r[4] or '-'} · 토스 번호 {'있음' if r[5] else '없음'} · 보낸 {r[6] or '-'} · 끝남 {bool(r[7])}")
    lines = open(os.path.expanduser(log_path), errors="replace").read().splitlines()
    mine = [ln for ln in lines if re.search(r"moonlet_server\.stock\.mandate|mandate_runner|위임장", ln)]
    print(f"서버 로그 위임장 줄 {len(mine)}(WARNING·ERROR {sum(bool(LOG_WARN.match(ln)) for ln in mine)})")
    print("\n".join("  " + ln[:200] for ln in mine[-20:]))
    signed_ended = any(r[3] and r[1] == "ended" for r in ms)
    return 0 if os_ or signed_ended else 1


def sentry_first_run(wait_min="45"):
    """DV-1171: 설치된 SentryWatcher의 첫 운영 실행을 기다려(그 홈의 state.json에 log가 생길 때까지, 읽기만)
    그 실행 결과(만든·다시 연 issue·대기)와 moonlet-android·desktop 최근 이벤트를 찍는다. 시간 안에 안 오면 exit 1."""
    import time
    path = os.path.join(os.path.dirname(HOME), "SentryWatcher", "state.json")
    end = time.time() + int(wait_min) * 60
    st = {}
    while time.time() < end:
        try:
            with open(path, encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, ValueError):
            st = {}
        if st.get("log"):
            break
        time.sleep(30)
    if not st.get("log"):
        print(f"{wait_min}분 안에 첫 운영 실행 기록이 없음: {path}")
        return 1
    for x in st["log"]:
        print(f"실행 {x['at']}: 새 {x.get('new')} · 회귀 {x.get('regressed')} · 급증 {x.get('surge')} · 만든 issue {x.get('made')} "
              f"· 다시 연 issue {x.get('reopened')} · 넘긴 것 {[it.get('issue') for it in x.get('items', [])]}")
    print(f"대기 {st.get('pending')} · 상태 맞춤 {len(st.get('synced', {}))} · 급함 보냄 {len(st.get('urgent_sent', {}))}")
    for p in ("moonlet-android", "moonlet-desktop"):
        print(f"== {p} 최근 이벤트")
        sentry_events(p, "10")
    return 0


def _sentry_token():
    return subprocess.run([os.path.expanduser("~/.local/bin/secret"), "get", "SENTRY_AUTH_TOKEN"],
                          capture_output=True, text=True).stdout.strip()


def sentry_leak_scan(project):
    """DV-1788: 그 프로젝트에 남은 이벤트마다 비밀이 실릴 수 있는 칸이 있었는지 — 날짜·종류만 찍고 값은 찍지 않는다(읽기 전용).
    종류: body(요청 본문 있음)·secrets_save(본문의 route가 admin.secrets)·form(본문에 form 칸)·vars(지역 변수 있음)·
    secret_frame(비밀을 다루는 파일의 함수가 스택에 있음)·secret_var:<이름>(이름이 비밀 꼴인 칸에 8자 이상 글자가 있음)·query·subprocess 발자취."""
    import re
    import urllib.request
    token = _sentry_token()
    if not token:
        print("금고에 SENTRY_AUTH_TOKEN 없음")
        return 2
    metas, cursor = [], ""
    for _ in range(50):
        req = urllib.request.Request(f"https://us.sentry.io/api/0/projects/stellaforge/{project}/events/?cursor={cursor}",
                                     headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            metas += json.load(resp)
            nxt = re.search(r'rel="next"; results="true"; cursor="([^"]+)"', resp.headers.get("Link") or "")
        if not nxt:
            break
        cursor = nxt.group(1)
    named = re.compile(r"""['"]?(\w*(?:secret|token|password|passwd|api_key|private_key|authorization)\w*)['"]?\s*[=:]\s*['"]([^'"\[]{8,})""", re.I)
    secret_files = ("secrets.py", "secret_store.py", "claude_login.py", "claude_quota.py", "release_signing.py", "security.py", "vpn.py", "push.py")
    failed, totals = 0, {}
    for m in metas:
        code, ev = _sentry_get(token, f"projects/stellaforge/{project}/events/{m['eventID']}/")
        if not ev:
            failed += 1
            continue
        kinds = set()
        tags = {t["key"]: t["value"] for t in ev.get("tags", [])}
        where = "경로없음"
        for en in ev.get("entries", []):
            data = en.get("data") or {}
            if en.get("type") == "request":
                body = data.get("data")
                if body:
                    kinds.add(f"body({','.join(sorted(body)) if isinstance(body, dict) else type(body).__name__})")
                    if isinstance(body, dict) and body.get("form"):
                        kinds.add("form")
                    if isinstance(body, dict) and str(body.get("route", "")).startswith("admin.secrets"):
                        kinds.add("secrets_save")
                    kinds |= {f"secret_var:{n}" for n, _ in named.findall(json.dumps(body, ensure_ascii=False).replace('\\"', '"'))}
                if data.get("query"):
                    kinds.add("query")
            if en.get("type") == "breadcrumbs":
                if any(c.get("category") == "subprocess" for c in data.get("values") or []):
                    kinds.add("subprocess")
            if en.get("type") == "exception":
                for x in data.get("values") or []:
                    msg = x.get("value") or ""
                    kinds |= {f"secret_var:{n}" for n, _ in named.findall(msg)}
                    if "[parameters:" in msg:
                        sql = re.search(r"\[SQL: (\w+(?: INTO| \w+)?(?: \w+)?)", msg)
                        kinds.add(f"sql_params({sql.group(1) if sql else '?'})")
            stacks = [x.get("stacktrace") for x in data.get("values") or [] if isinstance(x, dict)] if en.get("type") in ("exception", "threads") else []
            for f in (f for s in stacks for f in (s or {}).get("frames") or []):
                path = f.get("absPath") or ""
                if "/server/" in path and where == "경로없음":
                    where = "운영 클론" if "/srv/moonlet/app/" in path else "작업본(시험)"
                if path.rsplit("/", 1)[-1] in secret_files and "moonlet_server" in path:
                    kinds.add(f"secret_frame:{path.rsplit('/', 1)[-1]}:{f.get('function')}")
                for n, v in (f.get("vars") or {}).items():
                    kinds.add("vars")
                    text = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                    kinds |= {f"secret_var:{k}" for k, _ in named.findall(text.replace('\\"', '"'))}
                    if re.search(r"secret|token|password|api_key|private_key", n, re.I) and isinstance(v, str) and len(v.strip("'\"")) >= 8 \
                            and "Filtered" not in v:
                        kinds.add(f"secret_var:{n}")
        key = (where, tags.get("environment"), (ev.get("dateCreated") or "")[:10], tuple(sorted(kinds)))
        totals[key] = totals.get(key, 0) + 1
    print(f"이벤트 {len(metas)}건, 조회 실패 {failed}건")
    for (where, env, day, kinds), n in sorted(totals.items(), key=str):
        print(f"{day}\t{where}\tenv={env}\t{n}건\t{', '.join(kinds) or '(없음)'}")
    return 0


def sentry_issues(project):
    """DV-1170: 그 프로젝트의 안 닫힌 이슈 전부 — ID·상태·횟수·처음/마지막·release 목록(이슈 태그)·environment·제목.
    release가 배포 클론(~/srv/moonlet/app) 기록에 있는 커밋인지도 표시한다(운영=있음). 읽기 전용."""
    token = _sentry_token()
    if not token:
        print("금고에 SENTRY_AUTH_TOKEN 없음")
        return 2
    code, issues = _sentry_get(token, f"projects/stellaforge/{project}/issues/?statsPeriod=14d&query=is:unresolved&limit=100")
    print(f"이슈 목록 HTTP {code}, {len(issues or [])}개")
    for i in issues or []:
        _, rel = _sentry_get(token, f"organizations/stellaforge/issues/{i['id']}/tags/release/")
        _, env = _sentry_get(token, f"organizations/stellaforge/issues/{i['id']}/tags/environment/")
        rels = []
        for v in (rel or {}).get("topValues", []):
            sha = v.get("value") or ""
            ok = subprocess.run(["git", "-C", os.path.expanduser("~/srv/moonlet/app"), "merge-base", "--is-ancestor",
                                 sha, "origin/main"], capture_output=True).returncode == 0 if sha else False
            rels.append(f"{sha[:12]}x{v.get('count')}({'main' if ok else 'main아님'})")
        envs = [f"{v.get('value')}x{v.get('count')}" for v in (env or {}).get("topValues", [])]
        # 이벤트마다 코드가 어디서 돌았나(배포 클론 srv/moonlet/app인지, 작업 트리 work/wt인지) — 운영/시험 가르기
        _, evs = _sentry_get(token, f"organizations/stellaforge/issues/{i['id']}/events/?full=true&limit=50")
        where = {}
        for ev in evs or []:
            paths = [f.get("absPath") or f.get("filename") or "" for en in ev.get("entries", []) if en.get("type") == "exception"
                     for x in en.get("data", {}).get("values", []) for f in (x.get("stacktrace") or {}).get("frames") or []]
            p = next((p for p in paths if "/server/" in p), "")
            key = "srv/moonlet/app" if "/srv/moonlet/app/" in p else ("work/wt" if "/work/wt/" in p else
                  ("work/moonlet" if "/work/moonlet/" in p else (p.split("/server/")[0][-30:] if p else "경로없음")))
            where[key] = where.get(key, 0) + 1
        print(f"  {i['id']} 경로: {where}")
        print(f"{i['id']}\t{i.get('status')}\tn={i.get('count')}\t{i.get('firstSeen')}\t{i.get('lastSeen')}"
              f"\trel={rels}\tenv={envs}\t{i.get('title')}")
    return 0


def sentry_trace(iid):
    """DV-1868: 이슈 최신 이벤트의 스택(파일:줄 함수)·SQL 글(매개변수 뺌)·요청 경로·최근 발자취 종류. 변수 값·본문은 찍지 않는다(읽기 전용)."""
    token = _sentry_token()
    if not token:
        print("금고에 SENTRY_AUTH_TOKEN 없음")
        return 2
    _, iss = _sentry_get(token, f"organizations/stellaforge/issues/{iid}/")
    print(f"이슈 상태={(iss or {}).get('status')} {(iss or {}).get('substatus')} 처음={(iss or {}).get('firstSeen')} 횟수={(iss or {}).get('count')}")
    code, ev = _sentry_get(token, f"organizations/stellaforge/issues/{iid}/events/latest/")
    print(f"HTTP {code} {(ev or {}).get('eventID')} {(ev or {}).get('dateCreated')}")
    for t in (ev or {}).get("tags", []):
        if t["key"] in ("transaction", "logger", "release", "url", "mechanism", "level", "handled"):
            print(f"  {t['key']}={t['value'].split('?')[0]}")
    for en in (ev or {}).get("entries", []):
        data = en.get("data") or {}
        if en.get("type") == "request":
            print(f"요청 {data.get('method')} {(data.get('url') or '').split('?')[0]}")
        if en.get("type") == "exception":
            for x in data.get("values") or []:
                print(f"예외 {x.get('type')}: {(x.get('value') or '').split('[parameters:')[0][:600]}")
                for f in (x.get("stacktrace") or {}).get("frames") or []:
                    print(f"  {'*' if f.get('inApp') else ' '} {(f.get('absPath') or '')[-70:]}:{f.get('lineNo')} {f.get('function')}")
        if en.get("type") == "breadcrumbs":
            for c in (data.get("values") or [])[-25:]:
                msg = (c.get("message") or "").split("[parameters:")[0].split("?")[0][:120]
                print(f"  발자취 {c.get('timestamp')} {c.get('category')} {c.get('level')} {msg}")
    return 0


def sentry_ignore(ids):
    """DV-1170: 이슈들을 ignored로 바꾼다(PUT). HTTP 403이면 토큰에 쓰기 범위(event:write) 없음."""
    import urllib.error
    import urllib.request
    token = _sentry_token()
    if not token:
        print("금고에 SENTRY_AUTH_TOKEN 없음")
        return 2
    bad = 0
    for iid in ids:
        req = urllib.request.Request(f"https://us.sentry.io/api/0/organizations/stellaforge/issues/{iid}/",
                                     data=json.dumps({"status": "ignored"}).encode(), method="PUT",
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.load(resp)
                print(f"{iid}\tHTTP {resp.status}\tstatus={body.get('status')}")
        except urllib.error.HTTPError as e:
            bad += 1
            print(f"{iid}\tHTTP {e.code}")
    return 1 if bad else 0


SENTRY_APP_KEYS = (("moonlet.sentryDsn.android", "SENTRY_DSN_ANDROID"), ("moonlet.sentryDsn.desktop", "SENTRY_DSN_DESKTOP"))


def sentry_dsn_put(tid):
    """DV-1163(UP-267): 금고 DSN을 ~/srv/moonlet/client.local.properties 끝에 두 줄로 덧붙이고, GitHub 시크릿
    MOONLET_SENTRY_DSN_DESKTOP을 넣는다. 값은 찍지 않는다. 다른 줄은 그 키로 시작하는지만 보고 내용은 다루지 않는다(UP-69).
    이미 그 키 줄이 있으면 덧붙이지 않는다. 0 됨 · 1 실패 · 2 금고에 값 없음"""
    sec = os.path.expanduser("~/.local/bin/secret")
    path = os.path.expanduser("~/srv/moonlet/client.local.properties")
    vals = {}
    for key, name in SENTRY_APP_KEYS:
        v = subprocess.run([sec, "get", name], capture_output=True, text=True).stdout.strip()
        if not v.startswith("https://"):
            print(f"금고에 {name} 없음(또는 DSN 모양 아님)")
            return 2
        vals[key] = v
    with open(path, encoding="utf-8") as f:
        text = f.read()
    have = {k for k, _ in SENTRY_APP_KEYS if any(ln.split("=", 1)[0].strip() == k for ln in text.splitlines())}
    add = [f"{k}={vals[k]}" for k, _ in SENTRY_APP_KEYS if k not in have]
    if add:
        with open(path, "a", encoding="utf-8") as f:
            f.write(("" if text.endswith("\n") or not text else "\n") + f"# Sentry DSN ({tid}, UP-267)\n" + "\n".join(add) + "\n")
    print(f"client.local.properties: 덧붙임 {[a.split('=', 1)[0] for a in add]} · 이미 있음 {sorted(have)}")
    r = subprocess.run(["gh", "secret", "set", "MOONLET_SENTRY_DSN_DESKTOP", "-R", "vulpeszerda/moonlet"],
                       input=vals["moonlet.sentryDsn.desktop"], capture_output=True, text=True)
    if r.returncode:
        print(f"GitHub 시크릿 실패(exit {r.returncode}): {r.stderr.strip()[-400:]}")
        return 1
    r = subprocess.run(["gh", "secret", "list", "-R", "vulpeszerda/moonlet"], capture_output=True, text=True)
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("MOONLET_SENTRY_DSN_DESKTOP")]
    print(f"GitHub 시크릿: {line[0] if line else '목록에 없음'}")
    return 0 if line else 1


def tidy_run(notify=False):
    """DV-14187: 운영 서버 로컬 창구로 주간 정리안 한 번(UX-435 6절). 0 만듦(id 출력) · 2 정리할 것 없음 · 1 실패."""
    import runpy
    rc = runpy.run_path(RC, run_name="moonlet_rc")
    try:
        got = rc["_request"]("POST", "/files/tidy/run", {"notify": bool(notify)}, timeout=300)
    except rc["RcFailed"] as e:
        print(f"정리안 실패: {e}")
        return 1
    tid = (got.get("data") or {}).get("id")
    print(json.dumps({"id": tid, "notify": bool(notify)}, ensure_ascii=False))
    return 0 if tid else 2


FILES_READ_OPS = ("read_scope", "list_dir", "stat", "inspect", "read", "archive_list", "archive_read", "zip_check")


def files_read(op, args_json):
    """DV-14474: 파일 노바 읽기 도구를 로컬 창구 POST /files/<op>로 한 번(읽기만 — 쓰기 op는 거절). 결과 JSON(앞 3000자).
    0 ok · 2 도구가 ok=False · 1 실패."""
    if op not in FILES_READ_OPS:
        print(f"읽기 op만: {'·'.join(FILES_READ_OPS)}")
        return 1
    import runpy
    rc = runpy.run_path(RC, run_name="moonlet_rc")
    try:
        got = rc["_request"]("POST", f"/files/{op}", {"target": "files", "args": json.loads(args_json or "{}")}, timeout=120)
    except rc["RcFailed"] as e:
        print(f"창구 실패: {e}")
        return 1
    data = got.get("data") or {}
    print(json.dumps(data, ensure_ascii=False)[:3000])
    return 0 if data.get("ok") else 2


def screen_check(tid, ref="", mode=""):
    """DV-1671: 그리핀 화면 보기(LEADER-1029) 서버 쪽 확인 — moonlet-rc와 같은 로컬 창구(토큰은 moonlet-rc가 읽음, 안 찍음).
    기기 목록(hello=live·마지막 화면 정보·보관 사진 시각)을 찍고, mode(auto|live|last)를 주면 스킬처럼 화면 하나를 받아
    사진은 work/screen-<ID>/에 저장, 화면 정보·트리 크기만 찍는다. 0 됨 · 2 기기 없음 · 1 실패."""
    import runpy
    import base64
    rc = runpy.run_path(RC, run_name="moonlet_rc")
    try:
        devices = rc["_request"]("GET", "/screen/devices")
    except rc["RcFailed"] as e:
        print(f"기기 목록 실패: {e}")
        return 1
    print(json.dumps(devices, ensure_ascii=False, indent=1))
    if not mode:
        return 0 if devices else 2
    try:
        got = rc["_request"]("POST", "/screen/get", {"device": ref, "mode": mode}, timeout=40)
    except rc["RcFailed"] as e:
        print(f"화면 받기 실패: {e}")
        return 1
    data = got.get("data") or {}
    image = data.pop("image_b64", "") or ""
    tree = data.pop("tree", None)
    out = f"{HOME}/work/screen-{tid}"
    os.makedirs(out, exist_ok=True)
    ext = {"image/jpeg": "jpg", "image/webp": "webp"}.get(data.get("mime"), "png")
    path = f"{out}/{time.strftime('%H%M%S')}-{data.get('source')}.{ext}"
    with open(path, "wb") as f:
        f.write(base64.b64decode(image) if image else b"")
    tree_json = json.dumps(tree, ensure_ascii=False) if tree is not None else ""
    if tree is not None:
        with open(path.rsplit(".", 1)[0] + "-tree.json", "w") as f:
            f.write(tree_json)
    print(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"사진 {path} {os.path.getsize(path)}바이트 · 트리 {len(tree_json)}자({data.get('tree_source')})")
    return 0


def screen_wait(secs, want=1):
    """DV-1671: /screen/devices에 hello(live)를 보낸 기기가 want개 이상 될 때까지 10분마다 봄(tf await용). 0 됨 · 1 시간 끝."""
    import runpy
    rc = runpy.run_path(RC, run_name="moonlet_rc")
    end = time.time() + int(secs)
    while True:
        try:
            devices = rc["_request"]("GET", "/screen/devices")
        except rc["RcFailed"] as e:
            devices = []
            print(time.strftime("%H:%M:%S"), f"창구 실패: {e}", flush=True)
        live = [d for d in devices if d.get("live")]
        if len(live) >= int(want):
            print(json.dumps(devices, ensure_ascii=False))
            return 0
        if time.time() >= end:
            print(time.strftime("%H:%M:%S"), "시간 끝", json.dumps(devices, ensure_ascii=False))
            return 1
        time.sleep(min(600, max(1, end - time.time())))


def result_check(tid, path):
    """DV-1713: done 결과의 '확인 못 함' 줄마다 '맡김: <열린 티켓 ID>' 또는 '볼 수 없음: <이유>'가 있나.
    맡긴 티켓은 tf show로 열려 있는지(done·drop 아님) 보고, 지금 티켓 자신은 안 된다. 0 통과 · 1 빠진 줄 출력."""
    import re
    me = tid.split(".")[-1]
    bad = []
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not re.search(r"확인 못 함\s*:", line):  # 제목·인용("확인 못 함" 단락)은 아님
            continue
        if re.search(r"볼 수 없음:\s*\S", line):
            continue
        m = re.search(r"맡김:\s*((?:moonlet\.)?[A-Z]{2,}-\d+)", line)
        if not m:
            bad.append(f"{n}: 짝 없음 — {line.strip()}")
            continue
        hid = m.group(1) if m.group(1).startswith("moonlet.") else "moonlet." + m.group(1)
        if hid.split(".")[-1] == me:
            bad.append(f"{n}: 지금 티켓 자신에 맡김(done 하면 닫힘) — {line.strip()}")
        elif run("tf", "show", hid)[0] != 0:
            bad.append(f"{n}: {hid} 못 찾음 — {line.strip()}")
        elif finished(hid):
            bad.append(f"{n}: {hid} 이미 끝남 — {line.strip()}")
    for b in bad:
        print(b)
    print("통과" if not bad else f"'확인 못 함' {len(bad)}줄 짝 없음 — 줄마다 '맡김: <열린 ID>' 또는 '볼 수 없음: <이유>'")
    return 0 if not bad else 1


def main(a):
    if os.environ.get("TF_TICKET_ID") or a[:1] == ["gatelog"]:  # DV-1874: 게이트가 돈 시각 기록(bin/dvops_gatelog.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_gatelog
        if a[:1] == ["gatelog"]:
            return dvops_gatelog.main(a[1:])
        dvops_gatelog.record(a)
    if a[:1] == ["result-check"] and len(a) == 3:
        return result_check(a[1], a[2])
    if a[:1] == ["screen-check"] and len(a) in (2, 3, 4):
        return screen_check(*a[1:])
    if a[:1] == ["screen-wait"] and len(a) in (2, 3):
        return screen_wait(*a[1:])
    if a == ["sentry-check"]:
        return sentry_check()
    if a[:1] == ["sentry-first-run"] and len(a) in (1, 2):
        return sentry_first_run(*a[1:])
    if a[:1] == ["sentry-lap"] and len(a) in (1, 2, 3):
        return sentry_lap(*a[1:])
    if a == ["sentry-daily-check"]:
        return sentry_daily_check()
    if a[:1] == ["sentry-dsn-put"] and len(a) == 2:
        return sentry_dsn_put(a[1])
    if a[:1] == ["sentry-issues"] and len(a) == 2:
        return sentry_issues(a[1])
    if a[:1] == ["sentry-trace"] and len(a) == 2:
        return sentry_trace(a[1])
    if a[:1] == ["sentry-leak-scan"] and len(a) == 2:
        return sentry_leak_scan(a[1])
    if a[:1] == ["sentry-ignore"] and len(a) >= 2:
        return sentry_ignore(a[1:])
    if a[:1] == ["sentry-events"] and len(a) in (2, 3):
        return sentry_events(*a[1:])
    if a[:1] == ["sentry-test"] and len(a) in (4, 5, 6):
        return sentry_test(*a[1:])
    if a == ["probe"]:
        return probe()
    if a[:1] == ["snap-html"] and len(a) >= 6:
        return snap_html(a[1], a[2], a[3], a[4], a[5:])
    if a[:1] == ["snap-seq"] and len(a) >= 5:
        return snap_seq(a[1], a[2], a[3], a[4:])
    if a[:1] == ["snap-pairs"] and len(a) >= 5:
        return snap_pairs(a[1], a[2], a[3], a[4:])
    if a[:1] == ["desktop-shot"] and len(a) in (2, 3):
        return desktop_shot(*a[1:])
    if a[:1] == ["pc-idle-wait"] and len(a) in (2, 3, 4, 5):
        return pc_idle_wait(*map(int, a[1:3]), *a[3:])
    if a[:1] == ["ui-snapshot"] and len(a) == 4:
        return ui_snapshot(*a[1:])
    if a[:1] == ["pytest"] and len(a) >= 2:
        return pytest_in(a[1], a[2:])
    if a[:1] == ["wt-py"] and len(a) >= 3:
        return wt_py(a[1], a[2], a[3:])
    if a[:1] == ["dictation-bench"] and len(a) >= 3:  # DV-10457: 받아쓰기 정확도·지연(bin/dictation_bench.py 머리말)
        tree = os.path.realpath(os.path.join(HOME, a[1]))
        out = os.path.realpath(os.path.join(HOME, a[2]))
        if not tree.startswith(WORK + "/") or not out.startswith(HOME + "/") or not os.path.isdir(os.path.join(tree, "server")):
            print("dictation-bench <work/ 아래 트리> <홈 안 out.json> [모델…]")
            return 2
        return subprocess.run(["uv", "run", "python", os.path.join(HOME, "bin", "dictation_bench.py"), out, *a[3:]],
                              cwd=os.path.join(tree, "server")).returncode
    if a[:1] == ["release-signing"] and len(a) >= 3:
        return release_signing_in(a[1], a[2:])
    if a[:1] == ["sls-bench"]:  # DV-1711: RunPod Serverless 실측(일회성), 하위 명령은 work/sls-DV-1711/bench.py 머리말
        import runpy
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work", "sls-DV-1711", "bench.py")
        sys.argv = [p] + a[1:]
        runpy.run_path(p, run_name="__main__")
        return 0
    if a[:1] == ["webtry"]:  # DV-1855: 데스크톱 웹뷰·번역 치환 시험(일회성), 하위 명령은 work/exp-DV-1855/bin/webtry.py 머리말
        import runpy
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work", "exp-DV-1855", "bin", "webtry.py")
        sys.argv = [p] + a[1:]
        runpy.run_path(p, run_name="__main__")
        return 0
    if a[:1] == ["screens"]:  # DV-5945: 화면 검증 장부·타이머 조건, 하위 명령은 bin/dvops_screens.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_screens
        return dvops_screens.main(a[1:])
    if a[:1] == ["build"]:  # DV-678: 무거운 빌드 줄 세우기·정리, 하위 명령은 bin/dvops_build.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_build
        return dvops_build.main(a[1:])
    if a[:1] in (["kt-move"], ["snap-same"], ["kt-tokens"], ["kt-tidy"], ["snap-input"]):  # DV-1237: Kotlin 옮기기·이름 바꾸기, 스냅샷 같음 비교(bin/dvops_kt.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_kt
        return dvops_kt.main(a)
    if a[:1] == ["fg-watch"]:  # DV-1665: 빌드 중 macOS Foreground 앱이 새로 생기나(bin/dvops_fgwatch.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_fgwatch
        return dvops_fgwatch.main(a[1:])
    if a[:1] == ["toss"]:  # DV-1787: 토스 Open API 조회 실측(bin/dvops_toss.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_toss
        return dvops_toss.main(a[1:])
    if a[:1] == ["mem"]:  # DV-1083: 운영 맥 메모리 묶음별(bin/dvops_mem.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_mem
        return dvops_mem.main(a[1:])
    if a[:1] in (["news-runs"], ["news-wait"], ["news-groups"], ["news-feedback"], ["news-pairs"], ["news-retry"], ["news-hidden"]):  # DV-1488·DV-1526·DV-2085: 브리핑 회차·묶음 읽기(bin/dvops_news.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_news
        return dvops_news.main(a)
    if a[:1] == ["news-ai"]:  # DV-1857: 브리핑 AI 일을 에이전트 CLI마다 시험 호출(bin/dvops_newsai.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_newsai
        return dvops_newsai.main(a[1:])
    if a[:1] == ["news-measure"]:  # DV-1854: 브리핑 새 이슈가 단계마다 빠지는 수(bin/dvops_newsmeasure.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_newsmeasure
        return dvops_newsmeasure.main(a[1:])
    if a[:1] == ["feed-probe"]:  # DV-1533: 출처 후보 RSS 실측(bin/dvops_feedprobe.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_feedprobe
        return dvops_feedprobe.main(a)
    if a[:1] == ["release-wait"] and len(a) == 4:  # DV-1550: 앱 배포 version_code가 오를 때까지(읽기만)
        return release_wait(a[1], int(a[2]), int(a[3]))
    if a[:1] == ["calc-wait"] and len(a) == 2:  # DV-1677: 부동산 계산기 첫 계산을 기다림(읽기만)
        return calc_wait(int(a[1]))
    if a[:1] == ["realcalc-probe"] and len(a) <= 2:  # DV-1677: 작업본 server/에서 외부 계산 API 한 번(키 값은 안 찍음)
        return subprocess.run(["uv", "run", "python", os.path.join(HOME, "bin", "realcalc_probe.py"), *a[1:]],
                              cwd=os.path.join(WORK, "moonlet", "server")).returncode
    if a == ["mandate-check"]:  # DV-2613: 위임장 서명·첫 위임장 주문(읽기만, waits용)
        return mandate_check()
    if a == ["stock-open"]:  # DV-1863: 주식 화면 첫 열기(읽기만, waits용)
        return stock_open()
    if a == ["stock-open", "selftest"]:
        return stock_open_selftest()
    if a[:1] == ["stock-seen"] and len(a) >= 3:  # DV-2892: 그 뒤 주식 화면들이 모두 열렸나(읽기만, waits용)
        return stock_seen(a[1], a[2:])
    if a[:1] == ["screens-seen"] and len(a) >= 4:  # DV-14010: 새 버전 기기가 그 화면들을 모두 열었나(읽기만, waits용)
        return screens_seen(a[1], a[2], a[3:])
    if a[:1] == ["nova-sheet-wait"] and len(a) == 3:  # DV-1566: 노바 시트 확인 조건이 생길 때까지(읽기만)
        return nova_sheet_wait(int(a[1]), a[2])
    if a[:1] == ["src-wait"] and len(a) == 4:  # DV-1466: 소스에 글자가 생길 때까지(읽기만)
        return src_wait(int(a[1]), a[2], a[3])
    if a[:1] == ["files-check"]:  # DV-1419: 파일 탐색기 운영 검증(bin/dvops_files.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_files
        return dvops_files.main(a[1:])
    if a == ["claude-quota"]:
        return claude_quota()
    if a == ["agent-usage"]:
        return agent_usage()
    if a[:1] == ["claude-login-probe"] and len(a) <= 3 and (len(a) < 3 or a[2] in ("login", "setup-token")):
        return claude_login_probe(a[1] if len(a) >= 2 else "", a[2] if len(a) == 3 else "login")
    if a[:1] == ["flow-stall"] and len(a) == 2:
        return flow_stall(a[1])
    if a[:1] == ["tf-pause-try"] and len(a) in (4, 5):
        return tf_pause_try(*a[1:])
    if a[:1] == ["vpn-nodes"] and len(a) in (1, 2):  # DV-1817: VPN 노드 수·마지막 시각(읽기만), 초를 주면 붙을 때까지
        return vpn_nodes(int(a[1]) if len(a) == 2 else None)
    if a[:1] == ["auth-codes"] and len(a) == 2:  # DV-1817: 상태 코드별 요청 수(이용 기록)
        return auth_codes(a[1])
    if a[:1] == ["log-wait"] and len(a) == 3:  # DV-1756: 서버 로그에 맞는 줄이 생길 때까지(읽기만)
        return log_wait(int(a[1]), a[2])
    if a[:1] == ["owner-log"]:
        return owner_log(*a[1:])
    if a[:1] == ["server-log-grep"] and len(a) in (2, 3, 4):
        return server_log_grep(*a[1:])
    if a == ["claude-log"]:
        return claude_log()
    if a[:1] == ["menu-visits"] and len(a) == 2:
        return menu_visits(a[1])
    if a[:1] == ["visits-compare"] and len(a) >= 4:
        return visits_compare(*a[1:])
    if a[:1] == ["screen-leaves"] and len(a) == 4:
        return screen_leaves(*a[1:])
    if a[:1] == ["stay-buckets"] and len(a) == 4:
        return stay_buckets(*a[1:])
    if a[:1] == ["usage-shape"] and (len(a) == 3 or (len(a) == 4 and a[3] == "bounces")):
        return usage_shape(*a[1:])
    if a[:1] == ["usage-latest"] and len(a) in (2, 3):
        return usage_latest(*a[1:])
    if a[:1] == ["push-ack"] and len(a) in (2, 3):
        return push_ack(*a[1:])
    if a[:1] == ["usage-errors"] and len(a) == 2:
        return usage_errors(a[1])
    if a[:1] == ["net-route"] and len(a) in (1, 2, 3):
        return net_route(a[1] if len(a) >= 2 else None, a[2] if len(a) == 3 else None)
    if a[:1] == ["net-route-rows"] and len(a) in (2, 3):
        return net_route_rows(a[1], a[2] if len(a) == 3 else None)
    if a[:1] == ["event-detail"] and len(a) == 3:
        return event_detail(a[1], a[2])
    if a[:1] == ["action-rows"] and len(a) in (4, 5):
        return action_rows(a[1], a[2], a[3], a[4] if len(a) == 5 else "%")
    if a[:1] == ["net-errors"] and len(a) >= 4:
        import net_errors
        return net_errors.main(*a[1:])
    if a[:1] == ["legacy-calls"] and len(a) in (3, 4):  # DV-5189: bin/legacy_calls.py 머리말
        import legacy_calls
        return legacy_calls.main(*a[1:])
    if a[:1] == ["griffin-usage"] and len(a) == 3:
        return griffin_usage(a[1], a[2])
    if a[:1] == ["usage-week"] and len(a) in (3, 4):
        return usage_week(a[1], a[2], a[3] if len(a) == 4 else None)
    if a[:1] == ["ms-pct"] and len(a) in (3, 4, 5) and a[2] != "":
        return ms_pct(a[1], a[2], a[3] if len(a) >= 4 else "%", a[4] if len(a) == 5 else "%")
    if a[:1] == ["cc-time"] and len(a) <= 4:
        return cc_time(*a[1:])
    if a[:1] == ["log-ms-pct"] and len(a) in (2, 3, 4):
        return log_ms_pct(*a[1:])
    if a[:1] == ["slot"] and len(a) == 3:
        if a[1] == "free":
            print("\n".join(free(s, a[2]) for s in SLOTS if os.path.isdir(f"{s}/{a[2]}")) or "잡은 자리 없음")
            return 0
        held = []
        for s in SLOTS:
            code, owner = take(s, a[2])
            if code == 0:
                print(s)
                return 0
            held.append(owner)
        print("개발 자리 참: " + " ".join(held))
        return 2
    if a[:1] == ["lock"] and len(a) == 4 and a[2] in LOCKS:
        if a[1] == "free":
            print(free(LOCKS[a[2]], a[3]))
            return 0
        code, owner = take(LOCKS[a[2]], a[3])
        print(f"잡음: {LOCKS[a[2]]}" if code == 0 else f"다른 실행 {owner}이 잡고 있음")
        return code
    if a[:1] == ["server-deploy"] and len(a) == 3:
        return server_deploy(a[1], a[2])
    if a[:1] == ["release-due"] and len(a) == 2:
        return release_due(a[1])
    if a[:1] == ["release-run"] and len(a) >= 4 and a[2] in ("android", "desktop"):
        return release_run(a[1], a[2], a[3:])
    if a == ["release-run-selftest"]:  # 가짜 스크립트로 release-run·gate 시험(운영 파일 안 건드림)
        return subprocess.call([sys.executable, f"{HOME}/bin/release_run_selftest.py"])
    if a == ["release-gate"]:
        # 타이머 release-batch의 [gates]: 배포할 것이 있으면 1(claude가 app-release 절차), 없거나 아직 기다리면 0(claude 없이 끝)
        # 내 티켓이 이미 띄운 배포가 있으면 claude가 이어 본다 · 다른 티켓의 배포가 돌고 있으면 다시 시작하지 않는다(DV-566)
        me = os.environ.get("TF_TICKET_ID", "")
        if me and any(os.path.exists(f"{RUNS}/{me}-{x}.json") for x in ("android", "desktop")):
            print(f"{me}가 띄운 배포가 있음 — claude가 release-run으로 이어 본다")
            return 1
        other = running_release(me)
        if other:
            print(f"앱 배포 진행 중({other}) — 다시 시작하지 않음")
            return 0
        busy = [x for x in ("android", "desktop") if _flock_held(f"{LOCK_DIR}/release-{x}.lock")]
        if busy:
            print(f"Moonlet 배포 잠금이 쥐어져 있음({', '.join(busy)} — '지금 배포' 등) — 다음 묶음에서 다시 본다")
            return 0
        return 1 if release_due(me) == 0 else 0
    if a[:1] == ["env-names"] and len(a) == 2:  # 내 실행 환경의 <접두>로 시작하는 변수 이름만(값은 안 찍는다). DV-487
        print("\n".join(sorted(k for k in os.environ if k.startswith(a[1]))) or f"{a[1]}* 없음")
        return 0
    if a[:1] == ["release-hold"] and (a[1:2] == ["list"] or (a[1:2] in (["add"], ["lift"]) and len(a) >= 4)):
        return release_hold(a[1], a[2:])
    if a[:1] == ["release-hold-check"] and len(a) >= 2:
        apps, rng, rest = [], None, a[2:]
        while rest:
            if rest[0] == "--app" and len(rest) > 1 and rest[1] in APP_PATHS:
                apps.append(rest[1])
            elif rest[0] == "--range" and len(rest) > 1:
                rng = rest[1]
            else:
                print(__doc__)
                return 2
            rest = rest[2:]
        return release_hold_check(a[1], apps or list(APP_PATHS), rng)
    if a[:1] == ["release-prep"] and len(a) == 2:
        return release_prep(a[1])
    if a[:1] == ["release-catchup"] and len(a) == 2 and a[1] in VERSION_FILES:
        return release_catchup(a[1])
    if a[:1] == ["release-state"]:
        return release_state(a[1] if len(a) > 1 else None)
    if a == ["release-files"]:
        return release_files()
    if a[:1] == ["dl-speed"] and len(a) in (2, 3):
        return dl_speed(a[1], a[2] if len(a) == 3 else None)
    if a == ["net-quality"]:
        return net_quality()
    if a[:1] == ["curl-timing"] and len(a) == 2:
        return curl_timing(a[1])
    if a[:1] == ["curl-timing"] and len(a) == 4 and a[2] == "--resolve":
        return curl_timing(a[1], a[3])
    if a[:1] == ["cf-trace"] and len(a) == 2:
        return cf_trace(a[1])
    if a[:1] == ["headers"] and len(a) in (2, 3):
        return headers(*a[1:])
    if a[:1] == ["fetch"] and len(a) == 3:
        return fetch(a[1], a[2])
    if a[:1] == ["dump-dom"] and len(a) == 3:
        return dump_dom(a[1], a[2])
    if a[:1] == ["realcalc-docs"] and len(a) == 2:
        return realcalc_docs(a[1])
    if a[:1] == ["realcalc-spec"] and len(a) == 3:
        return realcalc_spec(a[1], a[2])
    if a[:1] == ["realcalc-register"] and len(a) == 4:
        return realcalc_register(*a[1:])
    if a[:1] == ["realcalc-md"] and len(a) == 4:
        return realcalc_md(*a[1:])
    if a[:1] == ["realcalc-samples"] and len(a) == 3:
        return realcalc_samples(a[1], a[2])
    if a[:1] == ["realcalc-call"] and len(a) == 4:
        return realcalc_call(*a[1:])
    if a[:1] == ["local-get"] and len(a) in (2, 3):
        return local_get(*a[1:])
    if a[:1] == ["path-mtime"] and len(a) >= 2:
        return path_mtime(*a[1:])
    if a[:1] == ["files-read"] and len(a) in (2, 3):
        return files_read(a[1], a[2] if len(a) == 3 else "{}")
    if a in (["tidy-run"], ["tidy-run", "--notify"]):
        return tidy_run(notify=len(a) == 2)
    if a == ["cf-metrics"]:
        return cf_metrics()
    if a == ["lan-ip"]:
        return lan_ip()
    if a == ["vault-precheck"]:
        return vault_precheck()
    if a == ["vault-link"]:
        return vault_link()
    if a[:1] == ["vault-migrate-jwt"] and len(a) == 2:
        return vault_migrate_jwt(a[1])
    if a[:1] == ["vault-copy"] and len(a) == 4:
        return vault_copy(*a[1:])
    if a[:1] == ["morning-sent"] and len(a) == 2:
        return morning_sent(a[1])
    if a[:1] == ["morning-probe"]:
        return morning_probe(*a[1:])
    if a[:1] == ["vault-from-keyfiles"] and len(a) >= 5:
        return vault_from_keyfiles(*a[1:])
    if a[:1] == ["vault-new-key"] and len(a) == 4:
        return vault_new_key(*a[1:])
    if a == ["vault-mix-check"]:
        return vault_mix_check()
    if a[:1] == ["vault-has"] and len(a) == 2:
        return vault_has(a[1])
    if a == ["stock-check"]:
        return stock_check()
    if a[:1] == ["apk-certs"] and len(a) == 2:
        return apk_certs(a[1])
    if a == ["vault-verify-jwt"]:
        return vault_verify_jwt()
    if a[:1] == ["startup-check"] and len(a) == 2:
        return startup_check(os.path.abspath(a[1]))
    if a[:1] == ["dns-check"] and len(a) >= 2:
        return dns_check(a[1], *a[2:])
    if a == ["cf-config"]:
        return cf_config()
    if a[:1] == ["cf-set-protocol"] and len(a) == 2 and a[1] in ("http2", "remove"):
        return cf_set_protocol(a[1])
    if a[:1] == ["cf-restore"] and len(a) == 2:
        return cf_restore(a[1])
    if a == ["cf-restart"]:
        return cf_restart()
    if a == ["cf-check-services"]:
        return cf_check_services()
    if a == ["cf-log-protocol"]:
        return cf_log_protocol()
    if a[:1] == ["secret-link"] and len(a) == 3:
        return secret_link(a[1], a[2])
    if a[:1] == ["release-verify"] and len(a) >= 3:
        return release_verify(a[1], a[2:])
    if a == ["tf-check"]:
        return tf_check()
    if a == ["billing-storage"]:
        return billing_storage()
    if a[:1] == ["run-fail-log"] and len(a) == 2:
        return run_fail_log(a[1])
    if a == ["artifacts-all"]:
        return actions_artifacts_all()
    if a[:1] == ["pycheck"] and len(a) >= 2:  # DV-2134: py_compile 대신(.pyc 안 씀)
        bad = 0
        for p in a[1:]:
            try:
                compile(open(p, encoding="utf-8").read(), p, "exec")
                print("ok", p)
            except (OSError, SyntaxError) as e:
                bad = 1
                print("FAIL", p, e)
        return bad
    if a[:1] == ["windows-build-check"] and len(a) == 2:
        return windows_build_check(a[1])
    if a[:1] == ["windows-try"] and len(a) == 2:
        return windows_try(a[1])
    if a[:1] == ["cc-install"] and len(a) == 2:
        return cc_install(a[1])
    if a == ["cc-status"]:
        return cc_status()
    if a == ["cc-bootout"]:
        return cc_bootout()
    if a[:1] == ["cc-screen"] and len(a) == 2:
        return cc_screen(a[1])
    if a == ["release-screen-check"]:
        return release_screen_check()
    if a[:1] == ["release-screen-check"] and len(a) == 3:
        return release_screen_check(a[1], a[2])
    if a[:1] == ["opencode"]:  # DV-470: 하위 명령은 bin/dvops_opencode.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_opencode
        return dvops_opencode.main(a[1:])
    if a[:1] == ["web"]:  # DV-1835: 웹(Wasm) 화면 찍기 — bin/dvops_web.py 머리말
        import dvops_web
        return dvops_web.main(a[1:])
    if a[:1] == ["android"]:  # DV-596: 하위 명령은 bin/dvops_android.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_android
        return dvops_android.main(a[1:])
    if a[:1] == ["image"]:  # DV-1845(LEADER-1100): 이미지 생성(sfw·티켓당 8장) — bin/dvops_image.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_image
        return dvops_image.main(a[1:])
    if a[:1] == ["media"]:  # DV-1710(AR-55 1단계): 미디어 도구 RunPod 대체 경로(bin/dvops_media.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_media
        return dvops_media.main(a[1:])
    if a[:1] == ["lan"]:  # DV-486(AR-36): 하위 명령은 bin/dvops_lan.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_lan
        return dvops_lan.main(a[1:])
    if a[:1] == ["codex"]:  # DV-471: 하위 명령은 bin/dvops_codex.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_codex
        return dvops_codex.main(a[1:])
    if a[:1] == ["defaults"]:  # DV-763: 하위 명령은 bin/dvops_defaults.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_defaults
        return dvops_defaults.main(a[1:])
    if a[:1] == ["desktop"]:  # DV-827: 하위 명령은 bin/dvops_desktop.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_desktop
        return dvops_desktop.main(a[1:])
    if a[:1] == ["cli-help"]:  # DV-1234: bin/dvops_clihelp.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_clihelp
        return dvops_clihelp.main(a[1:])
    if a[:1] == ["rp-refine"]:  # DV-5950: bin/dvops_rprefine.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_rprefine
        return dvops_rprefine.main(a[1:])
    if a[:1] == ["grok-effort"]:  # DV-5464: bin/dvops_grokeffort.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_grokeffort
        return dvops_grokeffort.main(a[1:])
    if a[:1] == ["cli-wait"]:  # DV-1467: bin/dvops_cliwait.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_cliwait
        return dvops_cliwait.main(a[1:])
    if a[:1] == ["slots"]:  # DV-1860: 실행 수·await 수 세기(bin/dvops_slots.py 머리말)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_slots
        return dvops_slots.main(a[1:])
    if a[:1] == ["claude-token"]:  # DV-7630(UP-379 가): tf 엔진 1년 토큰 — bin/dvops_ctoken.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_ctoken
        return dvops_ctoken.main(a[1:])
    if a[:1] == ["waits"]:  # DV-1848: bin/dvops_waits.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_waits
        return dvops_waits.main(a[1:])
    if a[:1] == ["issue-wait"]:  # DV-1467: bin/dvops_issuewait.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_issuewait
        return dvops_issuewait.main(a[1:])
    if a[:1] == ["prompt-sug"]:  # DV-1428: bin/dvops_promptsug.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_promptsug
        return dvops_promptsug.main(a[1:])
    if a[:1] == ["past"] and len(a) == 2:  # DV-1467: 그 시각(epoch 초)이 지났으면 0, 아니면 1 — waits add용
        print(time.strftime("%Y-%m-%d %H:%M:%S"), "기준", time.strftime("%Y-%m-%d %H:%M", time.localtime(int(a[1]))))
        return 0 if time.time() >= int(a[1]) else 1
    if a[:1] == ["gh-closed"] and len(a) == 3 and a[2].isdigit():  # DV-6912: GitHub issue 닫힘(읽기만, waits용)
        p = subprocess.run(["gh", "issue", "view", a[2], "-R", a[1], "--json", "state,stateReason,closedAt"],
                           capture_output=True, text=True, timeout=60)
        print((p.stdout or p.stderr).strip()[-300:])
        return 0 if p.returncode == 0 and json.loads(p.stdout).get("state") == "CLOSED" else 1
    if a[:1] == ["sug-probe"]:  # DV-1467: bin/dvops_sugprobe.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_sugprobe
        return dvops_sugprobe.main(a[1:])
    if a[:1] == ["cc-live-suggest"]:  # DV-1467: bin/dvops_livesug.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_livesug
        return dvops_livesug.main(a[1:])
    if a[:1] == ["rp"]:  # DV-5474: bin/dvops_rp.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_rp
        return dvops_rp.main(a, sys.modules[__name__])
    if a[:1] == ["figure"]:  # DV-1878: bin/dvops_figure.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_figure
        return dvops_figure.main(a)
    if a[:1] == ["nova-probe"]:  # DV-1240: bin/dvops_novaprobe.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_novaprobe
        return dvops_novaprobe.main(a[1:])
    if a[:1] == ["mcp-probe"]:  # DV-618: 하위 명령은 bin/dvops_mcpprobe.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_mcpprobe
        return dvops_mcpprobe.main(a[1:])
    if a[:1] == ["cc-live-bg"] and len(a) == 2:  # DV-466: bin/dvops_bg.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_bg
        return dvops_bg.cc_live_bg(a[1])
    if a[:1] == ["img-try"] and len(a) in (5, 6):  # DV-1847: bin/dvops_imgtry.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_imgtry
        return dvops_imgtry.img_try(*a[1:])
    if a[:1] == ["mobile-shot"]:  # DV-1870: bin/dvops_mobileshot.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_mobileshot
        return dvops_mobileshot.main(a[1:])
    if a[:1] == ["cc-live-bang"] and len(a) >= 3:  # LEADER-740: bin/dvops_bang.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_bang
        return dvops_bang.cc_live_bang(a[1], a[2:])
    if a[:1] == ["cc-live-backend"] and len(a) == 3 and a[2] in ("grok", "bash", "codex", "opencode"):
        return cc_live_backend(a[1], a[2])
    if a[:1] == ["cc-live-schedule"] and len(a) >= 3:
        return cc_live_schedule(a[1], a[2:])
    if a[:1] == ["cc-live-defaults"] and len(a) >= 3 and set(a[2:]) <= {"claude", "codex", "kimi", "grok"}:
        return cc_live_defaults(a[1], a[2:])
    if a[:1] == ["cc-live-grokchip"] and len(a) == 2:
        return cc_live_grokchip(a[1])
    if a[:1] == ["claude-login-seen"] and len(a) == 2:  # DV-6320: 다시 로그인 했나(읽기만, waits용)
        return claude_login_seen(a[1])
    if a[:1] == ["requests"] and len(a) == 3:
        return requests_between(a[1], a[2])
    if a[:1] == ["griffin-native"] and len(a) == 3:
        return griffin_native(a[1], a[2])
    if a == ["cc-repos"]:
        return cc_repos()
    if a[:1] == ["cc-repo-add"] and len(a) in (2, 3):
        return cc_repo_add(a[1], a[2] if len(a) == 3 else "")
    if a[:1] == ["cc-repo-del"] and len(a) == 2:
        return cc_repo_del(a[1])
    if a[:1] == ["cc-events"] and len(a) in (2, 3):
        return cc_events(*a[1:])
    if a[:1] == ["tf-ui-pads"] and len(a) == 2:
        return tf_ui_pads(a[1])
    if a[:1] == ["cc-links"] and len(a) in (4, 5):
        return cc_links(*a[1:])
    if a[:1] == ["cc-sizes"] and len(a) == 3:
        return cc_sizes(a[1], a[2])
    if a[:1] == ["ui-sizes"] and len(a) <= 2:
        return ui_sizes(*a[1:])
    if a == ["cc-counts"]:
        return cc_counts()
    if a == ["cc-busy"]:
        return cc_busy()
    if a[:1] == ["cc-busy"] and len(a) == 2:
        return cc_busy(a[1])
    if a[:1] == ["cc-purge-session"] and len(a) == 2:
        print(cc_purge_session(int(a[1])))
        return 0
    if a[:1] == ["news-config-try"] and len(a) == 3:
        return news_config_try(a[1], a[2])
    if a[:1] == ["news-seen"] and len(a) == 3:
        return news_seen(a[1], a[2])
    if a[:1] == ["device-versions"] and len(a) in (2, 3):
        return device_versions(*a[1:])
    if a[:1] == ["nova-sessions"] and len(a) in (1, 2):
        return nova_sessions(*a[1:])
    if a[:1] == ["news-nova"] and len(a) in (3, 4):
        return news_nova(a[1], a[2], a[3] if len(a) == 4 else None)
    if a[:1] == ["nova-ask"] and len(a) == 4:  # DV-3745: 그 대상 팩으로 진짜 노바 한 턴(질문·도구·답) → 지움
        sys.path.insert(0, f"{APP}/server")
        import tempfile
        from moonlet_server import nova_packs as np
        p = np.pack(a[2])
        cwd = os.path.join(tempfile.gettempdir(), "moonlet-nova")
        os.makedirs(cwd, exist_ok=True)
        return _nova_turn({"text": a[3], "scope": np.NOVA, "target": a[2], "title": f"[시험 {a[1]}] 노바",
                           "harness": {"prompt": p.prompt, "model": np.MODEL, "cwd": cwd, "tools": list(p.tools)}}, a[3]) if p else 1
    if a[:1] == ["nova-chat"] and len(a) >= 4:  # DV-14188: 한 대화에서 여러 턴(계획 → 확인 말)
        return nova_chat(a[1], a[2], a[3:])
    if a[:1] == ["nova-tf-try"] and len(a) == 3:
        return nova_tf_try(a[1], a[2])
    if a[:1] == ["cc-live-nova"] and len(a) in (3, 4):
        return cc_live_nova(a[1], a[2], a[3] if len(a) == 4 else "")
    if a[:1] == ["cc-live-tfmod"] and len(a) in (3, 4):
        return cc_live_tfmod(a[1], a[2], a[3] if len(a) == 4 else "/Leader")
    if a[:1] == ["cc-live-openrouter"] and len(a) == 2:
        return cc_live_openrouter(a[1])
    if a[:1] == ["cc-live-test"] and len(a) == 2:
        return cc_live_test(a[1])
    if a[:1] == ["cc-live-once-notify"] and len(a) in (2, 3):
        return cc_live_once_notify(*a[1:])
    if a[:1] == ["cc-live-regen"] and len(a) == 2:
        return cc_live_regen(a[1])
    if a[:1] == ["cc-restart"] and len(a) == 2:
        return cc_restart(a[1])
    if a == ["svc-age"]:
        return svc_age()
    if a[:1] == ["cc-wait-idle"] and len(a) == 2:
        return cc_wait_engine_idle(int(a[1]))
    if a[:1] == ["cc-live-context"] and len(a) == 2:
        return cc_live_context(a[1])
    if a[:1] == ["cc-live-p3"] and len(a) == 2:
        return cc_live_p3(a[1])
    if a[:1] == ["cc-live-share"]:
        import dvops_shareprobe
        return dvops_shareprobe.main(a[1:])
    if a[:1] == ["cc-live-video"] and len(a) == 2:
        return cc_live_video(a[1])
    if a[:1] == ["cc-live-p2"] and len(a) == 2:
        return cc_live_p2(a[1])
    if a[:1] == ["capture"] and len(a) in (4, 5):
        return capture(*a[1:])
    if a[:1] == ["capture-measure"] and len(a) in (3, 4):
        return capture_measure(*a[1:])
    if a[:1] == ["crop"] and len(a) in (4, 5):
        return crop(*a[1:])
    if a[:1] == ["px"]:  # DV-1057: bin/dvops_px.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_px
        return dvops_px.main(a[1:])
    if a[:1] == ["palette"]:  # DV-1830: bin/dvops_palette.py 머리말
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dvops_palette
        return dvops_palette.main(a[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
