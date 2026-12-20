// 날씨 중계 서버 함수 (Vercel 서버리스 함수 + 로컬 server.js 공용)
// 날씨 API 키는 환경변수 OPENWEATHER_API_KEY 에만 있다. 화면(index.html)은 키를 모르고
// 이 함수에 「이 동네 날씨 알려 줘」라고 부탁만 한다. 응답에도 키는 절대 넣지 않는다.
//
// GET /api/weather?lat=37.52&lon=127.02
//   → { now, today, umbrella, tomorrowMorning, updatedAt }

const OWM = 'https://api.openweathermap.org/data/2.5';

function send(res, status, body, cache = 'no-store') {
  res.statusCode = status;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', cache);
  res.end(JSON.stringify(body));
}

// OpenWeather 날씨 코드 → 앱에서 쓰는 날씨 종류 (캐릭터 그림과 연결)
function kindOf(id) {
  if (id >= 200 && id < 600) return 'rain'; // 뇌우·이슬비·비
  if (id >= 600 && id < 700) return 'snow';
  if (id >= 700 && id < 800) return 'fog';
  if (id === 800) return 'sunny';
  return 'cloudy';
}

async function owm(path, params, key) {
  const url = new URL(OWM + path);
  Object.entries({ ...params, units: 'metric', lang: 'kr', appid: key }).forEach(([k, v]) => url.searchParams.set(k, v));
  const r = await fetch(url, { signal: AbortSignal.timeout(8000) });
  if (!r.ok) {
    // 원본 오류 문구는 넘기지 않는다 (요청 주소에 키가 들어 있기 때문)
    const err = new Error('upstream');
    err.status = r.status;
    throw err;
  }
  return r.json();
}

module.exports = async function handler(req, res) {
  if (req.method !== 'GET') return send(res, 405, { message: 'GET 만 쓸 수 있어요.' });

  const key = (process.env.OPENWEATHER_API_KEY || '').trim();
  if (!key) return send(res, 503, { message: '서버에 날씨 API 키가 등록되지 않았어요.' });

  const q = new URL(req.url, 'http://localhost').searchParams;
  const lat = Number(q.get('lat'));
  const lon = Number(q.get('lon'));
  if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
    return send(res, 400, { message: '위치(lat, lon)가 올바르지 않아요.' });
  }
  const p = { lat: lat.toFixed(4), lon: lon.toFixed(4) };

  try {
    const [cur, fc] = await Promise.all([owm('/weather', p, key), owm('/forecast', p, key)]);

    const tz = cur.timezone; // 초 단위 (한국 = 32400)
    const local = unix => new Date((unix + tz) * 1000); // getUTC* 로 읽으면 현지 시각
    const dateKey = unix => local(unix).toISOString().slice(0, 10);
    const today = dateKey(cur.dt);
    const raining = ['rain', 'snow'].includes(kindOf(cur.weather[0].id));

    // 오늘 최고·최저: 지금 기온 + 오늘 남은 3시간 예보
    const todayItems = fc.list.filter(it => dateKey(it.dt) === today);
    const temps = [cur.main.temp, ...todayItems.map(it => it.main.temp)];

    // 우산: 지금 비·눈이 오거나, 앞으로 12시간 안에 강수확률 50% 이상인 때가 있으면
    const next12 = fc.list.slice(0, 4);
    const wet = next12.find(it => it.pop >= 0.5 && ['rain', 'snow'].includes(kindOf(it.weather[0].id)));
    const maxPop = Math.round(Math.max(raining ? 1 : 0, ...next12.map(it => it.pop)) * 100);

    // 내일 아침 출근길: 내일 오전 9시에 가장 가까운 예보
    const tomorrow = dateKey(cur.dt + 86400);
    const morning = fc.list
      .filter(it => dateKey(it.dt) === tomorrow)
      .sort((a, b) => Math.abs(local(a.dt).getUTCHours() - 9) - Math.abs(local(b.dt).getUTCHours() - 9))[0];

    const hhmm = unix => `${String(local(unix).getUTCHours()).padStart(2, '0')}시`;

    return send(res, 200, {
      now: {
        temp: Math.round(cur.main.temp),
        feels: Math.round(cur.main.feels_like),
        kind: kindOf(cur.weather[0].id),
        desc: cur.weather[0].description,
        night: cur.weather[0].icon.endsWith('n'),
        humidity: cur.main.humidity,
        wind: Math.round(cur.wind.speed * 10) / 10,
      },
      today: {
        max: Math.round(Math.max(...temps)),
        min: Math.round(Math.min(...temps)),
      },
      umbrella: {
        need: raining || Boolean(wet),
        pop: maxPop,
        when: raining ? '지금' : wet ? hhmm(wet.dt) : null,
        snow: raining ? kindOf(cur.weather[0].id) === 'snow' : wet ? kindOf(wet.weather[0].id) === 'snow' : false,
      },
      tomorrowMorning: morning
        ? { temp: Math.round(morning.main.temp), feels: Math.round(morning.main.feels_like), kind: kindOf(morning.weather[0].id), desc: morning.weather[0].description, pop: Math.round(morning.pop * 100) }
        : null,
      tz, // 현지 시간대 (초). 해외 도시에서 현지 시각을 보여 줄 때 씀
      updatedAt: new Date().toISOString(),
    }, 'public, s-maxage=600, stale-while-revalidate=600'); // 같은 동네는 10분 동안 저장된 답을 써서 호출 한도를 아낀다
  } catch (e) {
    if (e.status === 401) return send(res, 502, { message: '날씨 API 키가 아직 켜지지 않았어요. 새 키는 최대 2시간 걸려요.' });
    if (e.status === 429) return send(res, 503, { message: '날씨 조회가 너무 많아요. 잠시 뒤 다시 열어 주세요.' });
    return send(res, 502, { message: '날씨 서버에 연결하지 못했어요.' });
  }
};
