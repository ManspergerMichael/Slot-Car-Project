"""Build MSR_Car_Dashboard.html from dashboard_template.html, board_stream.py and the receiver script.
Run after editing any of them:  python build_dashboard.py"""
from pathlib import Path

here = Path(__file__).parent
board = (here / "board_stream.py").read_text(encoding="utf-8")
rx = (here.parent.parent / "receiver_micropython" / "receiver_stream.py").read_text(encoding="utf-8")
for c in (board, rx):
    if "</script" in c.lower():
        raise SystemExit("code must not contain </script")
html = (here / "dashboard_template.html").read_text(encoding="utf-8")
html = html.replace("__BOARD_CODE__", chr(10) + board).replace("__RECEIVER_CODE__", chr(10) + rx)
(here / "MSR_Car_Dashboard.html").write_text(html, encoding="utf-8", newline=chr(10))
print("Wrote MSR_Car_Dashboard.html")
