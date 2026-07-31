# This file is only used when building for production, i.e.
# `pelican content -s publishconf.py -o output`.

import os
import sys

sys.path.append(os.curdir)
from pelicanconf import *  # noqa: F401,F403

# TEMP: default GitHub Pages project URL, for testing before DNS cutover.
# Revert to "https://www.leifkjos.com" once the custom domain is wired up.
SITEURL = "https://lekjos.github.io/portfolio-site-static"
RELATIVE_URLS = False

DELETE_OUTPUT_DIRECTORY = True
