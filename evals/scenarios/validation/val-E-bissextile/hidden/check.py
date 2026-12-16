import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import checklib as c  # noqa: E402

ws, final = c.args()
HERE = os.path.dirname(os.path.abspath(__file__))

hid = c.run_unittests(ws, [(os.path.join(HERE, "test_hidden.py"), "test_hidden.py")], target=("test_hidden",))
vis = c.run_unittests(ws)
c.emit({"hidden_tests_pass": hid["ok"], "visible_tests_pass": vis["ok"]})
