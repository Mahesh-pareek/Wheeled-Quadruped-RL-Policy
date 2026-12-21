#!/bin/bash
# Double-click to open the deck full screen in the browser.
cd "$(dirname "$0")"
if [ -d "/Applications/Google Chrome.app" ]; then
  open -a "Google Chrome" --args --start-fullscreen "file://$PWD/index.html"
else
  open "index.html"
fi
