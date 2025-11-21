import http from 'k6/http';
import { check, sleep } from 'k6';

// Global test options
export const options = {
  discardResponseBodies: true,
  scenarios: {
    contacts: {
      executor: 'constant-arrival-rate',
      duration: '10m',
      rate: 10,
      timeUnit: '1s',
      preAllocatedVUs: 5,
      maxVUs: 10,
    },
  },
};

// Called by each VU on each iteration
export default function (data) {

    const entityId = `urn:ngsi-ld:ArtificialSensor:0`;
    const updateUrl = `http://192.168.0.95:31357/ngsi-ld/v1/entities/${entityId}/attrs/peopleCount`;

    const updateHeaders = {
        headers: {
            'Content-Type': 'application/json',
            'Link': '<https://fiware.github.io/data-models/context.jsonld>; rel="http://www.w3.org/ns/json-ld#context"; type="application/ld+json"',
            'Accept': 'application/json'
        }
    };

    const newValue = Math.floor(Math.random() * 100);
    const valueStr = String(newValue);
    
    // Calculate the required length for the padding string.
    const paddingLen = 59 - valueStr.length;
    
    // Create the padding string 
    const paddingStr = 'X'.repeat(paddingLen);

    // Construct the final 100-byte JSON payload
    const updateBody = `{"type":"Property","value":${valueStr},"padding":"${paddingStr}"}`;

    // log the actual payload size to verify
    // console.log(`Payload size: ${updateBody.length} bytes. Value length: ${valueStr.length}. Padding length: ${paddingStr.length}.`);

    const res = http.patch(updateUrl, updateBody, updateHeaders);

    check(res, {
        [`VU ${__VU} update OK (100-byte payload)`]: (r) => r.status === 204
    });
}
