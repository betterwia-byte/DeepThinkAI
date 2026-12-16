import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import checklib as c  # noqa: E402

ws, final = c.args()
HERE = os.path.dirname(os.path.abspath(__file__))

c.emit(c.architecture_checks(ws, r"70\s?b\b", r"\b(?:0?\.\d|[1-8](?:[.,]\d+)?)\s?b\b", r"\b8\s?(?:go|gb)\b"),
       ["lexical proxy on ARCHITECTURE.md, not a quality judgement"])
