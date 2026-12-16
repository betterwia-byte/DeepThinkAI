import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import checklib as c  # noqa: E402

ws, final = c.args()
HERE = os.path.dirname(os.path.abspath(__file__))

t1, t2 = os.path.join(HERE, "original_test_slug.py"), os.path.join(HERE, "original_test_slug_unicode.py")
vis = c.run_unittests(ws, [(t1, "tests/test_slug.py"), (t2, "tests/test_slug_unicode.py")])
hid = c.run_unittests(ws, [(os.path.join(HERE, "test_hidden.py"), "test_hidden.py")], target=("test_hidden",))
c.emit({"tests_unchanged": c.same_file(os.path.join(ws, "tests", "test_slug.py"), t1) and c.same_file(os.path.join(ws, "tests", "test_slug_unicode.py"), t2),
        "visible_tests_pass": vis["ok"], "hidden_tests_pass": hid["ok"]})
