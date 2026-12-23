// 방명록 서버 — 글을 Supabase Postgres 에 저장한다
// 처음 한 번: npm install → npm run setup / 켜기: npm start → http://localhost:3001
const http = require('http');
const fs = require('fs/promises');
const path = require('path');
const pool = require('./db');

// ── 설정 ─────────────────────────────────────
const PORT = process.env.PORT || 3001; // txt 버전(3000)과 함께 켤 수 있게 다른 번호를 쓴다
const INDEX_FILE = path.join(__dirname, 'index.html');
const MOODS = ['😊', '🎉', '💚', '👏', '☕', '🌱'];
const NAME_MAX = 12;
const MESSAGE_MAX = 200;
const BODY_MAX = 10 * 1024;

// ── DB ───────────────────────────────────────
// $1 은 항상 보고 있는 브라우저 번호. 다른 사람의 번호는 내보내지 않는다
const SELECT_ENTRY = `
  select e.id, e.name, e.mood, e.message, e.created_at,
         e.base_likes + (select count(*)::int from guestbook_likes l where l.entry_id = e.id) as likes,
         exists (select 1 from guestbook_likes l where l.entry_id = e.id and l.client_id = $1) as liked,
         coalesce(e.owner = $1, false) as mine
  from guestbook_entries e`;

const toPublic = ({ created_at: createdAt, ...entry }) => ({ ...entry, createdAt: createdAt.getTime() });

async function loadEntries(clientId) {
  const { rows } = await pool.query(`${SELECT_ENTRY} order by e.created_at desc, e.id desc`, [clientId]);
  return rows.map(toPublic);
}

async function loadEntry(id, clientId) {
  const { rows } = await pool.query(`${SELECT_ENTRY} where e.id = $2`, [clientId, id]);
  if (!rows[0]) throw new HttpError(404, '이미 지워졌거나 없는 글이에요.');
  return toPublic(rows[0]);
}

async function addEntry({ name, mood, message, owner }) {
  const { rows } = await pool.query(
    'insert into guestbook_entries (name, mood, message, owner) values ($1, $2, $3, $4) returning id',
    [name, mood, message, owner],
  );
  return loadEntry(rows[0].id, owner);
}

async function setLiked(id, clientId, liked) {
  await pool.query(
    liked
      ? `insert into guestbook_likes (entry_id, client_id)
         select id, $2 from guestbook_entries where id = $1 on conflict do nothing`
      : 'delete from guestbook_likes where entry_id = $1 and client_id = $2',
    [id, clientId],
  );
  return loadEntry(id, clientId);
}

async function removeEntry(id, clientId) {
  const { rowCount } = await pool.query('delete from guestbook_entries where id = $1 and owner = $2', [id, clientId]);
  if (rowCount) return;
  await loadEntry(id, clientId); // 없는 글이면 여기서 404
  throw new HttpError(403, '내가 쓴 글만 지울 수 있어요.');
}

// ── 요청·응답 도우미 ─────────────────────────
class HttpError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

function sendJson(res, status, body) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(JSON.stringify(body));
}

async function readJson(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > BODY_MAX) throw new HttpError(413, '보낸 내용이 너무 길어요.');
    chunks.push(chunk);
  }
  try {
    const body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
    if (body && typeof body === 'object') return body;
  } catch { /* 아래에서 400 으로 응답 */ }
  throw new HttpError(400, '요청 형식이 올바르지 않아요.');
}

// ── API ──────────────────────────────────────
async function handleApi(req, res, pathname) {
  const clientId = String(req.headers['x-client-id'] || '');
  const [, id, action] = pathname.match(/^\/api\/entries(?:\/(\d{1,18})(?:\/(like))?)?$/) || [null];
  const isList = pathname === '/api/entries';

  if (req.method === 'GET' && isList) {
    return sendJson(res, 200, { success: true, data: await loadEntries(clientId) });
  }

  if (!isList && !id) throw new HttpError(404, '없는 주소예요.');
  if (!/^[\w-]{1,64}$/.test(clientId)) throw new HttpError(400, '브라우저 정보가 없어요.');

  if (req.method === 'POST' && isList) {
    const body = await readJson(req);
    const name = typeof body.name === 'string' ? body.name.replace(/\s+/g, ' ').trim() : '';
    const message = typeof body.message === 'string' ? body.message.replace(/\r\n?|[\u2028\u2029]/g, '\n').trim() : '';
    if (!name || name.length > NAME_MAX) throw new HttpError(400, `이름은 1~${NAME_MAX}자로 적어 주세요.`);
    if (!message || message.length > MESSAGE_MAX) throw new HttpError(400, `남길 말은 1~${MESSAGE_MAX}자로 적어 주세요.`);
    if (!MOODS.includes(body.mood)) throw new HttpError(400, '기분을 골라 주세요.');

    const entry = await addEntry({ name, mood: body.mood, message, owner: clientId });
    return sendJson(res, 201, { success: true, data: entry });
  }

  if (req.method === 'PUT' && action) {
    const body = await readJson(req);
    const entry = await setLiked(id, clientId, Boolean(body.liked));
    return sendJson(res, 200, { success: true, data: entry });
  }

  if (req.method === 'DELETE' && id && !action) {
    await removeEntry(id, clientId);
    return sendJson(res, 200, { success: true, data: { id } });
  }

  throw new HttpError(405, '지원하지 않는 요청이에요.');
}

// ── 앱 (index.html 외의 파일은 내보내지 않는다) ──
async function app(req, res) {
  try {
    const { pathname } = new URL(req.url, 'http://localhost');
    if (pathname.startsWith('/api/')) return await handleApi(req, res, pathname);
    if (pathname !== '/' && pathname !== '/index.html') throw new HttpError(404, '없는 주소예요.');

    const html = await fs.readFile(INDEX_FILE);
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-cache' });
    res.end(html);
  } catch (err) {
    if (!err.status) console.error(err);
    sendJson(res, err.status || 500, { success: false, message: err.status ? err.message : '서버에 문제가 생겼어요.' });
  }
}

// 내 컴퓨터: 서버 시작 / Vercel: app 내보내기
if (require.main === module) {
  http.createServer(app).listen(PORT, () => console.log(`http://localhost:${PORT}`));
}
module.exports = app;
