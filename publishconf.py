# This file is only used when building for production, i.e.
# `pelican content -s publishconf.py -o output`.

import os
import sys

sys.path.append(os.curdir)
from pelicanconf import *  # noqa: F401,F403

SITEURL = "https://www.leifkjos.com"
RELATIVE_URLS = False

DELETE_OUTPUT_DIRECTORY = True
