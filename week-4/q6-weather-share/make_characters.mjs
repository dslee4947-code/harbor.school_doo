// 원본_사진/ 의 사진 1장을 귀여운 날씨 캐릭터 3장(맑음·비·눈)으로 바꿔 images/ 에 저장한다.
// 그림 키(FAL_KEY)는 저장소 맨 위 .env 에서 읽고, 이 스크립트에서만 쓴다. (앱·Vercel 에는 넣지 않음)
// 실행: node make_characters.mjs   (fal.ai FLUX Kontext, 3장 약 180원)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
for (const p of [path.join(here, '.env'), path.join(here, '../../.env')]) {
  try { process.loadEnvFile(p); } catch { /* 없으면 다음 파일 */ }
}
const FAL_KEY = (process.env.FAL_KEY || '').trim();
if (!FAL_KEY) throw new Error('FAL_KEY 가 없어요 (.env 확인)');

const srcDir = path.join(here, '원본_사진');
const photo = fs.readdirSync(srcDir).find(f => /\.(jpe?g|png|webp|heic)$/i.test(f));
if (!photo) throw new Error('원본_사진/ 폴더에 사진이 없어요');
const ext = path.extname(photo).slice(1).toLowerCase().replace('jpg', 'jpeg');
const dataUrl = `data:image/${ext};base64,${fs.readFileSync(path.join(srcDir, photo)).toString('base64')}`;

const BASE = 'Turn the main subject of this photo into a cute, chubby 3D cartoon mascot character (soft rounded shapes, big shiny eyes, pastel colors, Pixar-like). Keep its key features (colors, markings, face) so it is clearly recognizable. Square composition, character centered, full body, soft studio lighting, simple clean background.';
const SCENES = {
  sunny: 'Sunny weather: the character smiles happily under a bright warm sun, wearing small sunglasses, light warm yellow-orange background.',
  rain: 'Rainy weather: the character holds a small yellow umbrella and wears a tiny raincoat and rain boots, cute raindrops falling, soft blue-lavender background.',
  snow: 'Snowy weather: the character wears a knitted scarf and beanie, snowflakes falling, standing next to a tiny snowman, soft icy blue-white background.',
};

fs.mkdirSync(path.join(here, 'images'), { recursive: true });
for (const [name, scene] of Object.entries(SCENES)) {
  process.stdout.write(`${name} 만드는 중… `);
  const res = await fetch('https://fal.run/fal-ai/flux-pro/kontext', {
    method: 'POST',
    headers: { Authorization: `Key ${FAL_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt: `${BASE} ${scene}`, image_url: dataUrl, num_images: 1, output_format: 'jpeg', aspect_ratio: '1:1', safety_tolerance: '2' }),
    signal: AbortSignal.timeout(180_000),
  });
  if (!res.ok) throw new Error(`fal.ai ${res.status}: ${(await res.text()).slice(0, 200)}`);
  const url = (await res.json())?.images?.[0]?.url;
  if (!url) throw new Error('응답에 이미지가 없어요');
  const img = Buffer.from(await (await fetch(url)).arrayBuffer());
  fs.writeFileSync(path.join(here, 'images', `${name}.jpg`), img);
  console.log(`images/${name}.jpg (${Math.round(img.length / 1024)}KB)`);
}
