# ST-73 record 원문 (source: DV-453)

- grok CLI 1.0.50(~/.local/bin/grok, 네이티브 실행 파일)은 --output-format streaming-messages-json에서 글자 조각(stream_event)을 내지 않는다 — 그리핀 grok 세션은 메시지 단위로만 보인다
- 그리핀 세션 엔진(ccengine)은 launchd 환경에서 grok·tmux를 절대 경로(grok_bin·tmux_bin)로 띄워 동작한다 — 운영 확인은 python3 bin/dvops.py cc-live-backend <ID> grok|bash
