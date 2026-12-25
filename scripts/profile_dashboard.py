"""Build a GitHub profile dashboard from public GitHub REST API data."""
import datetime as dt
import html
import json
import os
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote, urlencode

def fetch(path):
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "profile-dashboard",
               "X-GitHub-Api-Version": "2022-11-28"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    with urlopen(Request("https://api.github.com" + path, headers=headers), timeout=30) as response:
        return json.load(response)

def esc(x):
    return html.escape(str(x), quote=True)

def build_svg(user, profile, repos, date):
    langs = Counter(r["language"] for r in repos if r.get("language"))
    stats = [("PUBLIC REPOSITORIES", profile["public_repos"]), ("FOLLOWERS", profile["followers"]),
             ("STARS ON PUBLIC REPOS", sum(r.get("stargazers_count", 0) for r in repos)),
             ("PUBLIC REPO FORKS", sum(r.get("forks_count", 0) for r in repos))]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="340" viewBox="0 0 960 340" role="img">',
           '<title>Public GitHub statistics for '+esc(user)+'</title>',
           '<defs><linearGradient id="bg"><stop stop-color="#09172a"/><stop offset="1" stop-color="#211a41"/></linearGradient></defs>',
           '<rect x="1" y="1" width="958" height="338" rx="20" fill="url(#bg)" stroke="#405675" stroke-width="2"/>',
           '<g font-family="Arial, sans-serif" fill="#eff5ff">',
           '<text x="30" y="42" font-size="24" font-weight="bold">GITHUB TELEMETRY</text>',
           '<text x="930" y="40" font-size="14" text-anchor="end" fill="#9fb6d2">Updated '+esc(date)+' UTC</text>']
    for i,(label,value) in enumerate(stats):
        x=30+226*i
        out += [f'<rect x="{x}" y="63" width="222" height="95" rx="10" fill="#101e34" stroke="#415675"/>',
                f'<text x="{x+12}" y="87" font-size="12" fill="#aabbd5">{esc(label)}</text>',
                f'<text x="{x+12}" y="135" font-size="37" font-weight="bold" fill="#64fce5">{value:,}</text>']
    out += ['<text x="30" y="193" font-size="17" font-weight="bold">Top primary languages by public repository count</text>']
    if not langs:
        out += ['<text x="30" y="238" font-size="16" fill="#aabbd5">No primary languages reported.</text>']
    max_count=max(langs.values(),default=1)
    for i,(lang,count) in enumerate(langs.most_common(5)):
        y=217+i*21
        out += [f'<text x="30" y="{y+12}" font-size="13">{esc(lang)}</text>',
                f'<rect x="170" y="{y}" width="650" height="13" rx="5" fill="#23334a"/>',
                f'<rect x="170" y="{y}" width="{650*count/max_count:.2f}" height="13" rx="5" fill="#b3a0ff"/>',
                f'<text x="840" y="{y+12}" font-size="13" fill="#eff5ff">{count}</text>']
    return "\n".join(out+['</g></svg>'])

def main():
    user=os.environ["PROFILE_USER"]
    profile=fetch("/users/"+quote(user,safe=""))
    repos=[]
    page=1
    while True:
        chunk=fetch("/users/"+quote(user,safe="")+"/repos?"+urlencode({"type":"owner","per_page":100,"page":page}))
        repos.extend(r for r in chunk if not r.get("private"))
        if len(chunk)<100: break
        page+=1
    date=dt.datetime.now(dt.timezone.utc).date().isoformat()
    Path("dist").mkdir(exist_ok=True)
    Path("dist/github-dashboard.svg").write_text(build_svg(user,profile,repos,date),encoding="utf-8")

if __name__=="__main__":
    main()
