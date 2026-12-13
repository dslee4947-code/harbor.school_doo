// ── Module imports ───────────────────────────
const express = require('express');
const path = require('path');
const fs = require('fs');

// .env 찾기: 이 폴더부터 위로 올라가며 처음 만나는 .env 를 읽는다 (저장소 루트의 .env 를 같이 씀).
// 키는 서버만 안다. index.html 에는 절대 넣지 않는다.
for (let dir = __dirname; ; dir = path.dirname(dir)) {
  const envFile = path.join(dir, '.env');
  if (fs.existsSync(envFile)) {
    process.loadEnvFile(envFile);
    break;
  }
  if (path.dirname(dir) === dir) break; // 드라이브 맨 위까지 왔는데 없음 (예: Vercel → 환경변수 사용)
}

// ── App init & config ────────────────────────
const app = express();
const PORT = process.env.PORT || 3000;
const FAL_KEY = (process.env.FAL_KEY || '').trim();
const FAL_ENDPOINT = 'https://fal.run/meta/muse-image/text-to-image'; // 한 장에 약 $0.01
const IMAGES_DIR = path.join(__dirname, 'images');
const GALLERY_FILE = path.join(IMAGES_DIR, 'gallery.json');
const ASPECTS = ['1:1', '4:3', '3:4', '16:9', '9:16'];
const MAX_PROMPT = 1000;

// ── Data store ───────────────────────────────
// 그림 목록은 메모리에 두고, 서버를 껐다 켜도 남도록 images/gallery.json 에도 적어 둔다.
fs.mkdirSync(IMAGES_DIR, { recursive: true });
let gallery = [];
try {
  gallery = JSON.parse(fs.readFileSync(GALLERY_FILE, 'utf8'));
} catch (_e) {
  gallery = [];
}
let nextId = gallery.reduce((max, g) => Math.max(max, g.id), 0) + 1;
let busy = false; // 한 번에 한 장만 만든다 (실수로 여러 장 요금이 나가는 것 방지)

function saveGallery() {
  fs.writeFileSync(GALLERY_FILE, JSON.stringify(gallery, null, 2), 'utf8');
}

// ── Middleware ───────────────────────────────
app.use(express.json({ limit: '32kb' }));
// 화면(index.html)과 그림 폴더만 내보낸다. server.js·.env·node_modules 는 밖에서 못 본다.
app.use('/images', express.static(IMAGES_DIR, { dotfiles: 'deny' }));
app.get('/', (_req, res) => res.sendFile(path.join(__dirname, 'index.html')));

// ── API routes ───────────────────────────────
// 지금까지 만든 그림 목록 (최신이 앞)
app.get('/api/gallery', (_req, res) => {
  res.json({ success: true, data: [...gallery].reverse() });
});

// 프롬프트를 받아 AI 이미지 생성 API 를 대신 불러 주고, 그림을 images 폴더에 저장한다
app.post('/api/imagine', async (req, res) => {
  const { prompt, style = '', lens = '', styleText = '', aspect = '4:3' } = req.body || {};

  if (typeof prompt !== 'string' || !prompt.trim()) {
    return res.status(400).json({ success: false, message: '프롬프트를 적어 주세요.' });
  }
  if (prompt.length > MAX_PROMPT) {
    return res.status(400).json({ success: false, message: `프롬프트는 ${MAX_PROMPT}자까지 쓸 수 있어요.` });
  }
  if (!ASPECTS.includes(aspect)) {
    return res.status(400).json({ success: false, message: '지원하지 않는 비율이에요.' });
  }
  if (!FAL_KEY) {
    return res.status(500).json({ success: false, message: '서버에 FAL_KEY 가 없어요. .env 파일을 확인해 주세요.' });
  }
  if (busy) {
    return res.status(429).json({ success: false, message: '지금 다른 그림을 만들고 있어요. 잠시만 기다려 주세요.' });
  }

  // 필름·렌즈 버튼을 눌렀으면 프롬프트 뒤에 그 문구를 붙인다
  const fullPrompt = styleText ? `${prompt.trim()}, ${String(styleText).slice(0, 500)}` : prompt.trim();

  busy = true;
  const started = Date.now();
  try {
    const falRes = await fetch(FAL_ENDPOINT, {
      method: 'POST',
      headers: { Authorization: `Key ${FAL_KEY}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt: fullPrompt, aspect_ratio: aspect, num_images: 1, output_format: 'jpeg' }),
      signal: AbortSignal.timeout(180_000),
    });
    if (!falRes.ok) {
      console.error('fal.ai error', falRes.status, (await falRes.text()).slice(0, 300));
      return res.status(502).json({ success: false, message: 'AI 서버가 그림을 만들지 못했어요. 프롬프트를 바꿔서 다시 해 보세요.' });
    }
    const out = await falRes.json();
    const url = out?.images?.[0]?.url;
    if (!url) {
      return res.status(502).json({ success: false, message: 'AI 서버 응답에 그림이 없어요.' });
    }

    const imgRes = await fetch(url, { signal: AbortSignal.timeout(60_000) });
    if (!imgRes.ok) throw new Error(`image download ${imgRes.status}`);
    const buf = Buffer.from(await imgRes.arrayBuffer());

    const id = nextId++;
    const file = `img_${String(id).padStart(3, '0')}.jpg`;
    fs.writeFileSync(path.join(IMAGES_DIR, file), buf);

    const item = {
      id,
      prompt: prompt.trim(),
      style: String(style).slice(0, 30),
      lens: String(lens).slice(0, 30),
      fullPrompt,
      aspect,
      src: `images/${file}`,
      seconds: Math.round((Date.now() - started) / 100) / 10,
      createdAt: new Date().toISOString(),
    };
    gallery.push(item);
    saveGallery();
    res.status(201).json({ success: true, data: item });
  } catch (err) {
    console.error(err);
    res.status(500).json({ success: false, message: '그림을 만드는 중에 문제가 생겼어요. 다시 해 보세요.' });
  } finally {
    busy = false;
  }
});

// 갤러리에서 그림 지우기 (파일도 같이 지움)
app.delete('/api/gallery/:id', (req, res) => {
  const id = Number(req.params.id);
  const idx = gallery.findIndex((g) => g.id === id);
  if (idx === -1) return res.status(404).json({ success: false, message: '그림을 찾을 수 없어요.' });
  const [removed] = gallery.splice(idx, 1);
  fs.rmSync(path.join(__dirname, removed.src), { force: true });
  saveGallery();
  res.json({ success: true, data: removed });
});

// ── SPA fallback (Express 5 문법) ─────────────
app.get('/{*splat}', (_req, res) => {
  res.sendFile(path.join(__dirname, 'index.html'));
});

// ── Error handler ────────────────────────────
app.use((err, _req, res, _next) => {
  console.error(err);
  res.status(500).json({ success: false, message: 'Internal server error' });
});

// ── Startup & export ─────────────────────────
if (require.main === module) {
  app.listen(PORT, () => console.log(`트레일 필름: http://localhost:${PORT}`));
}
module.exports = app;
