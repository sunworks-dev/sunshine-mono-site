# sunshine-mono-site

Sunshine Mono(햇살코드) 폰트 소개 사이트예요. 예정 주소는 [font.sunw.kr](https://font.sunw.kr/)이에요.

## 구성

프레임워크와 빌드 없이 `public/` 아래 HTML·CSS·JavaScript만 써요.

- `public/index.html`: 문구와 구조
- `public/styles.css`: 시각 규칙과 `@font-face`
- `public/app.js`: 써 보기 조작(크기·굵기·배경·리거처)과 설정 복사
- `public/fonts/`: 직접 호스팅하는 웹폰트(WOFF2), `NOTICE.txt`, OFL 라이선스(`licenses/`)
- `public/overlays/`: 고친 기록의 겹침 그림(SVG). `scripts/build-overlays.py`가 만들어요.

## 로컬 실행

```sh
python3 -m http.server 4323 --bind 127.0.0.1 --directory public
```

`http://localhost:4323`에서 확인해요.

## 폰트 갱신

폰트 저장소(`bryannamd/sunshine-mono`)에서 새 버전을 빌드한 뒤 아래 파일을 복사해요. `X.Y.Z`는 새 버전이에요.

```sh
SRC=../../../../tools/SunshineMono/fonts/releases/X.Y.Z
cp $SRC/NOTICE.txt public/fonts/
cp $SRC/licenses/*.txt public/fonts/licenses/
python3 scripts/subset-fonts.py $SRC   # fonttools, brotli 필요
```

`subset-fonts.py`는 TTF를 굵기마다 두 조각으로 나누고 `public/fonts/sunshine-mono.css`를 다시 써요.

- `*-core.woff2`: 영문·자주 쓰는 기호·자모·한글 2,350자(KS X 1001). 첫 로딩은 이것만 받아요.
- `*-ext.woff2`: 나머지 모든 글자. `unicode-range` 덕분에 그 글자가 화면에 나올 때만 받아요.

그다음 `public/index.html`에서 아래를 고쳐요.

1. 첫 화면의 버전 표기와 내려받기 링크
2. 특징 문구의 수치(릴리스 노트 기준)
3. 버전 이력에 새 항목

OFL 조건에 따라 웹폰트와 라이선스 파일을 함께 배포해요. 라이선스 파일이 새 버전에서 늘거나 바뀌면 `index.html`의 라이선스 링크도 맞춰요.

## 겹침 그림 다시 만들기

고친 기록의 그림은 버전별 실제 폰트 윤곽을 겹친 SVG예요. 이전 버전은 점선, 이후 버전은 노랑 채움이고, 두 윤곽의 차이 영역에 주홍 원을 그려요.

```sh
# fontTools, uharfbuzz, skia-pathops 필요(폰트 저장소의 .venv에 있음)
../../../../tools/SunshineMono/.venv/bin/python scripts/build-overlays.py ../../../../tools/SunshineMono
```

그림에 쓰는 글자, 버전, alt 문구는 스크립트 위쪽 `FIGS`에 있어요. alt는 `docs/copy-v2.md`와 같게 맞춰요. 그림 크기가 바뀌면 `index.html`의 `width`·`height`·`max-width`도 고쳐요.

## 배포와 도메인

- `main`에 푸시하면 GitHub Actions가 `wrangler pages deploy`로 `public/`을 Cloudflare Pages(`sunshine-mono-site` 프로젝트)에 배포해요.
- 저장소 secret `CLOUDFLARE_API_TOKEN`(Pages 편집 권한만)과 `CLOUDFLARE_ACCOUNT_ID`가 필요해요. 없으면 배포 단계를 건너뛰고 경고만 남겨요.
- 주소는 `https://font.sunw.kr/`이에요. `sunw.kr` DNS는 Cloudflare에서 관리하고, `font`는 Pages 커스텀 도메인이에요.
