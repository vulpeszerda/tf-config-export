"""dvops wt-py 확인용(DV-14312): 작업본 moonlet_server를 불러 쓸 수 있나, 인자 경로가 절대 경로로 오나."""
import os
import sys

import moonlet_server.routers.files as f

print("import ok", f.SERVER, [os.path.isabs(a) and os.path.exists(a) for a in sys.argv[1:]])
