"""PyInstaller 번들에서 Streamlit 앱을 띄우는 런처."""
from __future__ import annotations

import os
import sys
import webbrowser
from threading import Timer


def _base_dir() -> str:
    if hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS  # type: ignore[attr-defined]
    return os.path.dirname(os.path.abspath(__file__))


def main() -> None:
    base = _base_dir()
    app_path = os.path.join(base, 'app.py')
    port = '8501'

    # 모듈 경로 보강
    sys.path.insert(0, base)
    os.chdir(base)

    # 브라우저는 우리가 직접 열어준다 (headless 모드)
    def _open():
        webbrowser.open(f'http://localhost:{port}/')
    Timer(2.0, _open).start()

    sys.argv = [
        'streamlit', 'run', app_path,
        '--server.port', port,
        '--server.headless', 'true',
        '--global.developmentMode', 'false',
        '--browser.gatherUsageStats', 'false',
    ]
    from streamlit.web import cli as stcli
    sys.exit(stcli.main())


if __name__ == '__main__':
    main()
