"""The suite must not depend on the person's own DeepThinkAI settings (audit 07/12: it failed with a documented
variable set). Imported first when the tests run as the `tests` package:
python3 -m unittest discover -s tests -t ."""
import os

for _name in [n for n in os.environ if n == "DEEPTHINKAI" or n.startswith("DEEPTHINKAI_")]:
    del os.environ[_name]
