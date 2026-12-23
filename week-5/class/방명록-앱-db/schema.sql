-- 방명록 표. 여러 번 실행해도 안전하다.
create table if not exists guestbook_entries (
  id         bigint generated always as identity primary key,
  name       text not null check (char_length(name) between 1 and 12),
  mood       text not null,
  message    text not null check (char_length(message) between 1 and 200),
  owner      text,                       -- 글쓴이 브라우저 번호 (예시 글은 비어 있음)
  base_likes integer not null default 0, -- 예시 글이 처음부터 가진 공감 수
  created_at timestamptz not null default now()
);

-- 한 브라우저가 같은 글에 한 번만 공감할 수 있다
create table if not exists guestbook_likes (
  entry_id  bigint not null references guestbook_entries (id) on delete cascade,
  client_id text not null,
  primary key (entry_id, client_id)
);

-- 정책 없이 RLS 만 켜서 Supabase 공개 API 로는 읽고 쓸 수 없게 막는다 (server.js 는 그대로 접근)
alter table guestbook_entries enable row level security;
alter table guestbook_likes enable row level security;
