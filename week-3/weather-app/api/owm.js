// OpenWeatherMap 중계 함수 (Vercel). API 키는 환경변수에만 두고 브라우저로 보내지 않는다.
// GET /api/owm            → { live: true|false }  키 등록 여부
// GET /api/owm?path=/data/2.5/weather&lat=..&lon=..
const ALLOWED_PATHS = new Set([
  '/data/2.5/weather',
  '/data/2.5/forecast',
  '/data/2.5/air_pollution',
  '/geo/1.0/direct',
]);
const ALLOWED_PARAMS = ['lat', 'lon', 'units', 'lang', 'q', 'limit', 'cnt'];

module.exports = async (req, res) => {
  const key = (process.env.OPENWEATHER_API_KEY || '').trim();
  const query = new URL(req.url, 'http://localhost').searchParams;
  const path = query.get('path');

  if (req.method !== 'GET') return res.status(405).json({ message: 'GET만 쓸 수 있어요.' });
  if (!path) {
    res.setHeader('Cache-Control', 'no-store');
    return res.status(200).json({ live: Boolean(key) });
  }
  if (!ALLOWED_PATHS.has(path)) return res.status(400).json({ message: '허용되지 않은 요청이에요.' });
  if (!key) return res.status(503).json({ message: 'API 키가 등록되지 않았어요.' });

  const url = new URL('https://api.openweathermap.org' + path);
  for (const name of ALLOWED_PARAMS) {
    const value = query.get(name);
    if (value !== null) url.searchParams.set(name, value.slice(0, 80));
  }
  url.searchParams.set('appid', key);

  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(8000) });
    if (!r.ok) {
      // 원본 오류 문구에는 키 관련 내용이 있을 수 있어 상태 코드만 넘긴다
      res.setHeader('Cache-Control', 'no-store');
      return res.status(r.status).json({ message: '날씨 서버 오류' });
    }
    // 같은 도시는 10분 동안 저장된 답을 써서 호출 한도를 아낀다
    res.setHeader('Cache-Control', 'public, s-maxage=600, stale-while-revalidate=600');
    return res.status(200).json(await r.json());
  } catch {
    res.setHeader('Cache-Control', 'no-store');
    return res.status(502).json({ message: '날씨 서버에 연결하지 못했어요.' });
  }
};
