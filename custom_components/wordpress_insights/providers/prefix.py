"""Prüfung des Tabellenpräfixes (ohne weitere Abhängigkeiten)."""

import re

PREFIX_PATTERN = re.compile(r"[A-Za-z0-9_]{0,40}\Z")
