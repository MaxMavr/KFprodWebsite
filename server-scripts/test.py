#!/opt/python/python-3.8.8/bin/python
import json
import os
import sys


sys.stdout.reconfigure(encoding="utf-8")

print("Content-Type: application/json; charset=utf-8")
print("Cache-Control: no-store")
print()
print(json.dumps({
    "status": "ok",
    "message": "CGI в Apache работает",
    "python": sys.version.split()[0],
    "method": os.environ.get("REQUEST_METHOD", ""),
    "query": os.environ.get("QUERY_STRING", ""),
}, ensure_ascii=False))
