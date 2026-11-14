# 그라시아 audiobook/voicebox_profiles.py에서 복사해 영어책용으로 고침(11-14), _kit 분리 때 합칠 것
"""voicebox/ref/의 배역별 샘플을 Voicebox 음성 프로필로 등록한다(Voicebox 앱이 켜져 있어야 한다).

  python3 audiobook/vb_profiles.py          # 전부(이미 있으면 샘플만 새로 넣는다)
  python3 audiobook/vb_profiles.py narr     # 그 배역만

- 샘플: Gemini 긴 샘플을 나눈 조각(vb_samples.py). 프로필 이름 "금요일 · <배역>". 언어는 cast.tsv(ko/en). 엔진 qwen.
- 음성을 만들지는 않는다. 결과는 voicebox/profiles.json.
"""
import json, subprocess, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ab as A  # noqa: E402

REF = A.CONF / 'voicebox' / 'ref'
OUT = A.CONF / 'voicebox' / 'profiles.json'
API = 'http://localhost:17493'
LABEL = {'narr': '지수 서술', 'jisu': '지수', 'uncle': '삼촌', 'uncle_ko': '삼촌(한국어)', 'rosa': '로사', 'valeria': '발레리아',
         'marcus': '마커스', 'ruth': '루스', 'kevin': '케빈', 'officer': '입국심사관', 'woman': '승강장 여자',
         'customer': '손님', 'staff': '입국장 직원', 'announcement': '7호선 안내 방송'}


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or 'null')


def add_sample(pid, wav, text):
    r = subprocess.run(['curl', '-s', '-m', '120', '-X', 'POST', f'{API}/profiles/{pid}/samples',
                        '-F', f'file=@{wav}', '-F', f'reference_text={text}'], capture_output=True, text=True)
    d = json.loads(r.stdout)
    if 'detail' in d:
        raise SystemExit(f'{wav.name}: {d["detail"]}')
    return d['id']


def main():
    want = set(sys.argv[1:])
    names = [n for n in A.CAST if (REF / f'{n}_01.wav').exists() and (not want or n in want)]
    have = {p['name']: p for p in call('GET', '/profiles')}
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    for n in names:
        title = f'금요일 · {LABEL.get(n, n)}'
        lang = A.CAST[n]['lang']
        wavs = sorted(REF.glob(f'{n}_[0-9][0-9].wav'))
        body = {'name': title, 'language': lang, 'voice_type': 'cloned', 'default_engine': 'qwen',
                'description': f'Ready by Friday {n}. Gemini {A.CAST[n]["voice"]} 긴 샘플(11-14)에서 나눈 조각 {len(wavs)}개'}
        if title in have:
            pid = have[title]['id']
            for s in call('GET', f'/profiles/{pid}/samples'):
                call('DELETE', f'/profiles/samples/{s["id"]}')
            call('PUT', f'/profiles/{pid}', body)
        else:
            pid = call('POST', '/profiles', body)['id']
        ids = [add_sample(pid, w, w.with_suffix('.txt').read_text().strip()) for w in wavs]
        out[n] = {'profile_id': pid, 'name': title, 'language': lang, 'samples': [w.name for w in wavs], 'sample_ids': ids}
        print(f'{title:24s} {lang}  샘플 {len(ids)}개')
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    main()
