// 할 일 앱 서버: 화면(index.html) → /api/todos → Supabase Postgres
const express = require('express');
const path = require('path');
const { Pool } = require('pg');

// DATABASE_URL 찾는 순서: 환경변수 → todo-app/.env → 저장소 맨 위 .env (먼저 찾은 값을 쓴다)
for (const file of ['.env', '../../.env']) {
  try {
    process.loadEnvFile(path.join(__dirname, file));
  } catch {
    // 파일이 없으면 넘어간다 (Vercel에서는 환경변수를 쓴다)
  }
}

const app = express();
const PORT = process.env.PORT || 3020;
const MAX_TEXT = 200;
const MAX_TODOS = 500;
const COLUMNS = 'id, text, done';

// ── DB ───────────────────────────────────────
let db = null;
let ready = null;

function connect() {
  const url = (process.env.DATABASE_URL || '').trim();
  if (!url || url.includes('[YOUR-')) {
    throw Object.assign(new Error('DATABASE_URL 없음'), { status: 503, publicMessage: 'DB 주소가 아직 설정되지 않았어요.' });
  }
  // Supabase 풀러는 자체 인증서를 써서, 암호화는 하되 인증기관 검사는 하지 않는다
  const pool = new Pool({ connectionString: url, ssl: { rejectUnauthorized: false }, max: 3, connectionTimeoutMillis: 8000 });
  pool.on('error', (err) => console.error('DB 연결 끊김:', err.message));
  return pool;
}

async function query(sql, params) {
  db = db || connect();
  ready = ready || createTable().catch((err) => {
    ready = null; // 다음 요청에서 다시 시도한다
    throw err;
  });
  await ready;
  return (await db.query(sql, params)).rows;
}

async function createTable() {
  await db.query(`create table if not exists todos (
    id bigint generated always as identity primary key,
    text text not null check (char_length(text) between 1 and ${MAX_TEXT}),
    done boolean not null default false,
    created_at timestamptz not null default now()
  )`);
  // Supabase의 공개 API로는 읽고 쓸 수 없게 막는다 (이 서버는 테이블 주인이라 영향 없음)
  await db.query('alter table todos enable row level security');
}

const toTodo = (row) => ({ id: Number(row.id), text: row.text, done: row.done });

// ── 입력 검사 ─────────────────────────────────
function fail(status, publicMessage) {
  return Object.assign(new Error(publicMessage), { status, publicMessage });
}

function readText(value) {
  const text = typeof value === 'string' ? value.trim() : '';
  if (!text) throw fail(400, '할 일을 입력해 주세요.');
  if (text.length > MAX_TEXT) throw fail(400, `할 일은 ${MAX_TEXT}자까지 쓸 수 있어요.`);
  return text;
}

function readId(value) {
  if (!/^\d{1,15}$/.test(value)) throw fail(400, '잘못된 번호예요.');
  return Number(value);
}

// ── 화면 ─────────────────────────────────────
app.use(express.json({ limit: '10kb' }));
app.get('/', (_req, res) => res.sendFile(path.join(__dirname, 'index.html')));

// ── API (Express 5는 async 오류를 아래 오류 처리로 넘긴다) ──
app.get('/api/todos', async (_req, res) => {
  const rows = await query(`select ${COLUMNS} from todos order by id`);
  res.json({ success: true, data: rows.map(toTodo) });
});

app.post('/api/todos', async (req, res) => {
  const text = readText(req.body?.text);
  const rows = await query(
    `insert into todos (text) select $1 where (select count(*) from todos) < ${MAX_TODOS} returning ${COLUMNS}`,
    [text]
  );
  if (!rows.length) throw fail(409, `할 일은 ${MAX_TODOS}개까지 저장할 수 있어요.`);
  res.status(201).json({ success: true, data: toTodo(rows[0]) });
});

app.patch('/api/todos/:id', async (req, res) => {
  const id = readId(req.params.id);
  const { text, done } = req.body || {};
  if (text === undefined && done === undefined) throw fail(400, '바꿀 내용이 없어요.');
  if (done !== undefined && typeof done !== 'boolean') throw fail(400, '완료 여부가 잘못됐어요.');
  const rows = await query(
    `update todos set text = coalesce($2::text, text), done = coalesce($3::boolean, done) where id = $1 returning ${COLUMNS}`,
    [id, text === undefined ? null : readText(text), done ?? null]
  );
  if (!rows.length) throw fail(404, '이미 삭제된 할 일이에요.');
  res.json({ success: true, data: toTodo(rows[0]) });
});

app.delete('/api/todos/:id', async (req, res) => {
  await query('delete from todos where id = $1', [readId(req.params.id)]);
  res.json({ success: true });
});

app.use((_req, res) => res.status(404).json({ success: false, message: '없는 주소예요.' }));

// ── 오류 처리 (자세한 내용은 서버 기록에만 남긴다) ──
app.use((err, _req, res, _next) => {
  const status = err.status || 500;
  if (status >= 500) console.error(err.code || '', err.message);
  const message = err.publicMessage || (status < 500 ? '잘못된 요청이에요.' : 'DB에 연결하지 못했어요. 잠시 후 다시 시도해 주세요.');
  res.status(status).json({ success: false, message });
});

if (require.main === module) {
  // 로그인이 없는 앱이라 로컬에서는 이 PC에서만 접속할 수 있게 한다
  app.listen(PORT, '127.0.0.1', () => console.log(`할 일 앱: http://localhost:${PORT}`));
}
module.exports = app;
module.exports.useDb = (testDb) => { db = testDb; ready = null; }; // 테스트용
