# Tagoon Pen Balance 1.101

**Tagoon Pen Balance**의 네 굵기를 한 패밀리로 묶은 정식판입니다. Regular는 **Balance 0.304**, Thin·SemiBold·Bold는 **굵기 시안 0.101**의 윤곽과 조판을 사용해요.

1.101에서는 네 굵기의 OpenType 문서 포함 설정을 설치 가능한 임베딩(`fsType=0`)으로 맞췄습니다. 1.100에서 사용한 글자 윤곽과 조판을 그대로 사용해요.

| 굵기 | CSS | 설치용 TTF |
| --- | ---: | --- |
| Thin | 100 | [TagoonPenBalance-Thin.ttf](ttf/TagoonPenBalance-Thin.ttf) |
| Regular | 400 | [TagoonPenBalance-Regular.ttf](ttf/TagoonPenBalance-Regular.ttf) |
| SemiBold | 600 | [TagoonPenBalance-SemiBold.ttf](ttf/TagoonPenBalance-SemiBold.ttf) |
| Bold | 700 | [TagoonPenBalance-Bold.ttf](ttf/TagoonPenBalance-Bold.ttf) |

[네 굵기 비교 견본](web/specimen.html)

## 설치와 사용

- **macOS**에서 필요한 TTF를 열고 서체 관리자에서 설치하세요. **Windows**에서는 TTF를 우클릭해 설치할 수 있어요. 기존 Regular나 0.304 시안은 같은 이름의 정식판으로 교체하세요. 기존에 설치한 굵기 시안은 `Tagoon Pen Balance Sample`이라는 이름으로 구분돼요.
- 설치한 뒤 편집 앱을 다시 열어 **Tagoon Pen Balance**를 선택하세요. 일부 앱에서는 Thin과 SemiBold를 **Tagoon Pen Balance Thin**, **Tagoon Pen Balance SemiBold**로 따로 표시할 수 있어요.
- **PowerPoint** 편집본을 공유할 때는 저장 옵션에서 글꼴을 포함하고 모든 문자를 포함하도록 선택하세요. 포함된 글꼴을 지원하는 환경에서 편집할 수 있어요. 대상 앱에서 글꼴을 포함하거나 읽을 수 없다면 편집하는 기기에 TTF를 설치하세요. [Microsoft 글꼴 포함 안내](https://support.microsoft.com/en-us/office/fonts/benefits-of-embedding-custom-fonts)
- **웹**에서는 [CSS](web/tagoon-pen-balance.css)와 네 WOFF2를 같은 경로에 놓으세요. [OFL.txt](OFL.txt)도 글꼴과 함께 배포하세요.

```html
<link rel="stylesheet" href="/fonts/tagoon-pen-balance/tagoon-pen-balance.css">
<style>
  .note {
    font-family: "Tagoon Pen Balance", sans-serif;
    font-weight: 400;
    font-synthesis: none;
    word-break: keep-all;
    overflow-wrap: anywhere;
  }
  .note-title { font-weight: 600; }
</style>
```

## 출처와 수정 사항

**나눔바른펜 Regular 1.000**(2014-09-17 빌드)을 바탕으로 수정했습니다. 원저작권은 원본 TTF의 NHN Corporation © 2014 고지와 네이버의 나눔글꼴 저작권·예약명 고지를 따릅니다. 원본 서체 디자인은 YoonDesign Inc.입니다. 두 고지와 **SIL Open Font License 1.1** 전문을 [OFL.txt](OFL.txt)와 각 릴리스 글꼴의 OpenType 이름 레코드에 넣었습니다. [네이버 나눔바른펜 TTF](https://hangeul.pstatic.net/hangeul_static/webfont/NanumBarunpen/NanumBarunpenR.ttf) · [네이버 라이선스 안내](https://help.naver.com/service/30016/contents/18088?lang=ko&osType=PC) · [SIL OFL 1.1](https://openfontlicense.org/open-font-license-official-text/)

Gaegu는 ㅎ·ㅏ의 획과 한글 비례를 눈으로 참고한 서체입니다. 생성 코드의 글리프 입력은 나눔바른펜 TTF 한 파일입니다. [Gaegu](https://github.com/google/fonts/tree/main/ofl/gaegu)

1. **Pen Soft**에서 ㅏ의 가로획 끝을 살짝 올리고 ㅎ의 윗획을 짧게 다듬었습니다. 현대 한글 1,092자에 적용했습니다.
2. **Pen Air**에서 현대 한글 11,172자의 외곽을 가로 1.054배, 세로 0.895배로 조정하고 전진 폭을 약 9.5% 늘렸습니다. 수정한 한글의 개별 TrueType 힌트는 시안 제작 때 제거했습니다.
3. **Pen Open**에서 같은 초성과 중성의 ㄴ 받침 글자를 바탕으로 받침 없는 399자의 세로 높이 비교 형태를 만들었습니다.
4. **Pen Balance**에서 비교 형태를 참고해 Air의 받침 없는 글자 342자가 차지하는 세로 높이를 줄였습니다. ㅗ·ㅛ·ㅡ 계열 57자는 Air의 높이를 사용합니다. 이 단계는 기존 외곽의 세로 좌표에만 적용했습니다.

5. **굵기 시안 0.101**의 Thin은 Regular 윤곽을 최대 14단위 안쪽으로, SemiBold는 최대 11단위, Bold는 최대 21단위 바깥으로 옮겼어요. 복잡한 글자의 획이나 안쪽 공간을 보존하기 위해 글리프마다 이동 폭을 조정했고, 안정적으로 바꾸기 어려운 곳에는 Regular 윤곽을 사용했어요. 자폭과 커닝은 같습니다.

Regular의 윤곽과 조판은 Pencil의 잔질감과 Touch의 빗획 굵기 변화를 시험하기 전 채택 TTF 0.304를 기준으로 해요. 네 굵기가 글리프 18,356개와 유니코드 매핑 17,616개를 공유합니다. 현대 한글 완성형 11,172자, 한글 호환 자모, 기본 라틴, 기존 숫자·기호·가나·일부 한자를 포함합니다. U+1100–U+11FF의 한글 결합 자모에 대한 직접 매핑은 없습니다.

## 다시 빌드하기

ZIP을 풀거나 저장소에서 이 폴더를 열어 아래 명령을 실행하세요. Python 3.12.13과 고정된 패키지 버전으로 검수했습니다. 패키지 설치 뒤 글꼴 생성에는 인터넷 연결이 필요 없어요.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
```

* `source/NanumBarunpenR.ttf`는 실제 제작에 사용한 원본입니다. 빌드 때 원본의 SHA-256을 확인합니다.
* `ttf/`, `web/`과 `TagoonPenBalance-1.101.zip`에 결과가 나옵니다. 다른 폴더에 만들려면 `build.py --output-dir /path/to/output`을 사용하세요. ZIP 안에도 원본, 생성 코드, 사용 안내와 라이선스가 들어 있습니다.
* `verify.py`는 Regular 0.304 채택 ZIP과 굵기 0.101 채택 ZIP을 릴리스와 대조합니다. HarfBuzz의 `hb-shape`를 설치한 뒤 아래처럼 실행하세요. 상대 경로는 디자인 킷의 `서체/TagoonPenBalance` 기준입니다.

```sh
.venv/bin/python verify.py '../../시안/tagoon_서체/TagoonPenBalance-Sample.zip' \
  '../../시안/tagoon_서체/TagoonPenBalance-Weights/TagoonPenBalance-Weights-Samples.zip'
```
