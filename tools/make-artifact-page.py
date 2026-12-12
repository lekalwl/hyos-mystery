"""Build the one-file preview page for the claude.ai artifact from `npm run build:artifact` output.
Usage: python3 tools/make-artifact-page.py OUT.html   (run from the repo root after build:artifact)"""
import glob, sys
HEAD = ('\n<title>Grayhaven</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500'
        '&family=Cormorant+SC:wght@500;600;700&family=Nanum+Myeongjo:wght@400;700&family=Nanum+Pen+Script&display=swap">\n')
css = ''.join(open(p, encoding='utf-8').read() for p in sorted(glob.glob('dist/assets/*.css')))
js = [open(p, encoding='utf-8').read() for p in glob.glob('dist/assets/*.js')]
assert len(js) == 1, 'run `npm run build:artifact` first (expects a single JS bundle)'
out = HEAD + '<style>' + css + '</style>\n<div id="root"></div>\n<script type="module">' + js[0].replace('</script', '<\\/script') + '</script>\n'
open(sys.argv[1], 'w', encoding='utf-8').write(out)
print(len(out), 'bytes ->', sys.argv[1])
