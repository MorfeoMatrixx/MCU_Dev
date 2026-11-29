#!/usr/bin/env bash
APP="$HOME/Apps/arduino-ide.AppImage"
FLAGS=""
if [ "$(sysctl -n kernel.apparmor_restrict_unprivileged_userns 2>/dev/null)" = "1" ]; then
    FLAGS="--no-sandbox"
fi
exec "$APP" $FLAGS "$@"
