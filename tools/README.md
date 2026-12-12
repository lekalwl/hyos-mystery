# 운영 도구

- `merge-export.py EXPORT_DIR public` — 편집기 내보내기(content/ 폴더)를 사이트 콘텐츠에 합침. 이미지 WebP 변환, 움짤 GIF → 움직이는 WebP, 음악 압축·mp3 변환, 지운 파일 정리.
- `check-scripts.ts` — 모든 화의 대본·조사 대사를 실제 엔진으로 읽어 문제를 출력.
  `npx esbuild tools/check-scripts.ts --bundle --platform=node --outfile=/tmp/check.cjs && node /tmp/check.cjs` (저장소 루트에서)
- `make-artifact-page.py OUT.html` — `npm run build:artifact` 결과로 claude.ai 미리보기용 한 파일 페이지를 만듦.
