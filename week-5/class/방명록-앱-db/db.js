// Supabase Postgres 연결 (.env 의 DATABASE_URL)
const path = require('path');
const { Pool } = require('pg');

// 내 컴퓨터에서는 .env 를 읽고, Vercel 에서는 등록해 둔 환경 변수를 쓴다
if (!process.env.DATABASE_URL) {
  try { process.loadEnvFile(path.join(__dirname, '.env')); } catch { /* 아래에서 안내 */ }
}
if (!process.env.DATABASE_URL) throw new Error('DATABASE_URL 이 없어요. .env 파일을 확인해 주세요.');

const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  // 통신은 암호화한다. Supabase 자체 인증서라 발급 기관 검사는 하지 않는다
  ssl: { rejectUnauthorized: false },
  max: 5,
  connectionTimeoutMillis: 10000,
});
// 쉬는 연결이 끊겨도 서버가 꺼지지 않게 한다
pool.on('error', (err) => console.error('DB 연결 끊김:', err.message));

module.exports = pool;
