#!/usr/bin/env python3
"""Turn the COLORADO_LOGIN secret ("name:password", one account to a line) into "name:hash" lines for login.sh. Prints nothing when the secret is not set.
A line that is not in that form is left out with a warning, so a mistyped login closes the Colorado pages but never stops the upload of the rest of the site."""
import os, re, subprocess, sys

for n, line in enumerate(os.environ.get('COLORADO_LOGIN', '').splitlines(), 1):
    if not line.strip():
        continue
    name, _, password = line.strip().partition(':')
    if not re.fullmatch(r'[A-Za-z0-9._@-]{1,64}', name) or len(password) < 10:
        print('::warning::COLORADO_LOGIN, line %d was left out: write name:password, with a name of letters and digits and a password of at least 10 characters.' % n, file=sys.stderr)
        continue
    print(name + ':' + subprocess.run(['openssl', 'passwd', '-6', '-stdin'], input=password + '\n', capture_output=True, text=True, check=True).stdout.strip())
