# Week 3

## 레시피 스킬 — 이미지 포함 레시피를 계속 만들기

닭다리살 덮밥처럼 레시피를 자주 새로 만들 예정이라, Week 1~2에서 손으로 하던 순서를 **스킬 하나**로 묶었다.

- 스킬 폴더: [recipe/](recipe/)
  - [SKILL.md](recipe/SKILL.md) — Claude가 따르는 작업 순서
  - [scripts/muse_generate.py](recipe/scripts/muse_generate.py) — 이미지 프롬프트 파일을 읽어 fal.ai Muse Image로 사진을 만드는 스크립트 (Week 2 수업에서 만든 것)

### 스킬이 하는 일

| 순서 | 하는 일 | 만들어지는 파일 |
|---|---|---|
| 1 | 레시피 본문 쓰기 (재료·재료비·단계·팁, 합계는 python으로 계산) | `<요리명>_레시피.md` |
| 2 | 대표 + 단계별 사진 프롬프트를 영어로 쓰기 | `<요리명>_이미지프롬프트.md` |
| 3 | fal.ai Muse Image로 사진 만들기 (한 장 약 $0.01) | `<요리명>_AI.jpg`, `레시피_단계이미지/<요리명>/stepN.jpg` |
| 4 | (요청할 때만) 인스타그램 스타일 HTML | `<요리명>_레시피.html` |

### 쓰는 법

1. fal.ai API 키를 환경변수로 한 번만 등록해 둔다 (키는 파일·채팅에 적지 않는다).
   ```powershell
   [Environment]::SetEnvironmentVariable("FAL_KEY", "<내 키>", "User")
   ```
2. Claude에게 말로 요청한다.
   > week-3/recipe 스킬로 닭다리살 덮밥 레시피 이미지까지 만들어줘

   이 저장소에서는 `.claude/skills/recipe/`에도 복사해 두어서 `/recipe 닭다리살 덮밥`처럼 불러도 된다 (새 세션부터 인식). 스킬을 고치면 두 곳을 같이 고친다.

### Week 1~2와 달라진 점

| | Week 1~2 | Week 3 스킬 |
|---|---|---|
| 순서 | 매번 대화로 설명 | SKILL.md에 고정 |
| 사진 | ChatGPT에서 만들어 PNG→JPG 변환 | 스크립트가 fal.ai로 바로 JPG 저장 |
| 검사 | 눈으로 확인 | 시간 합계·재료 누락·재료비 합계·사진과 단계 일치를 순서대로 확인 |
