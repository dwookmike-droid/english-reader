"""낱말 다루는 세 방식 비교 음원(12-05 Mike "다로 하고 비교 음원 만들어봐").
가: 스페인어 낱말을 모두 스페인어 목소리로(문장 가운데서도 끊음)  나: 모두 한글로 적어 서술 목소리 한 호흡
다: 새 낱말은 문장으로 따로 세워 스페인어 목소리, 이미 배운 낱말은 한글로 서술 문장 안에
  python3.14 tools/scratch_1205/compare_abc.py  → out/비교_가나다/"""
import sys, os, json, wave, subprocess
from array import array
sys.path.insert(0, os.getcwd())
import voicebox_book as V
OUT = 'out/비교_가나다'; R = V.A.RATE
KO, ES = 'cosy|narr1||short2', 'cosy|yunha||short2'
P = {
 'A_10장_등이아프다': {
  '가': [('ko', '발레는'), ('es', 'protector,'), ('ko', '선크림도 없이 왔느냐고 했다. 나는 등도 아프고,'), ('es', 'los hombros,'), ('ko', '어깨도 아프다고 했다.'),
        ('es', 'me duele.'), ('ko', '아프다는 말이었다.'), ('es', 'me gusta'), ('ko', '와 같은 방식이었다.'),
        ('es', 'Me gusta el mar, me duele la espalda.'), ('ko', '바다는 좋고, 등은 아팠다.')],
  '나': [('ko', '발레는 쁘로떽또르, 선크림도 없이 왔느냐고 했다. 나는 등도 아프고, 로스 옴브로스, 어깨도 아프다고 했다. 메 두엘레. 아프다는 말이었다. 메 구스따와 같은 방식이었다. 메 구스따 엘 마르, 메 두엘레 라 에스빨다. 바다는 좋고, 등은 아팠다.')],
  '다': [('ko', '발레는 선크림도 없이 왔느냐고 했다.'), ('es', 'protector.'), ('ko', '선크림이라는 말이었다. 나는 등도 아프고 어깨도 아프다고 했다.'),
        ('es', 'los hombros.'), ('ko', '어깨라는 말이었다.'), ('es', 'me duele.'), ('ko', '아프다는 말이었다. 메 구스따와 같은 방식이었다.'),
        ('es', 'Me gusta el mar, me duele la espalda.'), ('ko', '바다는 좋고, 등은 아팠다.')]},
 'B_8장_소매치기': {
  '가': [('ko', '발레는 자기 눈 밑을 손가락으로 끌어내리며 말했다.'), ('es', 'ojo,'), ('ko', '눈. 눈 뜨고 조심하라는 뜻이었다.'), ('es', 'carteristas'),
        ('ko', '는 몰랐다. 하지만 발레가 가방을 앞으로 돌려 메는 걸 보고 알았다. 람블라에 소매치기가 많다는 말이었다. 그리고'), ('es', 'bolso,'), ('ko', '가방은 앞으로 메라는 것이었다.')],
  '나': [('ko', '발레는 자기 눈 밑을 손가락으로 끌어내리며 말했다. 오호, 눈. 눈 뜨고 조심하라는 뜻이었다. 까르떼리스따스는 몰랐다. 하지만 발레가 가방을 앞으로 돌려 메는 걸 보고 알았다. 람블라에 소매치기가 많다는 말이었다. 그리고 볼소, 가방은 앞으로 메라는 것이었다.')],
  '다': [('ko', '발레는 자기 눈 밑을 손가락으로 끌어내리며 말했다.'), ('es', 'ojo.'), ('ko', '눈이라는 말이었다. 눈 뜨고 조심하라는 뜻이었다.'), ('es', 'carteristas.'),
        ('ko', '이 말은 몰랐다. 하지만 발레가 가방을 앞으로 돌려 메는 걸 보고 알았다. 람블라에 소매치기가 많다는 말이었다. 그리고 가방은 앞으로 메라는 것이었다.'),
        ('es', 'bolso.'), ('ko', '가방이라는 말이었다.')]}}
def strip(pcm, th=300):
    a = array('h', pcm); i = next((k for k, v in enumerate(a) if abs(v) > th), 0); j = next((k for k in range(len(a) - 1, -1, -1) if abs(a[k]) > th), len(a) - 1)
    return a[max(0, i - int(R * 0.02)):min(len(a), j + int(R * 0.06))].tobytes()
sil = lambda s: b'\0\0' * int(R * s)
log = []
for name, vs in P.items():
    for v, ps in vs.items():
        buf = bytearray()
        for k, (l, t) in enumerate(ps):
            pcm, m = V.make(KO if l == 'ko' else ES, 'narr1' if l == 'ko' else 'yunha', t, l)
            if l == 'ko': pcm = V.speed(pcm, 1.08)
            pcm = V.fade(strip(pcm))
            if k: buf += sil(0.4 if ps[k - 1][1].rstrip()[-1] in '.?!…' else 0.1)
            buf += pcm
            log.append(dict(name=name, v=v, n=k + 1, lang=l, text=t, heard=m.get('heard'), score=m.get('score'), sec=m.get('sec'), expect=m.get('expect'), mode=m.get('mode'), seed=m.get('seed'), key=m.get('key'), ok=m.get('pass')))
            print(name, v, k + 1, l, m.get('score'), m.get('heard'), flush=True)
        f = f'{OUT}/{name}_{v}.wav'
        w = wave.open(f, 'w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(bytes(buf)); w.close()
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur=0.6', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '160k', f[:-4] + '.mp3'], check=True)
json.dump(log, open(f'{OUT}/log.json', 'w'), ensure_ascii=False, indent=1)
V.release_workers()
