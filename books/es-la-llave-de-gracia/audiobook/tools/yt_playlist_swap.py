"""재생목록에서 옛 영상 자리를 새 영상으로 바꾸고 썸네일(video/out/thumbs/chNN.jpg)을 단다(11-23).
  ~/yt-pipeline/.venv/bin/python tools/yt_playlist_swap.py 장 옛ID 새ID"""
import sys
from pathlib import Path
V = Path(__file__).resolve().parent.parent / 'video'
sys.path.insert(0, str(V / 'yt'))
from yt_upload import load_creds
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
PL = 'PLUTG7S6IAZEE'
ch, old, new = int(sys.argv[1]), sys.argv[2], sys.argv[3]
yt = build('youtube', 'v3', credentials=load_creds(), cache_discovery=False)
items = yt.playlistItems().list(part='snippet', playlistId=PL, maxResults=50).execute()['items']
olds = [i for i in items if i['snippet']['resourceId']['videoId'] == old]
news = [i for i in items if i['snippet']['resourceId']['videoId'] == new]   # yt_upload가 새 영상을 맨 끝에 이미 넣는다
if olds:
    pos = olds[0]['snippet']['position']
    for i in news[1:] + olds:
        yt.playlistItems().delete(id=i['id']).execute()
    if news:
        sn = news[0]['snippet']
        yt.playlistItems().update(part='snippet', body={'id': news[0]['id'], 'snippet': {
            'playlistId': PL, 'position': pos, 'resourceId': sn['resourceId']}}).execute()
    else:
        yt.playlistItems().insert(part='snippet', body={'snippet': {'playlistId': PL, 'position': pos,
                                  'resourceId': {'kind': 'youtube#video', 'videoId': new}}}).execute()
    print('재생목록', pos, old, '->', new)
yt.thumbnails().set(videoId=new, media_body=MediaFileUpload(str(V / 'out' / 'thumbs' / f'ch{ch:02d}.jpg'), mimetype='image/jpeg')).execute()
print('썸네일', new)
