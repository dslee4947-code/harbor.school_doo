// ── Module imports ───────────────────────────
const express = require('express');
const path = require('path');

// .env 읽기 (Node 20.12+ 내장). 파일이 없으면(예: Vercel) 환경변수를 그대로 쓴다.
try {
  process.loadEnvFile(path.join(__dirname, '.env'));
} catch (_e) {
  /* .env 없음 — 무시 */
}

// ── App init & config ────────────────────────
const app = express();
const PORT = process.env.PORT || 3000;
const FAL_KEY = (process.env.FAL_KEY || '').trim();
const FAL_ENDPOINT = 'https://fal.run/fal-ai/flux-pro/kontext';
const MAX_IMAGE_MB = 10;

// 클라이언트 PALETTES 의 id 와 1:1로 맞춘다
const PALETTE_PROMPTS = {
  pastel: 'soft pastel colors (baby pink, light lavender, powder blue), gentle pastel gradient studio background',
  vivid: 'bright saturated vivid colors, warm yellow-to-pink gradient studio background',
  warm: 'warm terracotta and peach tones, earthy clay colors, warm beige studio background',
  mint: 'fresh mint green and light sky blue tones, airy mint-to-blue gradient studio background',
};

// ── In-memory data stores ────────────────────
let history = []; // 최근 생성 기록 (재시작 시 초기화)
let nextId = 1;

// ── Middleware ───────────────────────────────
app.use(express.json({ limit: `${Math.ceil(MAX_IMAGE_MB * 1.4) + 1}mb` })); // base64는 원본보다 ~33% 큼
app.use(express.static(path.join(__dirname), { dotfiles: 'deny' })); // .env 노출 방지

// ── Helpers ──────────────────────────────────
function buildPrompt(strength, paletteId) {
  const level =
    strength <= 2 ? 'subtle, keep the original photo look mostly intact with light clay texture'
    : strength <= 5 ? 'clearly claymation style, smooth rounded forms'
    : 'fully stylized chunky plasticine figure, exaggerated soft rounded shapes';
  return [
    'Transform this photo into a cute 3D clay figure (claymation / plasticine style).',
    'Keep the same person or subject, pose and composition so it is clearly recognizable.',
    `Style intensity: ${level}.`,
    `Colors: ${PALETTE_PROMPTS[paletteId]}.`,
    'Soft studio lighting, slight glossy highlights, fingerprint-like clay texture, high quality 3D render.',
  ].join(' ');
}

async function callFal(imageDataUrl, prompt) {
  const res = await fetch(FAL_ENDPOINT, {
    method: 'POST',
    headers: { Authorization: `Key ${FAL_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      prompt,
      image_url: imageDataUrl, // fal은 data URI 를 그대로 받는다
      num_images: 1,
      output_format: 'png',
      safety_tolerance: '2',
    }),
    signal: AbortSignal.timeout(120_000),
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => '');
    const err = new Error(`fal.ai ${res.status}: ${detail.slice(0, 300)}`);
    err.falStatus = res.status;
    throw err;
  }
  const json = await res.json();
  const url = json?.images?.[0]?.url;
  if (!url) throw new Error('fal.ai 응답에 이미지 URL이 없습니다.');
  return url;
}

// ── API routes ───────────────────────────────
// GET: 서버 상태 (키가 설정됐는지만 알려줌, 값은 절대 노출 안 함)
app.get('/api/health', (_req, res) => {
  res.json({ success: true, data: { falKeyConfigured: Boolean(FAL_KEY) } });
});

// GET: 최근 생성 기록
app.get('/api/history', (_req, res) => {
  res.json({ success: true, data: history });
});

// POST: 사진 → 클레이 이미지 생성 (client: { image, strength, palette } → { imageUrl })
app.post('/api/clay', async (req, res) => {
  try {
    const { image, strength, palette } = req.body || {};

    if (typeof image !== 'string' || !/^data:image\/(png|jpe?g|webp|gif);base64,/.test(image)) {
      return res.status(400).json({ success: false, message: '이미지(data URL)가 필요해요.' });
    }
    const s = Number(strength);
    if (!Number.isInteger(s) || s < 1 || s > 8) {
      return res.status(400).json({ success: false, message: '강도는 1~8 사이 정수여야 해요.' });
    }
    if (!PALETTE_PROMPTS[palette]) {
      return res.status(400).json({ success: false, message: '알 수 없는 팔레트예요.' });
    }
    if (!FAL_KEY) {
      return res.status(500).json({ success: false, message: '서버에 FAL_KEY가 설정되지 않았어요.' });
    }

    const imageUrl = await callFal(image, buildPrompt(s, palette));

    const item = { id: nextId++, imageUrl, strength: s, palette, createdAt: new Date().toISOString() };
    history = [item, ...history].slice(0, 20);

    // client.js 는 최상위 imageUrl 을 읽으므로 함께 내려준다
    res.status(201).json({ success: true, data: item, imageUrl });
  } catch (err) {
    console.error('[clay]', err.message);
    const status = err.name === 'TimeoutError' ? 504 : err.falStatus ? 502 : 500;
    res.status(status).json({ success: false, message: '이미지 생성에 실패했어요. 잠시 후 다시 시도해 주세요.' });
  }
});

// ── SPA fallback (Express 5 문법) ─────────────
app.get('/{*splat}', (_req, res) => {
  res.sendFile(path.join(__dirname, 'index.html'));
});

// ── Error handler ────────────────────────────
app.use((err, _req, res, _next) => {
  if (err.type === 'entity.too.large') {
    return res.status(413).json({ success: false, message: `이미지는 ${MAX_IMAGE_MB}MB 이하만 가능해요.` });
  }
  console.error(err);
  res.status(500).json({ success: false, message: 'Internal server error' });
});

// ── Startup & export ─────────────────────────
if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`Server running on http://localhost:${PORT}`);
    if (!FAL_KEY) console.warn('⚠️  FAL_KEY가 없습니다. clay-3d-app/.env 에 FAL_KEY=... 를 넣어주세요.');
  });
}
module.exports = app;
