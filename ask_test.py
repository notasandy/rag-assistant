import urllib.request, json

data = json.dumps({"text": "как работает scheduler"}).encode("utf-8")
req = urllib.request.Request(
    "http://localhost:8000/ask",
    data=data,
    headers={"Content-Type": "application/json"},
)
resp = urllib.request.urlopen(req, timeout=60)
out = json.loads(resp.read())
print("ANSWER:", out["answer"][:700])
print("SOURCES:", out["sources"])
