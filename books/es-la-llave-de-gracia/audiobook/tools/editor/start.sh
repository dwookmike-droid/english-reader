#!/bin/zsh
# 오디오북 통합 편집기 켜기: 서버를 띄우고 브라우저로 연다. 끄려면 이 창에서 Ctrl+C.
cd "$(dirname "$0")/../.."
lsof -ti tcp:8765 >/dev/null 2>&1 && { open http://localhost:8765; exit 0; }
(sleep 2; open http://localhost:8765) &
exec /opt/homebrew/bin/python3.14 tools/editor/serve.py
