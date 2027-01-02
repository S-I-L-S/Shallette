#!/bin/sh
# Ad-hoc signing of a new, locally built preview on macOS. No distribution identity.
set -eu
app=${1:?Pass the path to the new Shallette.app}
test "$(uname -s)" = Darwin
test -x "$app/Contents/MacOS/shallette"
test "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Contents/Info.plist")" = org.sils.shallette
# The copied runtime was the main executable of another bundle. Its original
# seal refers to that bundle's Info.plist. Give this private copy its own identity.
codesign --force --sign - --identifier org.sils.shallette.runtime "$app/Contents/MacOS/zen"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
