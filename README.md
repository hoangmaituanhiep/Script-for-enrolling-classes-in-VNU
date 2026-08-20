# Script-for-enrolling-classes-in-VNU

Small Python automation script to repeatedly submit class-enrollment requests so desired classes can be secured faster when slots open.

## What it does

- Logs in with your VNU account credentials
- Sends rapid enrollment requests for one or more class IDs
- Retries each class at a short interval until success (or max attempts)
- Prints a clear status summary

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install requests
```

## Run

```bash
python enroll.py \
  --login-url "https://your-vnu-portal/login" \
  --enroll-url "https://your-vnu-portal/enroll" \
  --username "your_username" \
  --password "your_password" \
  --class-id "INT2204-1" \
  --class-id "INT2204-2"
```

## Notes

- Check your portal network requests in browser DevTools to confirm the correct `login` and `enroll` endpoints/fields.
- Use this responsibly and follow your university rules.