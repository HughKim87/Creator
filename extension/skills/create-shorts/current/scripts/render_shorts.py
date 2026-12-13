"""Render reviewed editorial decisions. No upload or network calls."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from shorts_review import (read_manifest, eligible, inside, digest, edit_id,
                           duration, check_preview, probe, number, source_id)


def timestamp(seconds):
    mins, cs = divmod(round(seconds * 100), 6000)
    hours, mins = divmod(mins, 60)
    return f'{hours}:{mins:02}:{cs//100:02}.{cs%100:02}'


def subtitles(c, row):
    lines = ["""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Malgun Gothic,78,&H0083CEF0,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,8,48,48,120,1
Style: Speech,Malgun Gothic,66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,1,2,54,54,250,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]

    def event(start, end, style, text, focus=''):
        text = text.replace('\\', '＼').replace('{', '｛').replace('}', '｝').replace('\r','').replace('\n',r'\N')
        if focus and focus in text:
            text = text.replace(focus, r'{\c&H83CEF0&}' + focus + r'{\r}', 1)
        lines.append(f'Dialogue: 0,{timestamp(start)},{timestamp(end)},{style},,0,0,0,,{text}')

    event(0, duration(c), 'Title', c['title'])
    replacements = {v['id']: v['replacement'].strip() for v in (row or {}).get('confirmations', [])}
    cues = [dict(v) for v in c.get('captions', [])]
    for issue in c.get('uncertain', []):
        hits = [v for v in cues if all(v[k] == issue[k] for k in ('start','end','text'))]
        if len(hits) != 1:
            raise ValueError('One exact caption required per issue')
        replacement = replacements[issue['id']]
        hits[0]['text'] = '' if replacement == '[자막 생략]' else replacement
    for cue in cues:
        if cue['text']:
            event(cue['start'], cue['end'], 'Speech', cue['text'], cue.get('focus'))
    return '\n'.join(lines) + '\n'


def render(data, root, c, row):
    if not all(isinstance(c.get(k), str) and c[k].strip() for k in ('upload_title','description','hashtags','effect')):
        raise ValueError('Missing upload text or expected effect')
    if not c.get('captions') and c.get('no_speech') is not True:
        raise ValueError('Supply timed speech or explicitly verify no speech')
    out = inside(root, 'final/' + c['id'] + '-' + c['revision'] + '.mp4')
    receipt = inside(root, c['file'] + '.final.json')
    ass = subtitles(c, row)
    if receipt.exists():
        prev = json.loads(receipt.read_text(encoding='utf-8'))
        if (prev['edit'] == edit_id(c) and prev['file'] == out.relative_to(root).as_posix()
                and prev['sha256'] == digest(out) and prev['subtitles'] == ass):
            print('REUSED', out)
            return
        raise ValueError('Edit changed. Use a fresh revision and preview path')
    if out.exists():
        raise ValueError('Output exists. Use a fresh revision')
    original = source_id(data)
    out.parent.mkdir(parents=True, exist_ok=True)
    args = ['ffmpeg', '-nostdin', '-v', 'error', '-n']
    filters = []
    for i, p in enumerate(c['parts']):
        length = p['end'] - p['start']
        args += ['-ss', str(p['start']), '-t', str(length), '-i', data['source']]
        filters += [f'[{i}:v]trim=duration={length},setpts=PTS-STARTPTS,scale=1080:1250:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1080:1250:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}]',
                    f'[{i}:a]atrim=duration={length},asetpts=PTS-STARTPTS,aresample=48000[a{i}]']
    inputs = ''.join(f'[v{i}][a{i}]' for i in range(len(c['parts'])))
    filters.append(inputs + f'concat=n={len(c["parts"])}:v=1:a=1[base][audio]')
    current = 'base'
    for i, z in enumerate(c.get('zooms', [])):
        a,b = number(z['start']),number(z['end'])
        if not 0 <= a < b <= duration(c):
            raise ValueError('Invalid zoom')
        filters += [f'[{current}]split=2[bg{i}][fg{i}]',
                    f'[fg{i}]scale=1188:1376,crop=1080:1250[zoom{i}]',
                    f"[bg{i}][zoom{i}]overlay=enable='gte(t,{a})*lt(t,{b})'[mix{i}]"]
        current = f'mix{i}'
    filters.append(f'[{current}]pad=1080:1920:0:335:color=0x10141c,ass=overlay.ass,format=yuv420p[v]')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        (Path(tmp)/'overlay.ass').write_text(ass, encoding='utf-8')
        path = Path(tmp)/'output.mp4'
        subprocess.run(args + ['-filter_complex_threads','2','-filter_complex',';'.join(filters),
            '-map','[v]','-map','[audio]','-c:v','libx264','-threads','3','-preset','veryfast',
            '-crf','18','-c:a','aac','-b:a','192k','-movflags','+faststart',str(path)], cwd=tmp, check=True)
        check_preview(path, c)
        video = next(s for s in probe(path)['streams'] if s['codec_type']=='video')
        if (video['width'], video['height'], video.get('sample_aspect_ratio')) != (1080,1920,'1:1'):
            raise ValueError('Incorrect display geometry')
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
        if source_id(data) != original:
            raise ValueError('Source changed while rendering')
        path.rename(out)
    with receipt.open('x',encoding='utf-8') as f:
        json.dump(dict(file=out.relative_to(root).as_posix(), edit=edit_id(c), sha256=digest(out),
                       subtitles=ass),f,ensure_ascii=False)
    print('RENDERED', out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('manifest')
    parser.add_argument('--root', required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--auto', action='store_true')
    group.add_argument('--selection', type=Path)
    args = parser.parse_args()
    data = read_manifest(args.manifest)
    root = args.root.resolve()
    selection = json.loads(args.selection.read_text(encoding='utf-8-sig')) if args.selection else None
    ready = list(eligible(data, root, selection))
    if not ready:
        raise SystemExit('No eligible clips')
    for clip, row in ready:
        render(data, root, clip, row)
