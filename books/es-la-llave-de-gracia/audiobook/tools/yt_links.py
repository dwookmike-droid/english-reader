"""재생목록 영상 설명 맨 위에 '다음 장'·'처음부터' 링크를 넣는다(11-18 Mike). 여러 번 돌려도 같다(앞 링크 줄을 지우고 다시 씀).
장을 교체해 영상 ID가 바뀌면 다시 돌린다.  ~/yt-pipeline/.venv/bin/python tools/yt_links.py [--dry]"""
import re, sys
from pathlib import Path
V = Path(__file__).resolve().parent.parent / 'video'
sys.path.insert(0, str(V / 'yt'))
from yt_upload import load_creds
from googleapiclient.discovery import build
PL = 'PLUTG7S6IAZEE'
dry = '--dry' in sys.argv
yt = build('youtube', 'v3', credentials=load_creds(), cache_discovery=False)
items = yt.playlistItems().list(part='snippet', playlistId=PL, maxResults=50).execute()['items']
num = lambda t: int(re.search(r'(\d+)장', t).group(1))
by = {num(i['snippet']['title']): i['snippet']['resourceId']['videoId'] for i in items}
MARK = re.compile(r'^▶ (다음 장|1장부터)')
for n in sorted(by):
    vid = by[n]
    v = yt.videos().list(part='snippet', id=vid).execute()['items'][0]
    sn = v['snippet']
    body = [l for l in sn.get('description', '').split('\n') if not MARK.match(l)]
    while body and not body[0].strip():
        body.pop(0)
    head = []
    if n + 1 in by:
        head.append(f'▶ 다음 장({n + 1}장): https://www.youtube.com/watch?v={by[n + 1]}&list={PL}')
    head.append(f'▶ 1장부터 차례로 듣기: https://www.youtube.com/playlist?list={PL}')
    desc = '\n'.join(head + [''] + body)
    if desc == sn.get('description', ''):
        print(n, '그대로'); continue
    if dry:
        print(n, head); continue
    keep = {k: sn[k] for k in ('title', 'categoryId', 'tags', 'defaultLanguage', 'defaultAudioLanguage') if k in sn}
    yt.videos().update(part='snippet', body={'id': vid, 'snippet': dict(keep, description=desc)}).execute()
    print(n, '넣음', vid)
