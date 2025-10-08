#!/bin/bash

mkdir -p logs
mkdir -p ~/Library/LaunchAgents

cp com.gradescope.notifier.plist ~/Library/LaunchAgents/
launchctl unload ~/Library/LaunchAgents/com.gradescope.notifier.plist 2>/dev/null
launchctl load ~/Library/LaunchAgents/com.gradescope.notifier.plist

echo "✅ Setup complete - runs daily at 8AM"
echo "Test now: launchctl start com.gradescope.notifier"
