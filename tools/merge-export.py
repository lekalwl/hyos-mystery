"""Merge an editor export (content/ folder) into the repo's public/content.

- existing assets keep the repo's optimised file (same id), unless the export
  is partial and carries a new file for that id (replaced in the editor)
- new images -> WebP q88 (jpg backgrounds stay jpg, oversized ones shrunk to 1920 wide),
  animated GIF -> animated WebP, sprite/portrait `top` computed
- new music -> 128k mp3 if larger, cover art stripped; non-mp3 audio -> mp3
- assets removed in the editor are deleted from the repo
"""
import json, os, shutil, subprocess, sys
from PIL import Image, ImageOps

src_root, repo_root = sys.argv[1], sys.argv[2]
new = json.load(open(os.path.join(src_root, 'content/content.json')))
old = json.load(open(os.path.join(repo_root, 'content/content.json')))
old_by_id = {a['id']: a for a in old['assets']}
new_ids = {a['id'] for a in new['assets']}
partial = bool(new.pop('partial', False))
report = []


def alpha_top(img):
    if img.mode != 'RGBA':
        return None
    box = img.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    return round(box[1] / img.height, 4) if box else None


def in_zip(a):
    return bool(a.get('src')) and os.path.exists(os.path.join(src_root, a['src']))


for a in new['assets']:
    if partial and in_zip(a) and a['id'] in old_by_id:
        o = old_by_id[a['id']]
        if o.get('src') and os.path.exists(os.path.join(repo_root, o['src'])):
            os.remove(os.path.join(repo_root, o['src']))
        report.append(('replaced', a['kind'], a['name']))
    elif a['id'] in old_by_id and old_by_id[a['id']].get('src'):
        o = old_by_id[a['id']]
        for k in ('src', 'mime', 'top', 'width', 'height'):
            if k in o:
                a[k] = o[k]
        continue
    src = a.get('src')
    if not src or not in_zip(a):
        report.append(('NO FILE', a['kind'], a['name']))
        continue
    path = os.path.join(src_root, src)
    base, ext = os.path.splitext(src)
    ext = ext.lower()
    kind = a['kind']
    if kind in ('bgm', 'se'):
        dst_rel = base + '.mp3'
        dst = os.path.join(repo_root, dst_rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            br = int(float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=bit_rate', '-of', 'csv=p=0', path]).decode().strip()))
        except Exception:
            br = 0
        has_art = bool(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip())
        if ext != '.mp3' or (kind == 'bgm' and br > 140000):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-map', '0:a', '-map_metadata', '-1', '-codec:a', 'libmp3lame', '-b:a', '128k', dst], check=True)
        elif has_art:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-map', '0:a', '-map_metadata', '-1', '-c:a', 'copy', dst], check=True)
        else:
            shutil.copyfile(path, dst)
        a['src'] = dst_rel
        a['mime'] = 'audio/mpeg'
        report.append(('audio', kind, a['name'], os.path.getsize(path) // 1024, os.path.getsize(dst) // 1024))
        continue
    img = Image.open(path)
    img.load()
    if kind in ('sprite', 'portrait'):
        t = alpha_top(img)
        if t is not None:
            a['top'] = t
    a['width'], a['height'] = img.width, img.height
    if ext == '.gif' and getattr(img, 'is_animated', False):
        frames, durs = [], []
        for i in range(img.n_frames):
            img.seek(i)
            frames.append(img.convert('RGBA'))
            durs.append(img.info.get('duration', 40))
        dst_rel = base + '.webp'
        os.makedirs(os.path.dirname(os.path.join(repo_root, dst_rel)), exist_ok=True)
        frames[0].save(os.path.join(repo_root, dst_rel), 'WEBP', save_all=True, append_images=frames[1:], duration=durs,
                       loop=img.info.get('loop', 0), quality=82, method=4)
        a['mime'] = 'image/webp'
    elif getattr(img, 'is_animated', False) or ext == '.gif':
        dst_rel = src
        os.makedirs(os.path.dirname(os.path.join(repo_root, dst_rel)), exist_ok=True)
        shutil.copyfile(path, os.path.join(repo_root, dst_rel))
    elif ext in ('.jpg', '.jpeg'):
        dst_rel = src
        os.makedirs(os.path.dirname(os.path.join(repo_root, dst_rel)), exist_ok=True)
        if kind == 'bg' and img.width > 2400:
            im = ImageOps.exif_transpose(img).convert('RGB')
            h = round(im.height * 1920 / im.width)
            im.resize((1920, h), Image.LANCZOS).save(os.path.join(repo_root, dst_rel), 'JPEG', quality=85, optimize=True, progressive=True)
            a['width'], a['height'] = 1920, h
        else:
            shutil.copyfile(path, os.path.join(repo_root, dst_rel))
    else:
        dst_rel = base + '.webp'
        os.makedirs(os.path.dirname(os.path.join(repo_root, dst_rel)), exist_ok=True)
        img.save(os.path.join(repo_root, dst_rel), 'WEBP', quality=88, method=6)
        a['mime'] = 'image/webp'
    a['src'] = dst_rel
    report.append(('image', kind, a['name'], os.path.getsize(path) // 1024, os.path.getsize(os.path.join(repo_root, dst_rel)) // 1024))

for a in old['assets']:
    if a['id'] not in new_ids and a.get('src'):
        p = os.path.join(repo_root, a['src'])
        if os.path.exists(p):
            os.remove(p)
            report.append(('deleted', a['kind'], a['name']))

json.dump(new, open(os.path.join(repo_root, 'content/content.json'), 'w'), ensure_ascii=False, indent=1)
for r in report:
    print(*r)
print('missing files:', [a['src'] for a in new['assets'] if a.get('src') and not os.path.exists(os.path.join(repo_root, a['src']))])
