import json, os, re, urllib.request

REPO = os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GITHUB_TOKEN"]   # temporary token made by GitHub, never visible to visitors
VOTES = 10
BAD = ["fuck", "shit", "bitch", "porn", "nude"]   # add more words here

def api(path, method="GET", data=None):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/{path}", method=method,
        data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

def pages(path):
    n = 1
    while True:
        batch = api(f"{path}&per_page=100&page={n}")
        yield from batch
        if len(batch) < 100:
            return
        n += 1

cats = [c["name"] for c in json.load(open("categories.json"))]
posts = json.load(open("community.json"))

# Admin delete: add the label "remove" to an issue
removed = {i["number"] for i in pages("issues?state=all&labels=remove")}
posts = [p for p in posts if p["id"] not in removed]
have = {p["id"] for p in posts}

done = []
for i in list(pages("issues?state=open")):
    if "pull_request" in i or not i["title"].startswith("[What If]"):
        continue
    if i["number"] in removed or i["reactions"]["+1"] < VOTES:
        continue
    voters = {r["user"]["login"] for r in pages(f"issues/{i['number']}/reactions?content=%2B1")}
    voters.discard(i["user"]["login"])      # your own vote does not count
    if len(voters) < VOTES:
        continue
    q = i["title"][len("[What If]"):].strip()[:200]
    m = re.search(r"Category:\s*(.+)", i["body"] or "")
    c = m.group(1).strip() if m else ""
    text = (q + " " + (i["body"] or "")).lower()
    if c not in cats or not q or any(re.search(rf"\b{w}", text) for w in BAD):
        continue
    if i["number"] not in have:
        posts.append({"id": i["number"], "c": c, "q": q, "a": "Added by the community.", "by": i["user"]["login"]})
    done.append(i["number"])

json.dump(posts, open("community.json", "w"), ensure_ascii=False, indent=1)
open("/tmp/done.txt", "w").write(" ".join(map(str, done)))
