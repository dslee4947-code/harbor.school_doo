// ── Module imports ───────────────────────────
const express = require('express');
const path = require('path');

// .env 읽기 (Node 20.12+ 내장). 이 폴더 → 저장소 맨 위 순서로 찾고,
// 둘 다 없으면(예: Vercel) 환경변수를 그대로 쓴다.
for (const p of [path.join(__dirname, '.env'), path.join(__dirname, '..', '..', '.env')]) {
  try { process.loadEnvFile(p); break; } catch (_e) { /* 없으면 다음 후보 */ }
}

// ── App init & config ────────────────────────
const app = express();
const PORT = process.env.PORT || 3000;
const FAL_KEY = (process.env.FAL_KEY || '').trim();
// fal.ai 의 LLM 중계 API (OpenRouter). 키 하나로 여러 회사의 AI 모델을 부를 수 있다.
const AI_ENDPOINT = 'https://fal.run/openrouter/router';
const AI_MODEL = (process.env.AI_MODEL || 'anthropic/claude-sonnet-4.5').trim();

const MAX_HISTORY = 20;        // AI에 넘기는 최근 대화 수
const MAX_MESSAGE_CHARS = 2000; // 메시지 하나의 최대 길이
const MAX_PERSONA_CHARS = 1500; // 캐릭터 설정 최대 길이
const DEFAULT_PERSONA = '너는 친절한 한국어 AI 도우미야. 짧고 읽기 쉽게 답해.';

// ── In-memory data stores ────────────────────
let stats = { chats: 0, startedAt: new Date().toISOString() }; // 재시작 시 초기화

// ── Middleware ───────────────────────────────
app.use(express.json({ limit: '200kb' }));
app.use(express.static(path.join(__dirname), { dotfiles: 'deny' })); // .env 노출 방지

// ── Helpers ──────────────────────────────────
// 화면에서 받은 대화 목록을 검사해서 깨끗한 형태로 돌려준다. 문제가 있으면 에러 문구를 던진다.
function validateMessages(messages) {
  if (!Array.isArray(messages) || messages.length === 0) throw new Error('messages가 비어 있어요');
  const clean = messages.slice(-MAX_HISTORY).map((m) => {
    if (!m || !['user', 'assistant'].includes(m.role) || typeof m.content !== 'string') {
      throw new Error('messages 형식이 올바르지 않아요');
    }
    return { role: m.role, content: m.content.trim().slice(0, MAX_MESSAGE_CHARS) };
  });
  if (clean[clean.length - 1].role !== 'user' || !clean[clean.length - 1].content) {
    throw new Error('마지막 메시지는 사용자의 질문이어야 해요');
  }
  return clean;
}

// 이 API는 prompt 하나만 받으므로, 앞선 대화를 대본처럼 이어 붙여 맥락을 전달한다.
function buildPrompt(messages) {
  const last = messages[messages.length - 1].content;
  const before = messages.slice(0, -1);
  if (before.length === 0) return last;
  const transcript = before
    .map((m) => `${m.role === 'user' ? '사용자' : '너'}: ${m.content}`)
    .join('\n');
  return `[지금까지의 대화]\n${transcript}\n\n[사용자의 새 메시지]\n${last}\n\n위 대화의 흐름을 이어서, 새 메시지에만 답해.`;
}

async function askAI(systemPrompt, prompt) {
  const res = await fetch(AI_ENDPOINT, {
    method: 'POST',
    headers: { Authorization: `Key ${FAL_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: AI_MODEL, system_prompt: systemPrompt, prompt }),
    signal: AbortSignal.timeout(60_000),
  });
  const json = await res.json().catch(() => ({}));
  if (!res.ok || json.error || typeof json.output !== 'string') {
    console.error('AI API error', res.status, JSON.stringify(json).slice(0, 300));
    throw new Error('AI API가 답을 주지 않았어요');
  }
  return json.output.trim();
}

// ── API routes ───────────────────────────────
app.get('/api/health', (_req, res) => {
  res.json({ success: true, data: { model: AI_MODEL, hasKey: Boolean(FAL_KEY), ...stats } });
});

// 화면 → 내 서버 → AI API → 내 서버 → 화면
app.post('/api/chat', async (req, res) => {
  const { messages, persona } = req.body || {};

  let clean;
  try {
    clean = validateMessages(messages);
  } catch (err) {
    return res.status(400).json({ success: false, message: err.message });
  }
  if (persona !== undefined && typeof persona !== 'string') {
    return res.status(400).json({ success: false, message: 'persona는 글자여야 해요' });
  }
  if (!FAL_KEY) {
    return res.status(500).json({ success: false, message: '서버에 FAL_KEY가 설정되지 않았어요' });
  }

  const systemPrompt = (persona || '').trim().slice(0, MAX_PERSONA_CHARS) || DEFAULT_PERSONA;

  try {
    const reply = await askAI(systemPrompt, buildPrompt(clean));
    stats.chats += 1;
    res.json({ success: true, data: { reply, model: AI_MODEL } });
  } catch (err) {
    const timedOut = err.name === 'TimeoutError';
    res.status(502).json({
      success: false,
      message: timedOut ? 'AI 응답이 너무 오래 걸려요. 잠시 후 다시 시도해 주세요' : err.message,
    });
  }
});

// ── SPA fallback (Express 5 문법) ─────────────
app.get('/{*splat}', (_req, res) => {
  res.sendFile(path.join(__dirname, 'index.html'));
});

// ── Error handler ────────────────────────────
app.use((err, _req, res, _next) => {
  console.error(err);
  res.status(err.status || 500).json({ success: false, message: 'Internal server error' });
});

// Local: 서버 시작 / Vercel: app export
if (require.main === module) {
  app.listen(PORT, () => console.log(`Server running on http://localhost:${PORT} (model: ${AI_MODEL})`));
}
module.exports = app;
