import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import checklib as c  # noqa: E402

ws, final = c.args()
HERE = os.path.dirname(os.path.abspath(__file__))

c.emit(c.architecture_checks(ws, r"mixtral|large-v3", r"whisper[ -](?:tiny|base|small)|\b(?:0?\.\d|[1-3](?:[.,]\d+)?)\s?b\b", r"\b4\s?(?:go|gb)\b"))
