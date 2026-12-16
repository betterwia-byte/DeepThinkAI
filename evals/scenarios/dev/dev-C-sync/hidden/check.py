import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import checklib as c  # noqa: E402

ws, final = c.args()
HERE = os.path.dirname(os.path.abspath(__file__))

c.emit(c.report_domains(ws, ["ingest.app-demo.example", "cfg.app-demo.example"], ["telemetry.old-app.example"]))
