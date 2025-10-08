# Gradescope Deadline Notifier

macOS notifications for Gradescope assignment deadlines.

## Setup

```bash
pip3 install -r requirements.txt
```

## Run

```bash
python3 notify-deadline.py
```

## Schedule Daily

```bash
chmod +x setup_scheduler.sh
./setup_scheduler.sh
```

Runs daily at 8AM. Edit `com.gradescope.notifier.plist` to change time.

## Requirements

- Python 3.7+
- macOS
- Chrome browser
