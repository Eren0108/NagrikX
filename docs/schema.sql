create table users (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  email text unique not null,
  password_hash text not null,
  role text not null default 'citizen' check (role in ('citizen','admin')),
  created_at timestamptz default now()
);

create table complaints (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  description text not null,
  category text not null check (category in ('Road Damage','Garbage','Water Leakage','Drainage','Streetlight')),
  lat double precision not null,
  lng double precision not null,
  image_url text,
  status text not null default 'Pending' check (status in ('Pending','In Progress','Resolved')),
  severity text not null default 'Medium' check (severity in ('Low','Medium','High')),
  user_email text not null references users(email),
  ai_prediction jsonb,
  email_status jsonb,
  created_at timestamptz default now()
);

create table verifications (
  complaint_id uuid references complaints(id) on delete cascade,
  user_email text references users(email),
  primary key (complaint_id, user_email)
);

create table notifications (
  id uuid primary key default gen_random_uuid(),
  user_email text not null references users(email),
  complaint_id uuid references complaints(id) on delete cascade,
  type text not null check (type in ('email_sent','email_failed')),
  message text not null,
  read boolean default false,
  created_at timestamptz default now()
);

alter table users enable row level security;
alter table complaints enable row level security;
alter table verifications enable row level security;
alter table notifications enable row level security;

-- migration 2: before/after resolution photos and resolved notifications
alter table complaints
  add column if not exists resolution_image_url text,
  add column if not exists resolution_note text,
  add column if not exists resolved_at timestamptz;

alter table notifications drop constraint if exists notifications_type_check;
alter table notifications
  add constraint notifications_type_check check (type in ('email_sent','email_failed','resolved'));
