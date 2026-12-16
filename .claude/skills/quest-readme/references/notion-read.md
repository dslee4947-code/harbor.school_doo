# 노션 공개 페이지 읽는 요령

노션 공개 페이지(`*.notion.site`)는 자바스크립트로 그려지고, 화면에 보이는 블록만 만들어 둔다. 그래서 웹 페이지를 한 번 가져오거나 본문 글자를 한 번만 읽으면 **중간 블록(미션 3~5단계, 제출물 제목 등)이 빠진다.** 실제로 처음 읽었을 때 미션 1~2단계와 포인트 표만 보이고 3~5단계가 통째로 빠진 적이 있다.

## 브라우저 도구가 있을 때

1. 페이지를 연다.
2. 아래 스크립트를 페이지에서 실행한다. 조금씩 스크롤하면서 처음 보는 블록을 모아, 위에서부터 순서대로 글자를 돌려준다.

```js
const s = document.querySelector('.notion-frame .notion-scroller') || document.scrollingElement;
s.scrollTop = 0;
await new Promise(r => setTimeout(r, 600));
const seen = new Set(), out = [];
for (let i = 0; i < 40; i++) {
  document.querySelectorAll('main [data-block-id]').forEach(b => {
    const id = b.dataset.blockId;
    if (!seen.has(id) && !b.querySelector('[data-block-id]')) {
      seen.add(id);
      out.push(b.innerText.trim());
    }
  });
  s.scrollTop += 300;
  await new Promise(r => setTimeout(r, 350));
}
out.filter(Boolean).join('\n');
```

3. 결과 끝부분이 "팁"이나 마지막 문단까지 왔는지 확인한다. 아니면 반복 횟수(40)를 늘려 다시 실행한다.
4. 미션 번호가 1, 2, 3…으로 빠짐없이 이어지는지 확인한다.

## 브라우저 도구가 없을 때

사용자에게 노션 페이지 내용을 복사해 붙여 넣거나, 포인트 기준·제출물 부분을 캡처해 달라고 한다.

## 기한 표기

노션은 기한을 "Next Tuesday"처럼 상대 날짜로 보여 줄 때가 있다. 오늘 날짜로 실제 날짜를 계산해 적되, 추정이면 "(추정)"이라고 붙인다.
