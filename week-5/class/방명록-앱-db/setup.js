// 처음 한 번 실행: npm run setup → 표를 만들고, 비어 있으면 예시 글을 넣는다
const fs = require('fs');
const path = require('path');
const pool = require('./db');

const SAMPLES = [ // 이름, 기분, 남긴 말, 공감, 몇 분 전
  ['여행자', '💚', '제주에서 인사드려요. 오늘 바다가 정말 예뻤습니다.', 9, 5 * 24 * 60],
  ['민트', '👏', '구경 잘 하고 갑니다. 다음 글도 기다릴게요.', 4, 2 * 24 * 60],
  ['초록이', '🌱', '저도 이번 주부터 뭔가 만들어 보기로 했어요. 같이 힘내요!', 15, 24 * 60],
  ['커피한잔', '☕', '지나가다 들렀는데 분위기가 참 편안하네요.\n다음에 커피 들고 또 올게요.', 7, 3 * 60],
  ['하늘', '🎉', '오픈 축하해요! 첫 방문 기념으로 한 줄 남기고 갑니다.', 12, 8],
];

async function main() {
  const client = await pool.connect();
  try {
    await client.query('begin');
    await client.query(fs.readFileSync(path.join(__dirname, 'schema.sql'), 'utf8'));
    const { rows } = await client.query('select count(*)::int as count from guestbook_entries');
    if (rows[0].count === 0) {
      for (const sample of SAMPLES) {
        await client.query(
          `insert into guestbook_entries (name, mood, message, base_likes, created_at)
           values ($1, $2, $3, $4, now() - $5 * interval '1 minute')`,
          sample,
        );
      }
    }
    await client.query('commit');
    console.log(rows[0].count === 0 ? `표를 만들고 예시 글 ${SAMPLES.length}개를 넣었어요.` : `이미 글이 ${rows[0].count}개 있어서 그대로 두었어요.`);
  } catch (err) {
    await client.query('rollback');
    throw err;
  } finally {
    client.release();
  }
}

main()
  .catch((err) => { console.error('준비 실패:', err.message); process.exitCode = 1; })
  .finally(() => pool.end());
