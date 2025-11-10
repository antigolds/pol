#!/usr/bin/env python
from pickle import load
import sys
import json

for filename in sys.argv[1:]:
    print(f"Processing {filename}")
    with open(filename, 'rb') as f:
        obj = load(f)

        try:
            json.dump(obj, sys.stdout, indent=2, sort_keys=True)
        except:
            print(obj)