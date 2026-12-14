// k6 load test for NFR-03: API p95 < 300 ms (AI excluded) with 50 concurrent users.
// Run against a local or staging backend, never production:
//   docker run --rm -i -e API=http://host.docker.internal:8001/api/v1 grafana/k6 run - < loadtest/api.js
// setup() registers one throw-away account per virtual user (USERS, default 50), so writes
// hit separate rows as real students would. That is 50 sign-ups from one IP: start the
// backend with AUTH_RATE_LIMIT_PER_MINUTE=1000 for the load test only.
import http from 'k6/http';
import { check, group, sleep } from 'k6';

const API = __ENV.API || 'http://localhost:8001/api/v1';

export const options = {
  scenarios: {
    students: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '30s', target: 50 },
        { duration: '2m', target: 50 },
        { duration: '15s', target: 0 },
      ],
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    'http_req_duration{kind:read}': ['p(95)<300'],
    'http_req_duration{kind:write}': ['p(95)<300'],
    'http_req_duration{ep:list}': ['p(95)<300'],
    'http_req_duration{ep:detail}': ['p(95)<300'],
    'http_req_duration{ep:search}': ['p(95)<300'],
    'http_req_duration{ep:model}': ['p(95)<300'],
    'http_req_duration{ep:quizzes}': ['p(95)<300'],
    'http_req_duration{ep:summary}': ['p(95)<300'],
    'http_req_duration{ep:views}': ['p(95)<300'],
  },
};

const USERS = Number(__ENV.USERS || 50);

function registerOne(i) {
  const email = `k6-${Date.now()}-${i}@example.com`;
  const res = http.post(
    `${API}/auth/register`,
    JSON.stringify({
      email,
      password: 'k6-only-passphrase-42',
      full_name: 'k6 load test',
      locale: 'uz',
      accepted_terms: true,
    }),
    { headers: { 'Content-Type': 'application/json' } },
  );
  check(res, { registered: (r) => r.status === 201 });
  return res.json('access_token');
}

export function setup() {
  const tokens = Array.from({ length: USERS }, (_, i) => registerOne(i));
  const structures = http.get(`${API}/structures?locale=uz`).json();
  return { tokens, ids: structures.map((s) => s.id) };
}

export default function (data) {
  const token = data.tokens[(__VU - 1) % data.tokens.length];
  const auth = { headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' } };
  const read = (ep) => ({ tags: { kind: 'read', ep } });

  group('explorer', () => {
    check(http.get(`${API}/structures?locale=uz`, read('list')), { list: (r) => r.status === 200 });
    const id = data.ids[Math.floor(Math.random() * data.ids.length)];
    check(http.get(`${API}/structures/${id}?locale=uz`, read('detail')), { detail: (r) => r.status === 200 });
    check(http.get(`${API}/search?q=os&locale=uz`, read('search')), { search: (r) => r.status === 200 });
    check(http.get(`${API}/models/demo_upper_limb`, read('model')), { model: (r) => r.status === 200 });
  });

  group('student', () => {
    check(http.get(`${API}/quizzes?locale=uz`, { ...auth, ...read('quizzes') }), { quizzes: (r) => r.status === 200 });
    check(http.get(`${API}/progress/summary?locale=uz`, { ...auth, ...read('summary') }), { summary: (r) => r.status === 200 });
    const id = data.ids[Math.floor(Math.random() * data.ids.length)];
    const views = http.post(
      `${API}/progress/views`,
      JSON.stringify({ items: [{ structure_id: id, seconds: 5 }] }),
      { ...auth, tags: { kind: 'write', ep: 'views' } },
    );
    check(views, { views: (r) => r.status === 204 });
  });

  sleep(1);
}
