# 3주차 퀘스트 5 — My 미드저니 만들기 (AI 이미지 생성 앱)

백패킹하는 사진작가의 상상 사진관 **트레일 필름**을 만들었습니다.
촬영 메모(프롬프트)를 쓰고 필름과 렌즈를 고른 뒤 「📸 Imagine」을 누르면, AI가 사진을 그려 폴라로이드 앨범에 붙여 줍니다.
화면 → 내 서버 → AI API 순서로 동작하고, API 키는 서버만 압니다.

> 퀘스트 원문: <https://ruucm.notion.site/4317eb4baa8c81f8a7a7d6f87550fafe>

## 포인트 획득 근거

✅ 완료 · ⏳ 남은 일

| 항목 | 포인트 | 기준 | 근거 | 상태 |
|---|---:|---|---|:-:|
| 기본 완료 | 10pt | 제출물을 기한 내 제출 (다음 주 화요일 오후 11:59) | 아래 ├ 필수 제출물 4가지를 모두 넣고 2026-12-13에 GitHub [`week-3/q6-my-midjourney`](https://github.com/dslee4947-code/harbor.school_doo/tree/week-3/q6-my-midjourney/week-3/q6-my-midjourney) 브랜치로 Push (기한 전) | ✅ |
| ├ 앱 코드 | | `server.js`, `index.html`, `package.json` | [server.js](server.js) — `POST /api/imagine`, `GET /api/gallery` · [index.html](index.html) — 입력창, Imagine 버튼, 격자 갤러리 · [package.json](package.json) | ✅ |
| ├ 마음에 드는 그림 3장 + 프롬프트 | | `prompts.md` | [prompts.md](prompts.md) — 은하수 촬영(No.03), 오름 노을(No.07), 백두대간 지도 스케치(No.12) 3장과 전체 프롬프트, 고른 이유 | ✅ |
| ├ 갤러리 10장 이상 화면 스크린샷 | | 그림 10장 이상 | [screenshots/site-desktop.png](screenshots/site-desktop.png) — 앨범에 11장 (「11/36」 카운터) · [모바일](screenshots/site-mobile.png) | ✅ |
| └ 에이전트 대화 스크린샷 | | 최소 1장 | [chat-01-backpacking-theme.png](screenshots/chat-01-backpacking-theme.png), [chat-02-failed-to-fetch.png](screenshots/chat-02-failed-to-fetch.png) — 아래 [에이전트와 나눈 대화](#에이전트와-나눈-대화) | ✅ |
| 에이전트 활용 | 5pt | 에이전트와 2회 이상 대화하며 결과물을 개선한 흔적 | 1차: 「꿈그림 스튜디오」(보라색 일반 테마) → 2차: 「백패킹 하는 사진 작가 주제로 만들어줘」로 테마·버튼·앨범 디자인을 바꿈 ([chat-01](screenshots/chat-01-backpacking-theme.png)) → 3차: 앨범 화면을 찍다가 모바일 글자 겹침을 고침 → 4차: 「Failed to fetch」 원인을 묻고, 파일로 열면 안내가 뜨게 고침 ([chat-02](screenshots/chat-02-failed-to-fetch.png)). 아래 [만든 과정](#만든-과정) | ✅ |
| 창의성 | 5pt | 자기만의 개성이 담긴 결과물 (서비스 이름과 로고, 스타일 버튼, 갤러리 디자인 등) | 이름 「트레일 필름」과 산 능선 + 카메라 조리개 SVG 로고 (현상 중엔 조리개가 움직임) · 필름 버튼 7개 (35mm 필름, 골든아워, 은하수 장노출, 새벽 안개, 흑백 다큐, 드론 항공샷, 수채화 엽서) · 렌즈 버튼 4개 (광각 16mm, 표준 35mm, 망원 200mm, 매크로) · 컷 번호와 손글씨 메모가 붙은 폴라로이드 앨범 · 「01/36」 필름 한 롤 카운터 · 암실 붉은 빛으로 현상되는 로딩 카드 | ✅ |
| 공유 보너스 | 5pt | 단톡방에 결과물을 공유하고 다른 수강생 결과물에 리액션 | | ⏳ |

| 달성 수준 | 포인트 |
|---|---:|
| 기본 제출 | 10pt |
| 기본 + 활용/창의성 | 15~20pt |
| 올클리어 (전항목 달성) | 25pt |

남은 일: 강의실에 저장소 주소 등록 → 단톡방에 3장(No.03, No.07, No.12) 자랑하고 리액션하기

## 파일

| 파일 | 내용 |
|---|---|
| [index.html](index.html) | 화면. React + Tailwind 한 파일 (single-react-dev 스킬) |
| [server.js](server.js) | 내 서버. AI 이미지 API를 대신 불러 주고 그림을 저장함 (single-server-specialist 스킬) |
| [package.json](package.json) | 서버에 필요한 패키지 (express) |
| [prompts.md](prompts.md) | 마음에 드는 그림 3장과 프롬프트 |
| [images/](images/) | 찍은 사진 11장 (`img_002`~`img_012.jpg`)과 목록 [gallery.json](images/gallery.json) |
| [screenshots/](screenshots/) | 앨범 화면 캡처 (데스크톱 1280px, 모바일 375px), 에이전트 대화 캡처 |
| [.gitignore](.gitignore) | `.env`와 `node_modules`를 GitHub에 올리지 않게 함 |

## 필름 앨범

![트레일 필름 데스크톱 화면 — 앨범에 사진 11장](screenshots/site-desktop.png)

<details>
<summary>모바일 화면 (375px)</summary>

<img src="screenshots/site-mobile.png" alt="트레일 필름 모바일 화면" width="320">

</details>

| 컷 | 촬영 메모 | 필름 · 렌즈 |
|---|---|---|
| [No.02](images/img_002.jpg) | 지리산 능선 위 1인용 텐트, 해 뜨기 직전 발아래 운해 | 골든아워 · 광각 16mm |
| [No.03](images/img_003.jpg) | 삼각대를 세우고 은하수를 찍는 사진작가의 뒷모습 | 은하수 장노출 · 광각 16mm |
| [No.04](images/img_004.jpg) | 이끼 낀 계곡 징검다리를 건너는 배낭 멘 사진작가 | 35mm 필름 · 표준 35mm |
| [No.05](images/img_005.jpg) | 텐트 안에서 헤드랜턴을 켜고 필름을 갈아 끼우는 손 | 35mm 필름 · 매크로 |
| [No.06](images/img_006.jpg) | 새벽 안개 낀 억새 능선을 걷는 백패커 실루엣 | 새벽 안개 · 망원 200mm |
| [No.07](images/img_007.jpg) | 오름 위 노을, 카메라 화면을 확인하는 사진작가 | 골든아워 · 표준 35mm |
| [No.08](images/img_008.jpg) | 눈 덮인 겨울 산 비박, 작은 텐트와 발자국 | 흑백 다큐 · 광각 16mm |
| [No.09](images/img_009.jpg) | 바닷가 절벽 끝 잔디밭에 친 텐트 두 동과 파도 | 드론 항공샷 |
| [No.10](images/img_010.jpg) | 버너로 라면을 끓이는 캠프 사이트 | 35mm 필름 · 표준 35mm |
| [No.11](images/img_011.jpg) | 비 그친 아침 텐트 플라이에 맺힌 물방울 | 새벽 안개 · 매크로 |
| [No.12](images/img_012.jpg) | 백두대간 종주 지도 위 텐트와 카메라, 스케치북 한 페이지 | 수채화 엽서 |

한 장에 14~30초 걸렸습니다. 11장에 약 0.11달러가 들었습니다.
컷 번호가 No.02부터 시작하는 것은 첫 시험 그림(No.01, 한옥 마을)을 주제와 맞지 않아 지웠기 때문입니다.

## 앱 구조

```
화면 (index.html)  ──POST /api/imagine──▶  내 서버 (server.js)  ──FAL_KEY──▶  fal.ai Muse Image
      ▲                                          │
      └──────── GET /api/gallery ◀── images/ 폴더에 jpg 저장 + gallery.json
```

| 메서드 | 경로 | 보내는 것 | 받는 것 |
|---|---|---|---|
| POST | `/api/imagine` | `prompt`, `style`, `lens`, `styleText`, `aspect` | 새 그림 정보 (`src`, `fullPrompt` 등) |
| GET | `/api/gallery` | 없음 | 지금까지 만든 그림 목록 (최신이 앞) |
| DELETE | `/api/gallery/:id` | 없음 | 지운 그림 정보 |

- **키는 서버만 압니다.** `server.js`가 저장소 맨 위의 `.env`에서 `FAL_KEY`를 읽습니다. `index.html`에는 키가 없습니다.
- **API 키 이름:** 퀘스트에는 레시피 스킬의 `GEMINI_API_KEY`를 쓰라고 적혀 있습니다. 제 레시피 스킬은 fal.ai Muse Image(`FAL_KEY`)로 그림을 만들었기 때문에 같은 키를 썼습니다. 한 장에 약 0.01달러입니다.
- **실수로 여러 장 만들지 않게:** 그리는 동안에는 Imagine 버튼과 필름·렌즈 버튼을 누를 수 없습니다. 서버도 한 번에 한 장만 받습니다.
- **밖에서 볼 수 있는 파일:** 화면과 `images/` 폴더뿐입니다. `server.js`, `.env`, `node_modules`는 주소로 열어도 보이지 않습니다.

## 실행 방법

```powershell
cd week-3/q6-my-midjourney
npm install
node server.js
```

브라우저에서 <http://localhost:3000>을 엽니다. 저장소 맨 위 `.env`에 `FAL_KEY=...` 줄이 있어야 합니다.

## 에이전트와 나눈 대화

### 1. 「백패킹 하는 사진 작가 주제로 만들어줘」 → 트레일 필름으로 새 단장

처음 만든 「꿈그림 스튜디오」는 이름도 디자인도 평범했습니다. 그래서 「백패킹하는 사진작가」라는 주제를 정해 다시 만들어 달라고 요청했습니다.
Claude Code가 화면을 「트레일 필름」으로 바꾸고, 서버가 렌즈 정보도 받게 고쳤습니다. 그다음 내 서버(`/api/imagine`)로 테마 사진 11장을 한 장씩 만들었습니다.

![백패킹 사진작가 테마로 바꿔 달라는 요청과 새 화면](screenshots/chat-01-backpacking-theme.png)

### 2. 「이거 왜 오류 나는거야?」 → 파일로 열면 서버와 연결되지 않는다는 것을 알게 됨

`index.html`을 탐색기에서 더블클릭해 열었더니 「Failed to fetch」가 뜨고 앨범도 「00/36」으로 비어 있었습니다. 그래서 오류 화면을 캡처해 물어봤습니다.
Claude Code는 파일로 열면 화면만 뜨고 내 서버(`server.js`)와 연결되지 않는다고 설명했습니다. 그리고 파일로 열었을 때 「node server.js를 켜고 http://localhost:3000을 열어 주세요」라는 한국어 안내가 뜨도록 화면을 고쳤습니다.
(캡처 위쪽 앱 화면의 주소창에는 내 PC 폴더 경로가 보여서 가렸습니다.)

![Failed to fetch 오류를 물어보고 원인을 들은 대화](screenshots/chat-02-failed-to-fetch.png)

## 만든 과정

1. 노션 퀘스트 페이지를 Claude Code에게 읽혀서 미션과 포인트 기준을 정리했습니다.
2. 「시작해줘」라고 하자 Claude Code가 single-server-specialist 스킬로 `server.js`를, single-react-dev 스킬로 `index.html`을 만들었습니다.
3. 레시피 스킬에서 쓰던 fal.ai 키를 그대로 쓰기로 했습니다. 키는 `.env`에만 있고 서버가 읽습니다.
4. 처음 만든 서버는 폴더 전체를 내보내고 있어서, 화면과 `images/` 폴더만 보이게 고쳤습니다.
5. 「구름 위에 떠 있는 작은 한옥 마을, 해 질 녘」에 수채화 스타일로 첫 그림을 만들어 동작을 확인했습니다. 14초쯤 걸렸습니다.
6. 처음 앱은 이름도 디자인도 평범했습니다. 그래서 「백패킹 하는 사진 작가 주제로 만들어줘」라고 다시 요청했습니다.
7. Claude Code가 앱을 「트레일 필름」으로 바꿨습니다. 스타일 버튼은 필름·빛 버튼이 되고, 렌즈 버튼이 새로 생겼습니다. 갤러리는 폴라로이드 앨범으로, 로딩은 암실 현상 장면으로 바뀌었습니다. 서버도 렌즈 정보를 받아 저장하게 고쳤습니다.
8. 같은 주제로 11컷을 찍어 앨범을 채웠습니다. 주제와 맞지 않는 첫 한옥 그림은 지웠습니다.
9. 앨범을 보니 손글씨 메모가 너무 작아서 글자를 키웠습니다.
10. 「앨범 화면 찍어줘」라고 요청했습니다. 모바일 화면을 찍어 보니 좁은 카드에서 컷 번호와 필름 이름이 붙어 「No.1035mm 필름」처럼 보였습니다. 줄이 넘어가게 고친 뒤 데스크톱과 모바일 화면을 다시 찍었습니다.
11. `index.html`을 탐색기에서 더블클릭해 열었더니 「Failed to fetch」가 떴습니다. 파일로 열면 화면만 뜨고 내 서버와 연결되지 않기 때문이었습니다. `node server.js`를 켜고 `http://localhost:3000`으로 열어야 합니다. 같은 실수를 하면 바로 알 수 있게, 파일로 열었을 때 한국어 안내가 뜨도록 고쳤습니다.

## 배운 점

- 화면이 AI를 직접 부르지 않고 내 서버를 거치면, 키를 숨길 수 있고 한 번에 한 장만 만들게 막을 수도 있습니다.
- 스타일 버튼은 사실 프롬프트 뒤에 영어 문구를 붙이는 것뿐입니다. 그래도 그림 분위기가 크게 달라집니다.
- 주제를 하나로 정하니 버튼 이름, 로딩 문구, 갤러리 모양까지 한 이야기로 묶였습니다. 「사진작가」라는 주제 덕분에 스타일 버튼이 「필름 + 렌즈」 두 줄로 자연스럽게 나뉘었습니다.
- 렌즈 문구(광각, 망원, 매크로)만 바꿔도 같은 장소가 전혀 다른 거리감으로 나왔습니다.
