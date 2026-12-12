"""12-10: 재생목록을 장 순서로 바로잡는다. 장마다 done.json의 가장 새 판(삭제 안 된 것)만 남기고 자리는 장-1. 옛 판은 목록에서만 뺀다(영상은 그대로).
  ~/yt-pipeline/.venv/bin/python tools/scratch_1210/playlist_normalize.py [--thumbs 장 ...]"""
import sys, json, re
from pathlib import Path
AB = Path(__file__).resolve().parent.parent.parent
V = AB / 'video'
sys.path.insert(0, str(V / 'yt'))
from yt_upload import load_creds
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
PL = re.search(r"PL = '([^']+)'", (AB / 'tools' / 'yt_playlist_swap.py').read_text()).group(1)
yt = build('youtube', 'v3', credentials=load_creds(), cache_discovery=False)
done = json.loads((V / 'out' / 'done.json').read_text())
newest = {}
for ch in range(1, 31):
    ks = [k for k in [f'ch{ch:02d}_final'] + [f'ch{ch:02d}_final{i}' for i in range(2, 20)] if k in done and done[k].get('privacy') != 'deleted']
    newest[ch] = done[ks[-1]]['id']
chapter_ids = {v['id'] for k, v in done.items() if re.match(r'ch\d\d_final', k)}
def items():
    out, tok = [], None
    while True:
        r = yt.playlistItems().list(part='snippet', playlistId=PL, maxResults=50, pageToken=tok).execute()
        out += r['items']; tok = r.get('nextPageToken')
        if not tok:
            return out
want = set(newest.values())
for i in items():                                  # 옛 판과 겹친 것 빼기
    vid = i['snippet']['resourceId']['videoId']
    if vid in chapter_ids and vid not in want:
        yt.playlistItems().delete(id=i['id']).execute(); print('뺌', vid)
seen = set()
for i in items():
    vid = i['snippet']['resourceId']['videoId']
    if vid in seen:
        yt.playlistItems().delete(id=i['id']).execute(); print('겹침 뺌', vid)
    seen.add(vid)
for ch in range(1, 31):                            # 자리 맞추기(앞 장부터)
    cur = items()
    me = [i for i in cur if i['snippet']['resourceId']['videoId'] == newest[ch]]
    if not me:
        yt.playlistItems().insert(part='snippet', body={'snippet': {'playlistId': PL, 'position': ch - 1, 'resourceId': {'kind': 'youtube#video', 'videoId': newest[ch]}}}).execute(); print(ch, '넣음')
    elif me[0]['snippet']['position'] != ch - 1:
        yt.playlistItems().update(part='snippet', body={'id': me[0]['id'], 'snippet': {'playlistId': PL, 'position': ch - 1, 'resourceId': me[0]['snippet']['resourceId']}}).execute(); print(ch, '옮김')
if '--thumbs' in sys.argv:
    for ch in [int(x) for x in sys.argv[sys.argv.index('--thumbs') + 1:]]:
        yt.thumbnails().set(videoId=newest[ch], media_body=MediaFileUpload(str(V / 'out' / 'thumbs' / f'ch{ch:02d}.jpg'), mimetype='image/jpeg')).execute(); print('썸네일', ch)
cur = items()
print('목록', len(cur), [next((c for c, v in newest.items() if v == i['snippet']['resourceId']['videoId']), '?') for i in cur])
