// 내 컴퓨터에서 미리 보기용 서버 (설치할 것 없음: node server.js → http://localhost:3000)
// 배포(Vercel)에서는 이 파일 대신 api/weather.js 가 서버 함수로 돈다.
const http = require('http');
const fs = require('fs');
const path = require('path');

try { process.loadEnvFile(path.join(__dirname, '.env')); } catch { /* .env 없음: 환경변수 그대로 */ }

const weather = require('./api/weather');
const PORT = process.env.PORT || 3000;
// 화면에 내보내도 되는 파일만 허락한다 (.env, server.js 같은 파일은 절대 주지 않음)
const PUBLIC = /^\/(index\.html|내옷장\.md|images\/[\w-]+\.(png|jpg|jpeg|webp))$/;
const TYPES = { '.html': 'text/html; charset=utf-8', '.md': 'text/markdown; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp' };

http.createServer((req, res) => {
  const pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  if (pathname === '/api/weather') return weather(req, res);

  const file = pathname === '/' ? '/index.html' : pathname;
  if (!PUBLIC.test(file)) { res.statusCode = 404; return res.end('Not found'); }
  fs.readFile(path.join(__dirname, file), (err, data) => {
    if (err) { res.statusCode = 404; return res.end('Not found'); }
    res.setHeader('Content-Type', TYPES[path.extname(file)] || 'application/octet-stream');
    res.end(data);
  });
}).listen(PORT, () => console.log(`http://localhost:${PORT}`));
