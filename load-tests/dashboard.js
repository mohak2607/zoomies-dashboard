import http from 'k6/http';
import { check, sleep } from 'k6';
const base = __ENV.BASE_URL || 'http://localhost:8000';
const duration = __ENV.DURATION || '2m';
const vus = Number(__ENV.VUS || 10);
export const options = {
  scenarios: {
    normal: { executor: 'constant-vus', vus, duration },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<3000'],
  },
};
export default function () {
  const paths = ['/api/v1/dashboard/summary','/api/v1/orders/active','/api/v1/orders/late?reference_time=2026-12-16T23%3A59%3A00%2B05%3A30','/api/v1/orders/ZM10001','/api/v1/analytics/peak-hours?interval=15'];
  for (const path of paths) {
    const res = http.get(`${base}${path}`);
    check(res, { [`${path} status is 200`]: r => r.status === 200 });
  }
  sleep(1);
}
