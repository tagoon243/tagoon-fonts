# Tagoon Gothic 1.001

2026년 12월 2일 채택한 **Tagoon B4 AE R 0.106**의 정식판이에요(첫 정식판은 1.000). B4의 한영 비례와 자폭, ㅏ의 짧은 가로획 끝 곡선, ㅐ의 양쪽 위 안 모서리 곡선을 사용합니다. 다섯 굵기 각각 현대 한글 완성형 11,172자를 포함해 총 14,336개 유니코드 문자에 매핑됩니다.

**1.001(2026년 12월 5일)**: 글자 모양과 너비는 1.000과 같아요. 원본 프리텐다드가 획을 겹친 윤곽으로 그리고 있어서, 글자를 외곽선만 그리면(웹의 `-webkit-text-stroke` 등) 겹친 자리에 안쪽 선이 보였어요. 1.001은 빌드할 때 겹친 윤곽을 하나로 합쳐서 외곽선이 깨끗하게 나와요. 채운 글자는 1.000과 똑같이 보여요.

| 굵기 | CSS 값 | OpenType PostScript 이름 |
| --- | ---: | --- |
| Regular | 400 | `TagoonGothic-Regular` |
| Medium | 500 | `TagoonGothic-Medium` |
| SemiBold | 600 | `TagoonGothic-SemiBold` |
| Bold | 700 | `TagoonGothic-Bold` |
| ExtraBold | 800 | `TagoonGothic-ExtraBold` |

## 설치와 사용

- **macOS**에서는 `ttf/`의 필요한 TTF를 열고 서체 관리자에서 설치하세요. **Windows**에서는 TTF를 우클릭해 설치할 수 있어요. 설치 후 열려 있던 편집 앱을 다시 실행하세요.
- **PowerPoint** 등의 글꼴 메뉴에서는 `Tagoon Gothic`을 찾으세요. 앱에 따라 `Tagoon Gothic Medium`, `Tagoon Gothic SemiBold`, `Tagoon Gothic ExtraBold`가 별도로 표시될 수 있어요. 강의 제목은 Bold나 ExtraBold, 본문은 Regular부터 확인할 수 있어요.
- **웹**에서는 `web/` 안의 CSS와 WOFF2를 같은 경로에 두고 아래처럼 연결하세요. 글꼴과 함께 `OFL.txt`도 배포하세요.

```html
<link rel="stylesheet" href="/fonts/tagoon-gothic/tagoon-gothic.css">
<style>
  .lecture-title {
    font-family: "Tagoon Gothic", sans-serif;
    font-weight: 700;
    font-synthesis: none;
    word-break: keep-all;
    overflow-wrap: anywhere;
    text-wrap: balance;
  }
</style>
```

`text-wrap: balance`는 좁은 화면에서 두 줄 제목의 길이를 맞추는 데 쓰는 설정이에요. Chrome의 320px 시험 화면에서 Bold 제목 `AI에게 일을 맡기는 법`은 `AI에게 일을` / `맡기는 법`으로 나뉘었어요.

## 원본과 재현

이 글꼴은 Pretendard Variable **v1.3.9**를 수정한 파생 글꼴입니다. 프리텐다드 원저작자는 **Kil Hyung-jin(길형진)**입니다. 원저작권, 예약 글꼴 이름 및 SIL Open Font License 1.1 전문은 [OFL.txt](OFL.txt)에 있습니다. [Pretendard v1.3.9 원본 배포판](https://github.com/orioncactus/pretendard/releases/tag/v1.3.9)

`source/PretendardVariable.ttf`는 원본 배포 ZIP의 `public/variable/PretendardVariable.ttf`입니다. 빌드 시 SHA-256을 확인합니다. `build.py`는 각 굵기의 원본 축 값을 고정한 뒤 채택된 한영 비례와 ㅏ·ㅐ 곡선을 적용하고, 버전 및 이름을 설정해 TTF와 WOFF2를 생성합니다.

이 README가 있는 폴더에서 Python 3.12로 실행하세요. 필요한 Python 패키지를 설치한 뒤에는 폰트 빌드와 검수를 오프라인에서 실행할 수 있습니다.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
```

결과는 같은 폴더의 `TagoonGothic-1.001.zip`에 저장됩니다. 다른 곳에 만들려면 `build.py --output /path/TagoonGothic-1.001.zip`을 사용하세요. 이 ZIP을 풀어도 같은 소스와 안내로 다시 빌드할 수 있습니다.

채택 시안과 대조하려면 HarfBuzz의 `hb-shape`를 설치하고 아래 명령을 실행하세요. 이 상대 경로는 디자인 킷의 `서체/Tagoon`에서 사용할 때의 예입니다.

```sh
.venv/bin/python verify.py '../../시안/tagoon_서체/TagoonB4-AE-R-Samples.zip'
```
