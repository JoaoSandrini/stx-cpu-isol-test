import http from 'k6/http';
import { check, sleep } from 'k6';

// Global test options
export const options = {
  discardResponseBodies: true,
  scenarios: {
    contacts: {
      executor: 'constant-arrival-rate',
      duration: '10m',
      rate: 10,       // 10 batches per second
      timeUnit: '1s',
      preAllocatedVUs: 4,
      maxVUs: 4,
    },
  },
};

// ---------- Payload generator (100 bytes) ----------
const PAYLOAD_SIZE = 100;

function make100BytePayload() {
  const value = Math.floor(Math.random() * 100);
  const valueStr = String(value);

  const prefix = `{"type":"Property","value":${valueStr},"padding":"`;
  const suffix = `"}`;

  const paddingLen = PAYLOAD_SIZE - (prefix.length + suffix.length);
  const padding = "X".repeat(paddingLen);

  return `${prefix}${padding}${suffix}`;
}

// ------------------- TEST LOGIC --------------------
export default function () {

  const baseUrl = `http://192.168.0.95:31357/ngsi-ld/v1/entities`;
  const headers = {
    'Content-Type': 'application/json',
    'Link': '<https://fiware.github.io/data-models/context.jsonld>; rel="http://www.w3.org/ns/json-ld#context"; type="application/ld+json"',
    'Accept': 'application/json'
  };

  // Build the batch with updates to sensor 0 and sensor 1
  const batch = [];

  // sensor 0
  batch.push({
    method: 'PATCH',
    url: `${baseUrl}/urn:ngsi-ld:ArtificialSensor:0/attrs/peopleCount`,
    body: make100BytePayload(),
    params: { headers }
  });

  // sensor 1
  batch.push({
    method: 'PATCH',
    url: `${baseUrl}/urn:ngsi-ld:ArtificialSensor:1/attrs/peopleCount`,
    body: make100BytePayload(),
    params: { headers }
  });

  batch.push({
    method: 'PATCH',
    url: `${baseUrl}/urn:ngsi-ld:ArtificialSensor:2/attrs/peopleCount`,
    body: make100BytePayload(),
    params: { headers }
  });

  batch.push({
    method: 'PATCH',
    url: `${baseUrl}/urn:ngsi-ld:ArtificialSensor:3/attrs/peopleCount`,
    body: make100BytePayload(),
    params: { headers }
  });

  // Send batch
  const responses = http.batch(batch);

  // Validate
  responses.forEach((res, i) => {
    check(res, {
      [`Batch item ${i} OK (sensor ${i}) → status 204`]: r => r.status === 204
    });
  });
}

