#!/usr/bin/env python3
"""
fetch_data.py: download the apparatus files used in this study and check them.

Downloads John_chapter_11.xml ... John_chapter_21.xml of the IGNTP positive
apparatus (version 1.1) into a folder, one file at a time with a pause
between requests (please be kind to the server), and compares each file
with the SHA-256 checksums recorded in data/SHA256SUMS. A mismatch means the
online files have changed since this study was made.

Usage
-----
    python3 fetch_data.py DATA_FOLDER [--chapters 11-21]

If the server cannot be reached by script, open the URLs below in a
browser and save the files by hand:
    https://itseeweb.cal.bham.ac.uk/iohannes/ECMGreek/positive1/John_chapter_N.xml
"""

import argparse
import hashlib
import os
import time
import urllib.request

BASE = 'https://itseeweb.cal.bham.ac.uk/iohannes/ECMGreek/positive1/'
HERE = os.path.dirname(os.path.abspath(__file__))
SUMS = os.path.join(HERE, '..', 'data', 'SHA256SUMS')


def expected_checksums():
    sums = {}
    if os.path.exists(SUMS):
        for line in open(SUMS, encoding='utf-8'):
            digest, name = line.split()
            sums[name] = digest
    return sums


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--chapters', default='11-21')
    args = ap.parse_args()
    first, last = (int(x) for x in args.chapters.split('-'))
    os.makedirs(args.folder, exist_ok=True)
    sums = expected_checksums()

    for ch in range(first, last + 1):
        name = f'John_chapter_{ch}.xml'
        path = os.path.join(args.folder, name)
        if not os.path.exists(path):
            print('downloading', name)
            with urllib.request.urlopen(BASE + name, timeout=60) as r:
                data = r.read()
            with open(path, 'wb') as f:
                f.write(data)
            time.sleep(3)                      # pause between requests
        digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
        status = ('OK' if sums.get(name) == digest
                  else 'DIFFERENT from the files used in this study' if name in sums
                  else 'no recorded checksum')
        print(f'{name}: {status}')


if __name__ == '__main__':
    main()
